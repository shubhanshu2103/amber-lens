from pathlib import Path

import pytest

from amber_lens.records import RecordStore
from amber_lens.records.impact import describe, impact_line, with_impact
from amber_lens.schemas import CheckResult, ScheduleItem, SourceRef, Verdict, VerdictCode

RECORDS = Path(__file__).parent.parent / "data" / "records"


@pytest.fixture()
def store():
    return RecordStore.from_csv_dir(RECORDS)


def row(tag="MTR-01", activity="ACT-1000", days=9):
    return ScheduleItem(equipment_tag=tag, model_number="M3538", room_tag="R-401", drawing_ref="E-200",
                        activity_id=activity, float_days=days)


def verdict(code=VerdictCode.HOLD, sources=(), match_type="exact", check_type="pre_install"):
    check = CheckResult(name="room_matches_schedule", passed=False, match_type=match_type, sources=list(sources))
    return Verdict(verdict_id="v-1", observation_id="obs-1", check_type=check_type, verdict=code, checks=[check],
                   confidence=0.9, needs_human=False, explanation="x", sources=list(sources))


def sched(*tags):
    return [SourceRef(kind="schedule_row", ref_id=t) for t in tags]


def test_describe_wording():
    assert describe(row(days=9)) == "Feeds schedule activity ACT-1000; 9 days float."
    assert describe(row(days=1)) == "Feeds schedule activity ACT-1000; 1 day float."
    assert describe(row(days=0)) == "Feeds schedule activity ACT-1000; 0 days float."  # zero is a real value
    assert describe(row(days=None)) == "Feeds schedule activity ACT-1000; float not recorded."
    assert describe(row(activity=None, days=3)) == "Schedule row MTR-01; 3 days float."
    assert describe(row(activity=None, days=None)) is None


def test_store_schedule_row(store):
    assert store.schedule_row("MTR-01").activity_id == "ACT-1000"
    assert store.schedule_row("NOPE") is None


def test_hold_with_one_schedule_row_gets_an_impact_line(store):
    v = with_impact(verdict(sources=sched("MTR-01")), store)
    assert v.impact == "Feeds schedule activity ACT-1000; 9 days float."


def test_go_is_left_alone(store):
    good = CheckResult(name="room_matches_schedule", passed=True, match_type="exact", sources=sched("MTR-01"))
    v = Verdict(verdict_id="v-1", observation_id="obs-1", check_type="pre_install", verdict=VerdictCode.GO,
                checks=[good], confidence=0.9, needs_human=False, explanation="x", sources=sched("MTR-01"))
    assert with_impact(v, store).impact is None


def test_two_candidate_rows_give_no_impact_line(store):
    assert impact_line(verdict(sources=sched("MTR-01", "MTR-02")), store) is None


def test_a_fuzzy_match_gives_no_impact_line(store):
    assert impact_line(verdict(sources=sched("MTR-01"), match_type="fuzzy"), store) is None


def test_no_schedule_row_gives_no_impact_line(store):
    assert impact_line(verdict(sources=[]), store) is None
    assert impact_line(verdict(sources=sched("NOT-A-TAG")), store) is None


def test_an_existing_impact_is_kept(store):
    v = verdict(sources=sched("MTR-01")).model_copy(update={"impact": "set by the verdict code"})
    assert with_impact(v, store).impact == "set by the verdict code"


def test_gate_verdict_reaches_the_schedule_through_the_po_line(store):
    po = store.po_line("PO-ALPHA-1001", 1)
    v = verdict(code=VerdictCode.SHORT, check_type="gate",
                sources=[SourceRef(kind="po_line", ref_id="PO-ALPHA-1001:1")])
    sched_row = store.schedule_row(po.equipment_tag)
    assert impact_line(v, store) == describe(sched_row)
