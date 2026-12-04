"""Run the checks behind the review dashboard on the tuning photos and save the verdicts.

Real: the tuning photos, the reader (answers come from the on-disk vision cache when present), the Project Alpha
records in data/records, the verdict checks and the Site PR ledger. Planted and synthetic, labelled in the saved data
and on screen: one photo scanned in the wrong room, one approved rating changed, and two delivery tickets drawn here
(one over, one short), the over one scanned twice.
Room scans are simulated (the photos have no room QR): each photo is scanned in its scheduled room.
Run: python -m amber_lens.ui.runner
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from amber_lens.perception.capture import CAPTURE_DIR
from amber_lens.perception.dataset import ensure_not_heldout, load_tuning_labels
from amber_lens.perception.documents import read_delivery_ticket
from amber_lens.perception.reader import read_nameplate
from amber_lens.records.impact import with_impact
from amber_lens.records.store import RecordStore
from amber_lens.schemas import Observation, PerceptionResult, Verdict
from amber_lens.sitepr import Ledger, MockRecordStore, SitePRService
from amber_lens.sitepr.selfcheck import ItemRef, self_check_claim
from amber_lens.verdict.gate import check_gate, draft_gate_site_pr
from amber_lens.verdict.preinstall import check_pre_install
from amber_lens.verdict.substitution import check_substitution

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"
TUNING = DATA / "photos" / "tuning"
PLANTED_DIR = CAPTURE_DIR / "synthetic"
OUT = ROOT / ".cache" / "review"
DEVICE = "00000000-0000-4000-8000-000000000001"

WRONG_ROOM = {"grower-select-t63kzdpa-1861_01.jpg.jpg": "R-201"}  # planted: scheduled for R-101
WRONG_RATING = {"EPT0754": {"voltage": "575 V"}}  # planted: the approved submittal says 575 V
TICKETS = {  # planted: one line ships more than the PO line still expects, one ships less
    "DT-90117": ("PO-ALPHA-1001", [("4", "HMC2-160L-4", "Motor HMC2-160L-4", "2")]),
    "DT-90118": ("PO-ALPHA-1005", [("4", "0.75LE-8SB", "Air Compressor 0.75LE-8SB", "1")]),
}
RESCANNED = "DT-90117"  # planted: the same ticket scanned twice, so the second claim is a duplicate


def draw_ticket(ticket_id: str, po: str, lines: list[tuple[str, ...]]) -> Path:
    rows = [f"DELIVERY TICKET  {ticket_id}", f"Customer PO: {po}", ("Line", "Model", "Description", "Qty shipped"),
            *lines]
    font, image = ImageFont.load_default(size=30), Image.new("RGB", (1100, 110 + 60 * len(rows)), "white")
    pen = ImageDraw.Draw(image)
    pen.text((30, 20), "SYNTHETIC TEST TICKET - NOT A REAL RECORD", fill="black", font=font)
    for i, row in enumerate(rows):
        for x, text in zip((30, 150, 420, 860), row) if isinstance(row, tuple) else [(30, row)]:
            pen.text((x, 80 + 60 * i), text, fill="black", font=font)
    PLANTED_DIR.mkdir(parents=True, exist_ok=True)
    image.save(path := PLANTED_DIR / f"synthetic_ticket_{ticket_id}.png")
    return path


def _observation(oid: str, kind: str, role: str, room: str | None, photo: Path) -> Observation:
    return Observation(observation_id=oid, kind=kind, device_id=DEVICE, role=role, room_tag=room,
                       photo_path=photo.relative_to(ROOT).as_posix())


def _bundle(obs: Observation, perception: PerceptionResult, verdict: Verdict, planted: str | None) -> dict:
    return {"observation": obs.model_dump(mode="json"), "perception": perception.model_dump(mode="json"),
            "verdict": verdict.model_dump(mode="json"), "planted": planted}


class PlantedRatings:
    """The real records, with the approved ratings of WRONG_RATING models changed (synthetic, labelled)."""

    def __init__(self, store: RecordStore):
        self.store = store

    def __getattr__(self, name):
        return getattr(self.store, name)

    def submittal_for_model(self, model_number: str):
        match = self.store.submittal_for_model(model_number)
        plant = WRONG_RATING.get(match.item.model_number) if match else None
        return replace(match, item=match.item.model_copy(update={"ratings": {**match.item.ratings, **plant}})) if plant else match


def nameplate_bundles(store: RecordStore) -> list[dict]:
    """A pre-install and a substitution check for every tuning photo that is in data/photos/tuning."""
    bundles = []
    for i, (photo_id, row) in enumerate(sorted(load_tuning_labels(DATA).items()), 1):
        photo = TUNING / row.file_name
        ensure_not_heldout(photo)
        scheduled = store.schedule_rows(row.truth["model_number"] or "")
        if not photo.is_file() or not scheduled:
            continue
        room = WRONG_ROOM.get(photo_id, scheduled[0].item.room_tag)
        planted = "synthetic: scanned in the wrong room" if photo_id in WRONG_ROOM else None
        obs = _observation(f"obs-{i:02d}", "nameplate", "site engineer", room, photo)
        perception = read_nameplate(photo, obs.observation_id, tag_read_ok=True)
        bundles.append(_bundle(obs, perception, with_impact(check_pre_install(obs, perception, store), store), planted))
        model = row.truth["model_number"]
        rating_plant = f"synthetic: approved {', '.join(f'{k} {v}' for k, v in WRONG_RATING[model].items())}"             if model in WRONG_RATING else None
        substitution = check_substitution(obs, perception, PlantedRatings(store))
        bundles.append(_bundle(obs, perception, with_impact(substitution, store), rating_plant))
    return bundles


def draft_site_pr(verdict: Verdict, store: RecordStore, service: SitePRService) -> None:
    """A SHORT / OVER gate verdict drafts a Site PR, self-checked before it goes to review."""
    if pr := draft_gate_site_pr(verdict, f"sitepr-{len(service.list()) + 1:04d}"):
        pr = pr.model_copy(update={"impact": verdict.impact})
        model = next(c.expected for c in verdict.checks if c.name == "model_matches_po")
        service.draft(pr)
        checked = self_check_claim(service, pr.site_pr_id, ItemRef(model_number=model), store)
        if checked.status.value == "draft":
            service.submit(pr.site_pr_id)


def ticket_bundles(store: RecordStore, service: SitePRService) -> list[dict]:
    """Gate checks on the planted tickets; every SHORT / OVER drafts a Site PR, self-checked before review."""
    scans = [*TICKETS, RESCANNED]
    bundles = []
    for n, ticket_id in enumerate(scans, 1):
        photo = draw_ticket(ticket_id, *TICKETS[ticket_id])
        obs = _observation(f"obs-ticket-{n}", "delivery_ticket", "storekeeper", None, photo)
        perception = read_delivery_ticket(photo, obs.observation_id).result
        for verdict in check_gate(obs, perception, store):
            verdict = with_impact(verdict, store)
            bundles.append(_bundle(obs, perception, verdict, "synthetic: planted delivery ticket"))
            draft_site_pr(verdict, store, service)
    return bundles


def run(out: Path = OUT) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    for name in ("ledger.db", "store.db", "verdicts.json"):
        (out / name).unlink(missing_ok=True)
    store = RecordStore.from_csv_dir(DATA / "records")
    service = SitePRService(Ledger(out / "ledger.db"), MockRecordStore(out / "store.db"))
    bundles = nameplate_bundles(store) + ticket_bundles(store, service)
    (out / "verdicts.json").write_text(json.dumps(bundles, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    print(f"verdicts and Site PRs written to {run()}")
