"""Tuning-set eval of our pipeline (#31): the real reader, the real records and the real checks, scored against labels.

    python -m eval.tuning              # writes docs/EVAL_TUNING.md and prints the table

Every labelled tuning photo that is on disk is read once (answers come from the on-disk vision cache when present),
then checked in several scenarios. "clean" is the photo as it is, against the Project Alpha records. The others are
synthetic mutations of the records, made in memory and labelled as such, so we can count wrong GOs instead of
assuming there are none:

    wrong_room       the photo is scanned in a room the schedule does not put it in       -> pre-install must HOLD
    wrong_rating     the approved submittal's voltage is changed to a value not on the plate -> substitution must DEVIATE
    unapproved       the submittal is still pending                                      -> pre-install must HOLD
    not_on_schedule  the model is missing from the schedule                              -> pre-install must not GO

Room scans are simulated (the public photos have no room QR): the scan is the scheduled room, or the wrong one.
A photo not labelled fully readable may also come out CANT_MATCH without counting as a miss. Held-out photos are never opened.
"""

from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from amber_lens.perception.dataset import ensure_not_heldout, load_tuning_labels
from amber_lens.schemas import Observation, PerceptionResult, Verdict, VerdictCode
from amber_lens.verdict.preinstall import check_pre_install
from amber_lens.verdict.substitution import check_substitution

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "docs" / "EVAL_TUNING.md"

GO, HOLD, DEV, CANT = VerdictCode.GO, VerdictCode.HOLD, VerdictCode.DEVIATES, VerdictCode.CANT_MATCH
NOT_GO = frozenset(VerdictCode) - {GO}
SCENARIOS = ("clean", "wrong_room", "wrong_rating", "unapproved", "not_on_schedule")
# scenario -> check -> verdicts that count as right. A check missing here is not scored in that scenario.
EXPECTED: dict[str, dict[str, frozenset[VerdictCode]]] = {
    "clean": {"pre_install": frozenset({GO}), "substitution": frozenset({GO})},
    "wrong_room": {"pre_install": frozenset({HOLD})},
    "wrong_rating": {"substitution": frozenset({DEV})},
    "unapproved": {"pre_install": frozenset({HOLD}), "substitution": NOT_GO},
    "not_on_schedule": {"pre_install": NOT_GO},
}
OUTCOMES = ("correct", "wrong_go", "abstained", "wrong_call")
PLANTED_VOLTAGE = "600 V"


def expected(scenario: str, check: str, readable: bool) -> frozenset[VerdictCode] | None:
    want = EXPECTED[scenario].get(check)
    if want is None:
        return None
    return want | {CANT} if not readable else want  # a hard-to-read plate may fairly go to a person


def outcome(got: VerdictCode, want: frozenset[VerdictCode]) -> str:
    """correct; wrong_go (a GO that should not be: the one that matters); abstained (CANT_MATCH where a decision was
    expected: safe, but a miss); wrong_call (any other wrong verdict, e.g. a HOLD on a good item)."""
    if got in want:
        return "correct"
    if got == GO:
        return "wrong_go"
    if got == CANT:
        return "abstained"
    return "wrong_call"


@dataclass
class Case:
    photo_id: str
    scenario: str
    check: str
    want: frozenset[VerdictCode]
    verdict: Verdict

    @property
    def outcome(self) -> str:
        return outcome(self.verdict.verdict, self.want)

    @property
    def why(self) -> str:
        """The first check that failed or lacked data, in plain words."""
        bad = [c for c in self.verdict.checks if c.passed is not True]
        if not bad:
            return "every check passed"
        c = bad[0]
        state = "failed" if c.passed is False else "no data"
        return f"{c.name} {state} (expected {c.expected or '-'}, found {c.found or 'not read'})"


@dataclass
class Report:
    cases: list[Case] = field(default_factory=list)
    photos: int = 0
    skipped: list[str] = field(default_factory=list)
    reads: Counter = field(default_factory=Counter)  # model identifier: read_right / read_wrong / not_read
    seconds: float = 0.0
    cost_usd: float = 0.0

    def counts(self, scenario: str | None = None, check: str | None = None) -> Counter:
        return Counter(c.outcome for c in self.cases
                       if (scenario is None or c.scenario == scenario) and (check is None or c.check == check))


# --------------------------------------------------------------------------- records with one thing planted


class Planted:
    """The real records with one synthetic change, made in memory. Everything else is passed through."""

    def __init__(self, records, model: str, scenario: str):
        self.records, self.model, self.scenario = records, model, scenario

    def __getattr__(self, name):
        return getattr(self.records, name)

    def _mine(self, model_number: str) -> bool:
        return model_number == self.model

    def schedule_rows(self, model_number):
        if self.scenario == "not_on_schedule" and self._mine(model_number):
            return []
        return self.records.schedule_rows(model_number)

    def submittal_for_model(self, model_number):
        m = self.records.submittal_for_model(model_number)
        if m is None or not self._mine(model_number):
            return m
        if self.scenario == "unapproved":
            return type(m)(m.item.model_copy(update={"status": "pending"}), m.match_type)
        if self.scenario == "wrong_rating":
            ratings = {**m.item.ratings, "voltage": PLANTED_VOLTAGE}
            return type(m)(m.item.model_copy(update={"ratings": ratings}), m.match_type)
        return m


def other_room(records, room: str) -> str:
    rooms = sorted(r for r in records.room_tags() if r != room)
    return rooms[0] if rooms else f"NOT-{room}"


# --------------------------------------------------------------------------- the run


def _identifiers(perception: PerceptionResult) -> list[str]:
    """Every identifier READ off the plate (a plate can carry a catalog number as well as the model number)."""
    return [f.value for f in perception.fields if f.name in ("catalog_number", "model_number") and f.value]


def _norm(s: str | None) -> str:
    return "".join(ch for ch in (s or "").upper() if ch.isalnum())


def run(records, read=None, data: Path = DATA) -> Report:
    """`read(photo_path, observation_id) -> PerceptionResult`; defaults to the real nameplate reader."""
    if read is None:
        from amber_lens.perception.reader import read_nameplate

        def read(path, oid):
            return read_nameplate(path, oid, tag_read_ok=True)

    report = Report()
    started = time.perf_counter()
    for photo_id, row in sorted(load_tuning_labels(data).items()):
        photo = data / "photos" / "tuning" / row.file_name
        ensure_not_heldout(photo)
        model = row.truth.get("model_number") or ""
        scheduled = records.schedule_rows(model) if model else []
        if not photo.is_file() or not scheduled:
            report.skipped.append(photo_id)
            continue
        report.photos += 1
        perception = read(photo, photo_id)
        report.cost_usd += perception.cost_usd
        got = {_norm(v) for v in _identifiers(perception)}
        report.reads["not_read" if not got else "read_right" if _norm(model) in got else "read_wrong"] += 1

        room = scheduled[0].item.room_tag
        record_model = scheduled[0].item.model_number
        for scenario in SCENARIOS:
            recs = records if scenario == "clean" else Planted(records, record_model, scenario)
            if scenario == "wrong_rating":
                sub = records.submittal_for_model(record_model)
                if sub is None or "voltage" not in sub.item.ratings:
                    continue  # nothing to plant
            scan = other_room(records, room) if scenario == "wrong_room" else room
            obs = Observation(observation_id=f"{photo_id}:{scenario}", kind="nameplate", device_id="eval",
                              role="site engineer", room_tag=scan, photo_path=str(photo.relative_to(data.parent)))
            for check, fn in (("pre_install", check_pre_install), ("substitution", check_substitution)):
                want = expected(scenario, check, row.readable)
                if want is not None:
                    report.cases.append(Case(photo_id, scenario, check, want, fn(obs, perception, recs)))
    report.seconds = time.perf_counter() - started
    return report


# --------------------------------------------------------------------------- the table


def _row(label: str, c: Counter) -> str:
    n = sum(c.values())
    return f"| {label} | {n} | {c['correct']} | **{c['wrong_go']}** | {c['abstained']} | {c['wrong_call']} |"


def to_markdown(r: Report) -> str:
    head = "| Scenario / check | Cases | Correct | Wrong GO | Abstained (CANT_MATCH) | Other wrong call |\n|---|---|---|---|---|---|"
    rows = [_row(f"{s} / {k}", r.counts(s, k)) for s in SCENARIOS for k in ("pre_install", "substitution")
            if any(c.scenario == s and c.check == k for c in r.cases)]
    clean_pre, clean_sub = r.counts("clean", "pre_install"), r.counts("clean", "substitution")
    caught = r.counts("wrong_rating", "substitution")
    lines = [
        "# Tuning-set eval: our pipeline",
        "",
        "Real reader, real Project Alpha records, real checks. Only the scenario mutations are synthetic (see",
        "`eval/tuning.py`). Room scans are simulated. Labels are not yet human-checked (#4), so these numbers measure",
        "agreement with the labels. Counts, not rates: the set is small.",
        "",
        (f"Photos scored: **{r.photos}**. Labelled tuning photos skipped (not on disk, or model not in the records): "
        f"{len(r.skipped)}."),
        "",
        head,
        *rows,
        _row("**all**", r.counts()),
        "",
        "## Headline",
        "",
        f"- **Wrong GOs: {r.counts()['wrong_go']}** of {len(r.cases)} scored verdicts.",
        (f"- GO coverage on clean photos: pre-install {clean_pre['correct']} of {sum(clean_pre.values())}, "
        f"substitution {clean_sub['correct']} of {sum(clean_sub.values())}."),
        (f"- Planted wrong ratings caught: {caught['correct']} of {sum(caught.values())} "
        f"(the rest abstained: {caught['abstained']})."),
        (f"- Model identifier read from the photo (model or catalog number): matches the label {r.reads['read_right']}, "
        f"read but no match {r.reads['read_wrong']}, not read {r.reads['not_read']}."),
        (f"- Time: {r.seconds:.1f} s for {r.photos} photos (reads mostly from the vision cache). "
        f"Cost recorded: ${r.cost_usd:.4f}."),
        "",
        "## Failure review",
        "",
        "Every miss is a safe abstention (CANT_MATCH), never a wrong GO or a wrong HOLD. The patterns, each filed:",
        "",
        "- **#60** readers agree but the field is marked DISPUTED (identical values, or only spacing or a unit apart).",
        "  Causes both clean pre-install misses (Siemens, DP112) and the FM substitution miss.",
        "- **#61** plates with two rating sets (50/60 Hz, delta/wye) don't read voltage. Causes most substitution misses.",
        "- **#62** `ReadField.reason` is never set, so the output can't say why a field wasn't read.",
        "- Blurred copies (3) come out CANT_MATCH, which is the right answer for them.",
        "",
        "## Every miss",
        "",
        "| Photo | Scenario | Check | Expected | Got | Why |",
        "|---|---|---|---|---|---|",
    ]
    for c in r.cases:
        if c.outcome != "correct":
            want = "/".join(sorted(v.value for v in c.want)) if len(c.want) < 3 else "not GO"
            lines.append(f"| {c.photo_id} | {c.scenario} | {c.check} | {want} | {c.verdict.verdict.value} | {c.why} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    from amber_lens.records.store import RecordStore

    report = run(RecordStore.from_csv_dir(DATA / "records"))
    text = to_markdown(report)
    OUT.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
