"""Impact line (#26): what a non-GO verdict holds up, read from the equipment schedule.

Simple version, no dependency walk: find the schedule row for the item and say which activity it feeds and how many days
of float it has. "Feeds schedule activity ACT-1170; 2 days float."

Nothing is guessed. The line is only written when the verdict points at exactly one schedule row, reached by a match that
is not fuzzy (directly, or through the PO line's equipment tag). Two candidate rows, a fuzzy match, or no row at all gives
no impact line. Zero days of float is a real value and is shown as "0 days float".
"""

from __future__ import annotations

from typing import Protocol

from amber_lens.schemas import POLine, ScheduleItem, Verdict, VerdictCode


class ImpactRecords(Protocol):
    def schedule_row(self, equipment_tag: str) -> ScheduleItem | None: ...

    def po_line(self, po_number: str, line: int) -> POLine | None: ...


def _days(n: int) -> str:
    return f"{n} day float" if n == 1 else f"{n} days float"


def describe(row: ScheduleItem) -> str | None:
    """The impact sentence for one schedule row, or None when the row has neither activity nor float."""
    if row.activity_id is None and row.float_days is None:
        return None
    head = f"Feeds schedule activity {row.activity_id}" if row.activity_id else f"Schedule row {row.equipment_tag}"
    tail = _days(row.float_days) if row.float_days is not None else "float not recorded"
    return f"{head}; {tail}."


def _equipment_tags(verdict: Verdict, records: ImpactRecords) -> set[str]:
    """Equipment tags the verdict's own (non-fuzzy) checks point at, directly or through the PO line."""
    tags: set[str] = set()
    for check in verdict.checks:
        if check.match_type == "fuzzy":
            continue
        for src in check.sources:
            if src.kind == "schedule_row":
                tags.add(src.ref_id)
            elif src.kind == "po_line":
                po_number, _, line = src.ref_id.rpartition(":")
                po = records.po_line(po_number, int(line)) if line.isdigit() else None
                if po is not None and po.equipment_tag:
                    tags.add(po.equipment_tag)
    return tags


def impact_line(verdict: Verdict, records: ImpactRecords) -> str | None:
    tags = _equipment_tags(verdict, records)
    if len(tags) != 1:
        return None  # no row, or more than one candidate: do not pick one
    row = records.schedule_row(next(iter(tags)))
    return describe(row) if row else None


def with_impact(verdict: Verdict, records: ImpactRecords) -> Verdict:
    """The verdict with its impact line filled in. GO verdicts and verdicts that already have one are left alone."""
    if verdict.verdict == VerdictCode.GO or verdict.impact is not None:
        return verdict
    line = impact_line(verdict, records)
    return verdict.model_copy(update={"impact": line}) if line else verdict
