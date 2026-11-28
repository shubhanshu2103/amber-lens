"""Where the review UI gets its data: local demo files now, the review API (#28) later. One setting switches.

AMBER_REVIEW_API unset -> LocalClient on the demo folder (AMBER_REVIEW_DEMO, default .cache/review_demo).
AMBER_REVIEW_API=http://host:port -> HttpClient on the Site PR endpoints of the API (#52). The API has no verdict or
ledger-history endpoints yet, so those two still come from the demo folder until #28 adds them.
"""

from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from amber_lens.schemas import LedgerEvent, Observation, PerceptionResult, SitePR, Verdict
from amber_lens.sitepr import Ledger, MockRecordStore, SitePRService

DEFAULT_DEMO = Path(__file__).resolve().parents[3] / ".cache" / "review_demo"


@dataclass(frozen=True)
class Card:
    """Everything one verdict card shows."""

    title: str
    note: str
    observation: Observation
    perception: PerceptionResult
    verdict: Verdict


class ReviewClient(Protocol):
    def cards(self) -> list[Card]: ...
    def site_prs(self) -> list[SitePR]: ...
    def history(self, site_pr_id: str) -> list[LedgerEvent]: ...
    def approve(self, site_pr_id: str, reviewer_role: str, note: str) -> SitePR: ...
    def reject(self, site_pr_id: str, reviewer_role: str, note: str) -> SitePR: ...
    def write(self, site_pr_id: str) -> SitePR: ...


def load_cards(demo: Path) -> list[Card]:
    rows = json.loads((demo / "cards.json").read_text(encoding="utf-8"))
    return [Card(r["title"], r["note"], Observation.model_validate(r["observation"]),
                 PerceptionResult.model_validate(r["perception"]), Verdict.model_validate(r["verdict"])) for r in rows]


class LocalClient:
    """The demo folder: cards.json plus the real Site PR ledger and record store."""

    def __init__(self, demo: Path = DEFAULT_DEMO):
        self.demo = demo
        self.service = SitePRService(Ledger(demo / "ledger.db"), MockRecordStore(demo / "store.db"))

    def cards(self) -> list[Card]:
        return load_cards(self.demo)

    def site_prs(self) -> list[SitePR]:
        return self.service.list()

    def history(self, site_pr_id: str) -> list[LedgerEvent]:
        return self.service.ledger.events(site_pr_id)

    def approve(self, site_pr_id: str, reviewer_role: str, note: str) -> SitePR:
        return self.service.approve(site_pr_id, reviewer_role, note)

    def reject(self, site_pr_id: str, reviewer_role: str, note: str) -> SitePR:
        return self.service.reject(site_pr_id, reviewer_role, note)

    def write(self, site_pr_id: str) -> SitePR:
        """Write the approved change once, then read it back."""
        self.service.write(site_pr_id)
        return self.service.verify(site_pr_id)


class HttpClient(LocalClient):
    """Site PRs through the review API; verdict cards and history from the demo folder until #28 serves them."""

    def __init__(self, base_url: str, demo: Path = DEFAULT_DEMO):
        super().__init__(demo)
        self.base = base_url.rstrip("/")

    def _call(self, path: str, body: dict | None = None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.base + path, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read())

    def site_prs(self) -> list[SitePR]:
        return [SitePR.model_validate(r) for r in self._call("/site-prs")]

    def approve(self, site_pr_id: str, reviewer_role: str, note: str) -> SitePR:
        body = {"reviewer_role": reviewer_role, "note": note}
        return SitePR.model_validate(self._call(f"/site-prs/{site_pr_id}/approve", body))

    def reject(self, site_pr_id: str, reviewer_role: str, note: str) -> SitePR:
        body = {"reviewer_role": reviewer_role, "note": note}
        return SitePR.model_validate(self._call(f"/site-prs/{site_pr_id}/reject", body))

    def write(self, site_pr_id: str) -> SitePR:
        raise NotImplementedError("the review API has no write endpoint yet (#28)")


def make_client(env: dict[str, str] | None = None) -> ReviewClient:
    env = os.environ if env is None else env
    demo = Path(env.get("AMBER_REVIEW_DEMO") or DEFAULT_DEMO)
    api = env.get("AMBER_REVIEW_API")
    return HttpClient(api, demo) if api else LocalClient(demo)
