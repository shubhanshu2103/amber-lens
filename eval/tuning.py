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

A photo on disk whose model is not in the records at all is scored once, as "not_in_records": neither check may GO.

Room scans are simulated (the public photos have no room QR): the scan is the scheduled room, or the wrong one.
A photo not labelled fully readable that comes out CANT_MATCH is "abstained, acceptable": not a miss, and never counted
as a GO or as a catch. A label with `true_verdict` set is refused until the eval supports it. Held-out photos are never
opened: a row that points into them raises.
"""

from __future__ import annotations

import subprocess
import time
from collections import Counter, defaultdict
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
    "not_in_records": {"pre_install": NOT_GO, "substitution": NOT_GO},
}
PLANTED = ("wrong_room", "wrong_rating", "unapproved", "not_on_schedule")
PLANTED_VOLTAGE = "600 V"


def expected(scenario: str, check: str) -> frozenset[VerdictCode] | None:
    return EXPECTED[scenario].get(check)


def outcome(got: VerdictCode, want: frozenset[VerdictCode], readable: bool = True) -> str:
    """correct; wrong_go (a GO that should not be: the one that matters); abstained_ok (CANT_MATCH on a photo not labelled
    readable: fair, but not a decision); abstained (CANT_MATCH where a decision was expected: safe, but a miss);
    wrong_call (any other wrong verdict, e.g. a HOLD on a good item)."""
    if got in want:
        return "correct"
    if got == GO:
        return "wrong_go"
    if got == CANT:
        return "abstained" if readable else "abstained_ok"
    return "wrong_call"


@dataclass
class Case:
    photo_id: str
    scenario: str
    check: str
    want: frozenset[VerdictCode]
    verdict: Verdict
    readable: bool = True

    @property
    def outcome(self) -> str:
        return outcome(self.verdict.verdict, self.want, self.readable)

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
    skipped: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))  # reason -> photo ids
    reads: Counter = field(default_factory=Counter)  # model identifier: read_right / read_wrong / not_read
    seconds: float = 0.0
    cost_usd: float = 0.0
    cache_entries: int | None = None  # files in the vision cache when the run started
    models: set[str] = field(default_factory=set)

    def _pick(self, scenario: str | None, check: str | None) -> list[Case]:
        return [c for c in self.cases
                if (scenario is None or c.scenario == scenario) and (check is None or c.check == check)]

    def counts(self, scenario: str | None = None, check: str | None = None) -> Counter:
        return Counter(c.outcome for c in self._pick(scenario, check))

    def verdicts(self, scenario: str | None = None, check: str | None = None) -> Counter:
        return Counter(c.verdict.verdict for c in self._pick(scenario, check))


# --------------------------------------------------------------------------- records with one thing planted


class Planted:
    """The real records with one synthetic change, made in memory. Everything else is passed through."""

    def __init__(self, records, model: str, scenario: str):
        self.records, self.model, self.scenario = records, model, scenario

    def __getattr__(self, name):
        return getattr(self.records, name)

    def _mine(self, record_model: str) -> bool:
        """Decided on the record the lookup found, not on the text read off the plate, so a reformatted read
        (`M-3538`) that finds this model's record still gets the planted change."""
        return _norm(record_model) == _norm(self.model)

    def schedule_rows(self, model_number):
        rows = self.records.schedule_rows(model_number)
        if self.scenario == "not_on_schedule":
            return [m for m in rows if not self._mine(m.item.model_number)]
        return rows

    def submittal_for_model(self, model_number):
        m = self.records.submittal_for_model(model_number)
        if m is None or not self._mine(m.item.model_number):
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
    cache = data.parent / ".cache" / "perception" / "vision"
    report.cache_entries = sum(1 for f in cache.rglob("*") if f.is_file()) if cache.is_dir() else None
    labels = load_tuning_labels(data)
    verdicts = _true_verdicts(data, labels)
    if verdicts:
        raise ValueError(f"true_verdict is set for {sorted(verdicts)}; the eval does not score it yet, so it refuses "
                         "rather than silently expecting GO")
    for photo_id, row in sorted(labels.items()):
        photo = data / "photos" / "tuning" / row.file_name
        ensure_not_heldout(photo)  # raises: a row pointing into the held-out set stops the run
        model = row.truth.get("model_number") or ""
        if not photo.is_file():
            report.skipped["photo not on disk"].append(photo_id)
            continue
        if not model:
            report.skipped["no model in the label"].append(photo_id)
            continue
        report.photos += 1
        perception = read(photo, photo_id)
        report.cost_usd += perception.cost_usd
        report.models.add(perception.model_name)
        got = {_norm(v) for v in _identifiers(perception)}
        report.reads["not_read" if not got else "read_right" if _norm(model) in got else "read_wrong"] += 1

        scheduled = records.schedule_rows(model)
        if not scheduled:  # on disk, but the model is not in the records: nothing may GO
            obs = _obs(photo_id, "not_in_records", None, photo, data)
            for check, fn in (("pre_install", check_pre_install), ("substitution", check_substitution)):
                report.cases.append(Case(photo_id, "not_in_records", check, expected("not_in_records", check),
                                         fn(obs, perception, records), row.readable))
            continue

        room = scheduled[0].item.room_tag
        record_model = scheduled[0].item.model_number
        for scenario in SCENARIOS:
            recs = records if scenario == "clean" else Planted(records, record_model, scenario)
            if scenario == "wrong_rating":
                sub = records.submittal_for_model(record_model)
                if sub is None or "voltage" not in sub.item.ratings:
                    continue  # nothing to plant
            scan = other_room(records, room) if scenario == "wrong_room" else room
            obs = _obs(photo_id, scenario, scan, photo, data)
            for check, fn in (("pre_install", check_pre_install), ("substitution", check_substitution)):
                want = expected(scenario, check)
                if want is not None:
                    report.cases.append(Case(photo_id, scenario, check, want, fn(obs, perception, recs), row.readable))
    report.seconds = time.perf_counter() - started
    return report


def _obs(photo_id: str, scenario: str, room: str | None, photo: Path, data: Path) -> Observation:
    return Observation(observation_id=f"{photo_id}:{scenario}", kind="nameplate", device_id="eval",
                       role="site engineer", room_tag=room, photo_path=str(photo.relative_to(data.parent)))


def _true_verdicts(data: Path, labels) -> set[str]:
    """Tuning rows whose labels.csv `true_verdict` is filled in. Held-out rows are not read."""
    import csv

    with open(data / "labels.csv", newline="", encoding="utf-8") as f:
        return {r["photo_id"].strip() for r in csv.DictReader(f)
                if r["photo_id"].strip() in labels and (r.get("true_verdict") or "").strip()}


# --------------------------------------------------------------------------- the table


def _row(label: str, c: Counter) -> str:
    n = sum(c.values())
    return (f"| {label} | {n} | {c['correct']} | **{c['wrong_go']}** | {c['abstained']} | {c['abstained_ok']} "
            f"| {c['wrong_call']} |")


def _commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True)
        dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT, capture_output=True,
                               text=True, check=True).stdout.strip()
        return out.stdout.strip() + (" + uncommitted changes" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _cause(c: Case) -> str:
    bad = next((k for k in c.verdict.checks if k.passed is not True), None)
    if bad is None:
        return "every check passed"
    return f"{bad.name}: {'failed' if bad.passed is False else 'no data'}"


# Notes a person wrote after reading the misses. They are not regenerated: re-check them after any rerun.
NOTES = [
    "- **#60** readers agree but the field is marked DISPUTED. On the 30-photo run this is the largest cause: the model",
    "  number is DISPUTED with vision and OCR reading exactly the same text on Linde, Lowara, Nord, Pedrollo, both",
    "  Siemens and Toshiba, and only spacing apart on DP112 and Saro.",
    "- **#61** plates with two rating sets (50/60 Hz, delta/wye) don't read voltage. Behind most substitution misses.",
    "- **#62** `ReadField.reason` is never set, so the output can't say why a field wasn't read.",
    "- Three plates (Bosch, Carrier, Nissha) read another number off the plate as the identifier. None is in the records,",
    "  so each came out CANT_MATCH, not GO. The four models not in the records are scored as must-not-GO, and none went.",
]


def to_markdown(r: Report, when: str | None = None, commit: str | None = None) -> str:
    head = ("| Scenario / check | Cases | Correct | Wrong GO | Abstained (miss) | Abstained, acceptable (unreadable) "
            "| Other wrong call |\n|---|---|---|---|---|---|---|")
    pairs = [(s, k) for s in SCENARIOS + ("not_in_records",) for k in ("pre_install", "substitution")
             if r._pick(s, k)]
    rows = [_row(f"{s} / {k}", r.counts(s, k)) for s, k in pairs]
    n_pre, n_sub = len(r._pick("clean", "pre_install")), len(r._pick("clean", "substitution"))
    readable_clean = sum(1 for c in r._pick("clean", "pre_install") if c.readable)
    go_pre, go_sub = r.verdicts("clean", "pre_install")[GO], r.verdicts("clean", "substitution")[GO]
    planted = r._pick("wrong_rating", "substitution")
    caught = r.verdicts("wrong_rating", "substitution")[DEV]
    planted_ok = r.counts("wrong_rating", "substitution")["abstained_ok"]
    causes = Counter(_cause(c) for c in r.cases if c.outcome not in ("correct", "abstained_ok"))
    skipped = "; ".join(f"{why}: {len(ids)}" for why, ids in sorted(r.skipped.items())) or "none"
    lines = [
        "# Tuning-set eval: our pipeline",
        "",
        "Real reader, real Project Alpha records, real checks. Only the scenario mutations are synthetic (see",
        "`eval/tuning.py`). Room scans are simulated. Labels are marked `human_checked` (#67). Counts, not rates: the",
        "set is small.",
        "",
        f"- Run: {when or time.strftime('%Y-%m-%d %H:%M %Z')}, commit `{commit or _commit()}`.",
        (f"- Vision model: {', '.join(sorted(r.models)) or '-'}. Vision cache at start: "
         f"{'none' if r.cache_entries is None else f'{r.cache_entries} entries'}. A cached read reports the cost of "
         f"its original call, so the cost here is not what this run spent: ${r.cost_usd:.4f}. Time: {r.seconds:.1f} s."),
        f"- Photos scored: **{r.photos}** ({readable_clean} labelled fully readable). Skipped: {skipped}.",
        "",
        head,
        *rows,
        _row("**all**", r.counts()),
        "",
        "## Headline",
        "",
        f"- **Wrong GOs: {r.counts()['wrong_go']}** of {len(r.cases)} scored verdicts.",
        (f"- GO on clean photos: pre-install **{go_pre} of {n_pre}**, substitution **{go_sub} of {n_sub}** "
        f"({readable_clean} of the {n_pre} are labelled fully readable)."),
        (f"- Planted wrong ratings caught (DEVIATES): **{caught} of {len(planted)}**; "
        f"{planted_ok} more went to a person on photos labelled hard to read."),
        (f"- Model identifier read from the photo (model or catalog number): matches the label {r.reads['read_right']}, "
        f"read but no match {r.reads['read_wrong']}, not read {r.reads['not_read']}."),
        "",
        "## Misses by cause (generated)",
        "",
        "The first check that failed or lacked data, for every miss (acceptable abstentions left out).",
        "",
        "| Cause | Misses |",
        "|---|---|",
        *[f"| {cause} | {n} |" for cause, n in causes.most_common()],
        "",
        "## Notes from the failure review (hand-written, not regenerated: re-check after a rerun)",
        "",
        *NOTES,
        "",
        "## Every miss and acceptable abstention",
        "",
        "| Photo | Scenario | Check | Expected | Got | Outcome | Why |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in r.cases:
        if c.outcome != "correct":
            want = "/".join(sorted(v.value for v in c.want)) if len(c.want) < 3 else "not GO"
            lines.append(f"| {c.photo_id} | {c.scenario} | {c.check} | {want} | {c.verdict.verdict.value} "
                         f"| {c.outcome} | {c.why} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    from amber_lens.records.store import RecordStore

    report = run(RecordStore.from_csv_dir(DATA / "records"))
    text = to_markdown(report)
    OUT.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
