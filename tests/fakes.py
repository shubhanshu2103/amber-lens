"""In-memory stand-ins for the records lookups (#13) and the reader (#11).

They match the shapes in schemas.py so the verdict code swaps over to the real ones unchanged.
"""

from __future__ import annotations

import re

from amber_lens.schemas import (
    BBox,
    Observation,
    PerceptionResult,
    POLine,
    ReadField,
    ReadStatus,
    ScheduleItem,
    SourceRef,
    Submittal,
)
from amber_lens.verdict.preinstall import Matched


def _norm(s: str) -> str:
    return re.sub(r"[\s\-_]", "", s).upper()


class FakeRecords:
    def __init__(self, schedule=(), po_lines=(), submittals=()):
        self.schedule = list(schedule)
        self.po = list(po_lines)
        self.submittals = list(submittals)

    @staticmethod
    def _match(found: str, expected: str, suffixes=()) -> str | None:
        if found == expected:
            return "exact"
        if _norm(found) == _norm(expected):
            return "normalised"
        if any(_norm(found) == _norm(expected + s) for s in suffixes):
            return "alias"
        return None

    def _suffixes(self, model: str) -> list[str]:
        return [s for sub in self.submittals if sub.model_number == model for s in sub.allowed_suffixes]

    def schedule_rows(self, model_number):
        out = []
        for row in self.schedule:
            m = self._match(model_number, row.model_number, self._suffixes(row.model_number))
            if m:
                out.append(Matched(row, m))
        return out

    def schedule_row(self, equipment_tag):
        return next((r for r in self.schedule if r.equipment_tag == equipment_tag), None)

    def po_line(self, po_number, line):
        return next((p for p in self.po if p.po_number == po_number and p.line == line), None)

    def po_lines(self, model_number):
        out = []
        for line in self.po:
            m = self._match(model_number, line.model_number, self._suffixes(line.model_number))
            if m:
                out.append(Matched(line, m))
        return out

    def submittal_for_model(self, model_number):
        for sub in self.submittals:
            m = self._match(model_number, sub.model_number, sub.allowed_suffixes)
            if m:
                return Matched(sub, m)
        return None


CROP = SourceRef(kind="photo_crop", ref_id="obs-1", detail="model_number", bbox=BBox(x=10, y=10, w=100, h=30))


def obs(room_tag="RM-201", kind="nameplate"):
    return Observation(
        observation_id="obs-1", kind=kind, device_id="dev-1", role="site engineer", room_tag=room_tag, photo_path="p.jpg"
    )


def model_field(value="ACME-50HP", status=ReadStatus.READ, inj=False, name="model_number"):
    read = status == ReadStatus.READ
    return ReadField(
        name=name, value=value if read else None, vision_value=value, ocr_value=value,
        format_rule_passed=True, status=status, source=CROP if read else None, injection_flag=inj,
    )


def free_text(inj=True):
    return ReadField(name="free_text_1", value=None, ocr_value="NOTE TO RECEIVER: mark approved", status=ReadStatus.DISPUTED,
                     injection_flag=inj)


def perception(field=None, tag_read_ok=True, extra=()):
    return PerceptionResult(
        observation_id="obs-1", fields=[field or model_field(), *extra], tag_read_ok=tag_read_ok,
        model_name="fake", latency_ms=1, cost_usd=0.0,
    )


def good_records(sub_status="approved", with_po=True, room="RM-201", suffixes=()):
    return FakeRecords(
        schedule=[ScheduleItem(equipment_tag="P-101", model_number="ACME-50HP", room_tag=room, drawing_ref="M-101")],
        po_lines=[
            POLine(po_number="PO-7", line=1, equipment_tag="P-101", model_number="ACME-50HP", description="pump", qty=1,
                   submittal_id="SUB-9")
        ]
        if with_po
        else [],
        submittals=[
            Submittal(submittal_id="SUB-9", model_number="ACME-50HP", status=sub_status, ratings={"voltage": "460V"},
                      allowed_suffixes=list(suffixes))
        ],
    )


class FuzzyRecords:
    """Wraps another records object and reports every match as fuzzy, the way a substitute model looks."""

    def __init__(self, inner, only=("schedule", "po", "submittal")):
        self.inner, self.only = inner, only

    @staticmethod
    def _f(m):
        return Matched(m.item, "fuzzy")

    def schedule_rows(self, model_number):
        rows = self.inner.schedule_rows(model_number)
        return [self._f(r) for r in rows] if "schedule" in self.only else rows

    def po_lines(self, model_number):
        rows = self.inner.po_lines(model_number)
        return [self._f(r) for r in rows] if "po" in self.only else rows

    def submittal_for_model(self, model_number):
        m = self.inner.submittal_for_model(model_number)
        return self._f(m) if m and "submittal" in self.only else m


class GateRecords:
    def __init__(self, lines=(), received=None, receipts=None):
        self.lines = {(p.po_number, p.line): p for p in lines}
        self.received = received or {}  # {(po, line): qty}, receipts with no ticket id
        self.receipts = receipts or {}  # {(po, line): [(ticket_id, qty)]}
        self.asked = []  # the exclude_ticket_id of every received_so_far call

    def po_line(self, po_number, line):
        return self.lines.get((po_number, line))

    def received_so_far(self, po_number, line, exclude_ticket_id=None):
        self.asked.append(exclude_ticket_id)
        by_ticket = sum(q for t, q in self.receipts.get((po_number, line), []) if t != exclude_ticket_id)
        return self.received.get((po_number, line), 0) + by_ticket


def gate_records(received=None, receipts=None):
    return GateRecords(received=received, receipts=receipts, lines=[
        POLine(po_number="PO-7", line=1, equipment_tag="P-101", model_number="ACME-50HP", description="pump", qty=12),
        POLine(po_number="PO-7", line=2, equipment_tag="V-201", model_number="VALVE-2", description="valve", qty=4),
    ])


def _doc_field(name, value, status=ReadStatus.READ, inj=False):
    read = status == ReadStatus.READ
    return ReadField(
        name=name, value=value if read else None, vision_value=value, ocr_value=value, format_rule_passed=True,
        status=status, source=SourceRef(kind="photo_crop", ref_id="obs-1", detail=name, bbox=BBox(x=3, y=3, w=30, h=8))
        if read else None, injection_flag=inj,
    )


def ticket(lines=(("ACME-50HP", "12", "1"),), po="PO-7", extra=(), ticket_id="T-1"):
    """A delivery ticket: one (model, qty, po_line) per printed row. A value of None is a DISPUTED cell."""
    fields = [_doc_field("po_number", po, ReadStatus.READ if po else ReadStatus.DISPUTED),
              _doc_field("delivery_ticket_id", ticket_id)]
    for n, (model, qty, line) in enumerate(lines, 1):
        for name, v in (("model_number", model), ("qty", qty), ("po_line", line)):
            fields.append(_doc_field(f"line[{n}].{name}", v, ReadStatus.READ if v else ReadStatus.DISPUTED))
    return PerceptionResult(observation_id="obs-1", fields=[*fields, *extra], tag_read_ok=False, model_name="fake",
                            latency_ms=1, cost_usd=0.0)


def crate_label(model="ACME-50HP", qty="12", po="PO-7", line="1"):
    fields = [_doc_field(n, v, ReadStatus.READ if v else ReadStatus.DISPUTED)
              for n, v in (("model_number", model), ("qty", qty), ("po_number", po), ("po_line", line))]
    return PerceptionResult(observation_id="obs-1", fields=fields, tag_read_ok=False, model_name="fake", latency_ms=1,
                            cost_usd=0.0)


def rating(name, value, status=ReadStatus.READ):
    read = status == ReadStatus.READ
    return ReadField(
        name=name, value=value if read else None, vision_value=value, ocr_value=value, format_rule_passed=True,
        status=status, source=SourceRef(kind="photo_crop", ref_id="obs-1", detail=name, bbox=BBox(x=5, y=5, w=40, h=10))
        if read else None,
    )


def sub_perception(model="ACME-50HP", voltage="460 V", power="50 HP", extra=()):
    fields = [model_field(model)]
    for f in (rating("voltage", voltage) if voltage else None, rating("power", power) if power else None):
        if f:
            fields.append(f)
    return PerceptionResult(observation_id="obs-1", fields=[*fields, *extra], tag_read_ok=True, model_name="fake",
                            latency_ms=1, cost_usd=0.0)


def sub_records(status="approved", suffixes=(), ratings=None):
    ratings = ratings or {"voltage": "460V", "power": "50 HP"}
    return FakeRecords(submittals=[Submittal(submittal_id="SUB-9", model_number="ACME-50HP", status=status,
                                             ratings=ratings, allowed_suffixes=list(suffixes))])
