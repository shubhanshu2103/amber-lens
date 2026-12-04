"""Live scan for the hosted demo: a photo goes in, the checks run on it, and the result lands on the dashboard.

    POST /live/scan   the capture page's request (same JSON), the verdicts come back and are saved for /ui
    GET  /live        the capture page, pointed at /live/scan

It spends the server's vision key and stores uploads, so it is off unless an access code is set, every scan must send
that code, and the number of scans per hour is capped. Only nameplates and delivery tickets are checked.
"""

from __future__ import annotations

import hmac
import json
import threading
import time
from collections import deque
from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse
from pydantic import ValidationError

from amber_lens.perception import capture
from amber_lens.perception.documents import PerceptionError, read_observation
from amber_lens.perception.faces import FaceInPhoto
from amber_lens.perception.vision import VisionError
from amber_lens.records.impact import with_impact
from amber_lens.records.store import RecordStore
from amber_lens.schemas import Observation, PerceptionResult, Verdict
from amber_lens.sitepr import SitePRService
from amber_lens.ui.router import load_verdicts
from amber_lens.ui.runner import OUT, ROOT, _bundle, draft_site_pr
from amber_lens.verdict.gate import check_gate
from amber_lens.verdict.preinstall import check_pre_install
from amber_lens.verdict.substitution import check_substitution

KINDS = ("nameplate", "delivery_ticket")
CODE_HEADER = "X-Access-Code"
DEFAULT_LIMIT_PER_HOUR = 20

# The capture page, with three things added: the scan endpoint, the access code field, and the verdicts in the message.
_HOOKS = """<label for="code">Access code</label>
<input id="code" type="password" autocomplete="off">
<script>
window.CAPTURE_URL = "/live/scan";
window.extraHeaders = function () { return { "X-Access-Code": document.getElementById("code").value }; };
window.afterSave = function (data) {
  return "\\n" + data.verdicts.map(function (v) { return v.check_type + ": " + v.verdict; }).join("\\n") +
    "\\nSee it on the dashboard: /ui";
};
</script>
<button id="send">"""


def live_page() -> str:
    page = capture.PAGE.read_text(encoding="utf-8")
    if '<button id="send">' not in page:
        raise RuntimeError("capture.html changed: the live page needs the send button to attach the access code")
    return page.replace('<button id="send">', _HOOKS, 1)


def checks_for(obs: Observation, perception: PerceptionResult, store: RecordStore) -> list[Verdict]:
    if obs.kind == "nameplate":
        return [check_pre_install(obs, perception, store), check_substitution(obs, perception, store)]
    return check_gate(obs, perception, store)


def create_live_router(
    service: SitePRService,
    records: Callable[[], RecordStore],
    verdicts_path: Path = OUT / "verdicts.json",
    *,
    access_code: str | None,
    limit_per_hour: int = DEFAULT_LIMIT_PER_HOUR,
    capture_dir: Path = capture.CAPTURE_DIR,
    reader: Callable[[Observation], PerceptionResult] = read_observation,
    clock: Callable[[], float] = time.monotonic,
) -> APIRouter:
    router = APIRouter(prefix="/live")
    lock = threading.Lock()
    scans: deque[float] = deque()

    def _admit(code: str | None) -> None:
        if not access_code:
            raise HTTPException(status_code=503, detail="Live scanning is switched off on this server.")
        if code is None or not hmac.compare_digest(code.encode(), access_code.encode()):
            raise HTTPException(status_code=401, detail="Wrong or missing access code.")
        with lock:
            now = clock()
            while scans and now - scans[0] >= 3600:
                scans.popleft()
            if len(scans) >= limit_per_hour:
                raise HTTPException(status_code=429, detail=f"The limit is {limit_per_hour} scans an hour. Try later.")
            scans.append(now)

    def _scan(request: capture.CaptureRequest) -> dict:
        store = records()  # the store's SQLite connection belongs to the thread that made it: build one per scan
        saved = capture.save_capture(request, capture_dir)
        obs = saved.observation
        perception = reader(obs)
        # The dashboard serves photos by a path under the repo, and the page must not show a server path.
        shown = Path(obs.photo_path)
        shown = shown.relative_to(ROOT) if shown.is_relative_to(ROOT) else shown
        obs = obs.model_copy(update={"photo_path": shown.as_posix()})
        verdicts = [with_impact(v, store) for v in checks_for(obs, perception, store)]
        with lock:  # one writer at a time: the verdict file and the Site PR numbering
            bundles = load_verdicts(verdicts_path) + [_bundle(obs, perception, v, None) for v in verdicts]
            if obs.kind == "delivery_ticket":
                for v in verdicts:
                    draft_site_pr(v, store, service)
            verdicts_path.write_text(json.dumps(bundles, indent=1), encoding="utf-8")
        return {"observation": obs.model_dump(mode="json"), "room_tag_source": saved.room_tag_source,
                "verdicts": [{"check_type": v.check_type, "verdict": v.verdict.value, "explanation": v.explanation}
                             for v in verdicts]}

    @router.get("", response_class=HTMLResponse)
    def page() -> str:
        return live_page()

    @router.get("/status")
    def status() -> dict:
        return {"enabled": bool(access_code), "kinds": list(KINDS), "limit_per_hour": limit_per_hour}

    @router.post("/scan")
    async def scan(request: Request) -> dict:
        _admit(request.headers.get(CODE_HEADER))
        body = b""
        async for chunk in request.stream():  # refuse an oversize upload before holding it in memory
            body += chunk
            if len(body) > capture.MAX_BODY_BYTES:
                raise HTTPException(status_code=413, detail="The upload is over 15 MB. Retake the photo smaller.")
        try:
            capture_request = capture.CaptureRequest.model_validate_json(body)
        except ValidationError as e:
            raise HTTPException(status_code=422, detail="The scan request is invalid.") from e
        if capture_request.kind not in KINDS:
            raise HTTPException(status_code=422, detail=f"The demo checks {' and '.join(KINDS)} photos only.")
        try:
            return await run_in_threadpool(_scan, capture_request)
        except capture.CaptureRejected as e:
            raise HTTPException(status_code=422, detail=str(e)) from e
        except FaceInPhoto as e:
            raise HTTPException(status_code=422, detail="A face was found in the photo. Retake it, label only.") from e
        except (PerceptionError, VisionError) as e:
            raise HTTPException(status_code=502, detail=f"The photo could not be read: {e}") from e

    return router
