"""Build the review demo: real reads of tuning photos, checked against synthetic Project Alpha records.

Perception, the verdict checks and the Site PR ledger are the real code. Only the records are made up here, written
around the labelled values of each photo, with one planted problem per scene (wrong room, changed rating, short and
over delivery). The room scans are synthetic too. Run: python -m amber_lens.ui.demo --out .cache/review_demo
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from amber_lens.perception.documents import read_delivery_ticket
from amber_lens.perception.reader import read_nameplate
from amber_lens.schemas import Observation, PerceptionResult, POLine, ReadStatus, ScheduleItem, Submittal, Verdict
from amber_lens.sitepr import Ledger, MockRecordStore, SitePRService
from amber_lens.sitepr.selfcheck import ItemRef, self_check_claim
from amber_lens.verdict.gate import check_gate, draft_gate_site_pr
from amber_lens.verdict.preinstall import Matched, check_pre_install
from amber_lens.verdict.substitution import check_substitution

ROOT = Path(__file__).resolve().parents[3]
TUNING = ROOT / "data" / "photos" / "tuning"
TICKET = ROOT / "tests" / "fixtures" / "perception" / "synthetic_ticket_dt_88213.png"
DEVICE = "00000000-0000-4000-8000-000000000001"


@dataclass
class Scene:
    """One demo card: a tuning photo, the check to run, where it was scanned and the planted problem."""

    photo: str
    check: str
    scanned_room: str
    plant: str = ""
    title: str = ""


SCENES = [
    Scene("mdi-ept0754_01.jpg.jpg", "pre_install", "ELEC-2.04", title="Pump motor in the right room"),
    Scene("grower-select-t63kzdpa-1861_01.jpg.jpg", "pre_install", "ELEC-2.04", "wrong_room",
          "Fan motor scanned in the wrong room"),
    Scene("motor-fm-140156_01.jpg.jpg", "substitution", "MECH-1.10", "rating_change", "Delivered motor vs submittal"),
    Scene("mdi-ept0754_blurred_01.jpg", "pre_install", "ELEC-2.04", title="Blurred photo: flag, never guess"),
]


def _norm(s: str) -> str:
    return re.sub(r"[^0-9A-Z]", "", s.upper())


def _match(a: str, b: str) -> str | None:
    return "exact" if a == b else "normalised" if _norm(a) == _norm(b) else None


@dataclass
class DemoRecords:
    """Synthetic Project Alpha records, in memory, behind the same lookups the real records will offer (#13)."""

    schedule: list[ScheduleItem] = field(default_factory=list)
    po: list[POLine] = field(default_factory=list)
    submittals: list[Submittal] = field(default_factory=list)

    def _find(self, rows, model_number):
        return [Matched(r, m) for r in rows if (m := _match(r.model_number, model_number))]

    def schedule_rows(self, model_number):
        return self._find(self.schedule, model_number)

    def po_lines(self, model_number):
        return self._find(self.po, model_number)

    def submittal_for_model(self, model_number):
        return next(iter(self._find(self.submittals, model_number)), None)

    def po_line(self, po_number, line):
        return next((p for p in self.po if p.po_number == po_number and p.line == line), None)

    def received_so_far(self, po_number, line, exclude_ticket_id=None):
        return 0


class NoSightings:
    def sightings_for_model(self, model_number):
        return []


def _labels() -> dict[str, dict[str, str]]:
    with open(ROOT / "data" / "labels.csv", newline="", encoding="utf-8") as f:
        return {r["photo_id"]: r for r in csv.DictReader(f) if r["split"] == "tuning"}


def records_for(scene: Scene, label: dict[str, str], tag: str) -> DemoRecords:
    """Records written around the labelled plate, with the scene's planted problem."""
    model = label["model_number"]
    room = "MECH-1.10" if scene.plant == "wrong_room" else scene.scanned_room
    ratings = {k: v for k, v in (("voltage", label["voltage"]), ("power", label["hp_or_kw"]),
                                 ("rated_current", label["amps"])) if v}
    if scene.plant == "rating_change":
        ratings["power"] = "1.5 HP"  # the approved submittal says 1.5 HP; the plate on site says otherwise
    return DemoRecords(
        schedule=[ScheduleItem(equipment_tag=tag, model_number=model, room_tag=room, drawing_ref="M-201")],
        po=[POLine(po_number="PO-ALPHA-0412", line=1, equipment_tag=tag, model_number=model, description="motor",
                   qty=1, submittal_id=f"SUB-{tag}")],
        submittals=[Submittal(submittal_id=f"SUB-{tag}", model_number=model, status="approved", ratings=ratings)],
    )


def _observation(oid: str, kind: str, room: str | None, photo: Path) -> Observation:
    return Observation(observation_id=oid, kind=kind, device_id=DEVICE, role="site engineer", room_tag=room,
                       photo_path=str(photo.relative_to(ROOT)))


def _card(title: str, obs: Observation, perception: PerceptionResult, verdict: Verdict, note: str) -> dict:
    return {"title": title, "note": note, "observation": obs.model_dump(mode="json"),
            "perception": perception.model_dump(mode="json"), "verdict": verdict.model_dump(mode="json")}


def nameplate_cards() -> list[dict]:
    labels, cards = _labels(), []
    for i, scene in enumerate(SCENES, 1):
        photo = TUNING / scene.photo
        obs = _observation(f"obs-{i:02d}", "nameplate", scene.scanned_room, photo)
        perception = read_nameplate(photo, obs.observation_id).model_copy(update={"tag_read_ok": True})
        records = records_for(scene, labels[scene.photo], f"P-10{i}")
        check = check_pre_install if scene.check == "pre_install" else check_substitution
        cards.append(_card(scene.title, obs, perception, check(obs, perception, records),
                           "Real photo and real read; synthetic records and room scan."))
    return cards


def ticket_cards(service: SitePRService) -> list[dict]:
    """The synthetic ticket against a PO planted one short on line 1 and one over on line 2; drafts Site PRs."""
    obs = _observation("obs-ticket", "delivery_ticket", None, TICKET)
    perception = read_delivery_ticket(TICKET, obs.observation_id).result
    read = {f.name: f.value for f in perception.fields if f.status == ReadStatus.READ}
    po_no, lines = read.get("po_number", "PO-ALPHA-0412"), []
    for n, delta in ((1, 1), (2, -1)):
        model, qty, line = (read.get(f"line[{n}].{k}") for k in ("model_number", "qty", "po_line"))
        if model and qty and line:
            lines.append(POLine(po_number=po_no, line=int(line), model_number=model, description="as ticketed",
                                qty=int(qty) + delta))
    verdicts = check_gate(obs, perception, DemoRecords(po=lines))
    for i, v in enumerate(verdicts, 1):
        pr = draft_gate_site_pr(v, f"sitepr-{i:04d}")
        if pr:
            service.draft(pr)
            model = next(c.expected for c in v.checks if c.name == "model_matches_po")
            self_check_claim(service, pr.site_pr_id, ItemRef(model_number=model), NoSightings())
            service.submit(pr.site_pr_id)
    note = "Synthetic rendered ticket and synthetic PO; real read, real gate check and real Site PR ledger."
    return [_card(f"Delivery ticket, line {i}", obs, perception, v, note) for i, v in enumerate(verdicts, 1)]


def build(out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    for name in ("ledger.db", "store.db", "cards.json"):
        (out / name).unlink(missing_ok=True)
    service = SitePRService(Ledger(out / "ledger.db"), MockRecordStore(out / "store.db"))
    cards = nameplate_cards() + ticket_cards(service)
    (out / "cards.json").write_text(json.dumps(cards, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=ROOT / ".cache" / "review_demo")
    print(f"demo written to {build(ap.parse_args().out)}")
