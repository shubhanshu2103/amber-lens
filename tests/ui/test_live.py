import base64
import io
import json

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from amber_lens.api.app import create_app
from amber_lens.perception import capture
from amber_lens.records.store import RecordStore
from amber_lens.sitepr import Ledger, MockRecordStore, SitePRService
from amber_lens.ui import demo
from amber_lens.ui.live import CODE_HEADER, create_live_router, live_page
from amber_lens.ui.runner import DATA
from tests.fakes import model_field, perception, ticket

CODE = "open-sesame"
DEVICE = "3f2a8c1e-4b7d-4e2f-9a1b-0c3d5e7f9a2b"


def _jpeg() -> str:
    buffer = io.BytesIO()
    Image.new("RGB", (64, 48), "white").save(buffer, "JPEG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def body(**overrides) -> str:
    fields = {"kind": "nameplate", "role": "site engineer", "device_id": DEVICE, "no_people_confirmed": True,
              "photo_b64": _jpeg(), "room_tag_typed": "R-101"}
    return json.dumps({**fields, **overrides})


@pytest.fixture
def detectors(monkeypatch):
    monkeypatch.setattr(capture, "has_face", lambda image: False)
    monkeypatch.setattr(capture, "decode_qr", lambda image: None)


def make_client(tmp_path, reader, code=CODE, limit=20, clock=None):
    service = SitePRService(Ledger(tmp_path / "ledger.db"), MockRecordStore(tmp_path / "store.db"))
    verdicts = tmp_path / "verdicts.json"
    app = create_app(service, verdicts)
    extra = {"clock": clock} if clock else {}
    app.include_router(create_live_router(service, lambda: RecordStore.from_csv_dir(DATA / "records"), verdicts,
                                          access_code=code, limit_per_hour=limit, capture_dir=tmp_path / "caps",
                                          reader=reader, **extra))
    return TestClient(app), service, verdicts


def post(client, payload, code=CODE):
    headers = {CODE_HEADER: code} if code is not None else {}
    return client.post("/live/scan", content=payload, headers=headers)


def nameplate_reader(obs):
    return perception(model_field("EPT0754"))


def over_ticket_reader(obs):
    return ticket(lines=(("HMC2-160L-4", "2", "4"),), po="PO-ALPHA-1001")


def test_scanning_is_off_without_an_access_code(tmp_path, detectors):
    client, *_ = make_client(tmp_path, nameplate_reader, code=None)
    assert post(client, body(), code="anything").status_code == 503
    assert client.get("/live/status").json()["enabled"] is False


def test_a_missing_or_wrong_code_is_refused_before_anything_is_saved(tmp_path, detectors):
    client, _, verdicts = make_client(tmp_path, nameplate_reader)
    assert post(client, body(), code=None).status_code == 401
    assert post(client, body(), code="wrong").status_code == 401
    assert not verdicts.exists() and not (tmp_path / "caps").exists()


def test_a_scan_runs_the_checks_and_lands_on_the_dashboard(tmp_path, detectors):
    client, _, verdicts = make_client(tmp_path, nameplate_reader)
    r = post(client, body())
    assert r.status_code == 200, r.text
    shown = r.json()
    assert [v["check_type"] for v in shown["verdicts"]] == ["pre_install", "substitution"]
    assert shown["observation"]["observation_id"] in {b["observation"]["observation_id"] for b in client.get("/ui/data/verdicts").json()}
    saved = json.loads(verdicts.read_text("utf-8"))
    assert len(saved) == 2 and all(b["planted"] is None for b in saved)  # real data is never labelled planted


def test_a_delivery_ticket_that_is_over_drafts_a_site_pr(tmp_path, detectors):
    client, service, _ = make_client(tmp_path, over_ticket_reader)
    r = post(client, body(kind="delivery_ticket", role="storekeeper", room_tag_typed=None))
    assert r.status_code == 200, r.text
    assert "OVER" in {v["verdict"] for v in r.json()["verdicts"]}
    assert [p.status.value for p in service.list()] == ["pending_review"]


def test_only_nameplates_and_tickets_are_checked(tmp_path, detectors):
    client, *_ = make_client(tmp_path, nameplate_reader)
    assert post(client, body(kind="crate_label")).status_code == 422
    assert not (tmp_path / "caps").exists()


def test_a_rejected_capture_is_a_422_with_the_reason(tmp_path, detectors):
    client, *_ = make_client(tmp_path, nameplate_reader)
    r = post(client, body(no_people_confirmed=False))
    assert r.status_code == 422 and "No people" in r.json()["detail"]


def test_a_reader_failure_is_a_502_and_saves_no_verdict(tmp_path, detectors):
    from amber_lens.perception.vision import VisionError

    def down(obs):
        raise VisionError("cannot reach Groq")

    client, _, verdicts = make_client(tmp_path, down)
    r = post(client, body())
    assert r.status_code == 502 and "could not be read" in r.json()["detail"] and not verdicts.exists()


def test_the_hourly_limit_applies_and_then_frees_up(tmp_path, detectors):
    now = [0.0]
    client, *_ = make_client(tmp_path, nameplate_reader, limit=2, clock=lambda: now[0])
    assert [post(client, body()).status_code for _ in range(3)] == [200, 200, 429]
    now[0] = 3601
    assert post(client, body()).status_code == 200


def test_the_live_page_posts_to_the_scan_endpoint_with_the_code():
    page = live_page()
    assert 'window.CAPTURE_URL = "/live/scan"' in page and 'id="code"' in page and "X-Access-Code" in page
    assert page.index('id="code"') < page.index('<button id="send">')


def test_the_standalone_capture_page_is_unchanged_by_the_hooks():
    page = capture.PAGE.read_text("utf-8")
    assert "window.CAPTURE_URL ||" in page and "/live/scan" not in page and 'id="code"' not in page


def test_the_hosted_app_starts_from_the_snapshot_and_keeps_state_throwaway(tmp_path, monkeypatch):
    monkeypatch.delenv("AMBER_ACCESS_CODE", raising=False)
    out = tmp_path / "run"
    out.mkdir()
    client = TestClient(demo.build_app(out=out))
    assert client.get("/", follow_redirects=False).headers["location"] == "/ui"
    assert client.get("/ui").status_code == 200
    pending = client.get("/site-prs", params={"status": "pending_review"}).json()
    assert len(client.get("/ui/data/verdicts").json()) > 0 and pending
    assert client.get("/live/status").json()["enabled"] is False  # no code set: no live scanning
    client.post(f"/site-prs/{pending[0]['site_pr_id']}/approve", json={"reviewer_role": "project manager"})
    again = tmp_path / "again"
    again.mkdir()
    fresh = TestClient(demo.build_app(out=again))
    still = fresh.get("/site-prs", params={"status": "pending_review"}).json()
    assert pending[0]["site_pr_id"] in {p["site_pr_id"] for p in still}  # a restart forgets the approval
