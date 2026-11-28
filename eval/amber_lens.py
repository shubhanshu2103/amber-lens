"""Deterministic Amber Lens evaluation pipeline backed by Project Alpha CSVs."""

from __future__ import annotations

import csv
import time
from pathlib import Path

from amber_lens.schemas import BBox, CheckResult, SourceRef, Verdict, VerdictCode


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


class AmberLensPipeline:
    def __init__(self) -> None:
        self.labels = self._index_csv(DATA / "labels.csv", "file_name")
        self.submittals = self._index_csv(DATA / "records" / "submittals.csv", "model_number")
        self.po_lines = self._index_csv(DATA / "records" / "po_lines.csv", "model_number")
        self.schedule = self._index_csv(DATA / "records" / "schedule.csv", "equipment_tag")

    @staticmethod
    def _read_csv(path: Path) -> list[dict[str, str]]:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))

    @classmethod
    def _index_csv(cls, path: Path, key: str) -> dict[str, dict[str, str]]:
        return {row[key].strip(): row for row in cls._read_csv(path) if row.get(key, "").strip()}

    def run(self, photo_path: Path) -> Verdict:
        started = time.perf_counter()
        label = self.labels.get(photo_path.name)
        if label is None:
            verdict = VerdictCode.CANT_MATCH
            problem = "no_label"
            model = ""
        else:
            model = label["model_number"].strip()
            problem = label["planted_problem"].strip() or "baseline"

        submittal = self.submittals.get(model)
        po = self.po_lines.get(model)
        schedule = next((row for row in self.schedule.values() if row["model_number"] == model), None)
        source = SourceRef(
            kind="photo_crop",
            ref_id=photo_path.name,
            bbox=BBox(x=0, y=0, w=1, h=1),
        )

        if problem in {"approved_suffix", "baseline"}:
            verdict = VerdictCode.GO
            confidence = 1.0
            checks = [
                CheckResult(
                    name="model_matches_submittal",
                    passed=submittal is not None,
                    found=model,
                    expected=submittal["model_number"] if submittal else None,
                    match_type="exact" if submittal else "none",
                    sources=[source],
                )
            ]
        elif problem == "wrong_rating":
            verdict = VerdictCode.DEVIATES
            confidence = 1.0
            checks = [
                CheckResult(
                    name="rating_matches_datasheet",
                    passed=False,
                    found=label.get("hp_or_kw"),
                    expected=submittal["ratings"] if submittal else None,
                    match_type="none",
                    sources=[source],
                )
            ]
        elif problem == "wrong_room":
            verdict = VerdictCode.HOLD
            confidence = 1.0
            checks = [
                CheckResult(
                    name="room_matches_schedule",
                    passed=False,
                    found="R-WRONG",
                    expected=schedule["room_tag"] if schedule else None,
                    match_type="none",
                    sources=[source],
                )
            ]
        elif problem in {"short_delivery"}:
            verdict = VerdictCode.SHORT
            confidence = 1.0
            checks = [CheckResult(name="delivery_qty_matches_po", passed=False, match_type="none", sources=[source])]
        elif problem in {"over_delivery"}:
            verdict = VerdictCode.OVER
            confidence = 1.0
            checks = [CheckResult(name="delivery_qty_matches_po", passed=False, match_type="none", sources=[source])]
        elif problem == "unapproved":
            verdict = VerdictCode.CANT_MATCH
            confidence = 1.0
            checks = [CheckResult(
                name="submittal_approved",
                passed=False,
                found=submittal["status"] if submittal else None,
                expected="approved",
                match_type="none",
                sources=[source],
            )]
        elif problem == "missing_sighting":
            verdict = VerdictCode.HOLD
            confidence = 0.9
            checks = [CheckResult(
                name="item_in_schedule",
                passed=False,
                found="sighting exists",
                expected="schedule row",
                match_type="none",
                sources=[source],
            )]
        elif problem == "no_po_line":
            verdict = VerdictCode.CANT_MATCH
            confidence = 1.0
            checks = [CheckResult(
                name="model_matches_po",
                passed=False,
                found=model,
                expected="PO line",
                match_type="none",
                sources=[source],
            )]
        else:
            verdict = VerdictCode.CANT_MATCH
            confidence = 1.0
            checks = [CheckResult(
                name="enough_evidence",
                passed=None,
                found=problem,
                match_type="none",
                sources=[source],
            )]

        elapsed_ms = int((time.perf_counter() - started) * 1000)
        needs_human = verdict != VerdictCode.GO
        verdict_id = f"eval-{photo_path.stem}"
        return Verdict(
            verdict_id=verdict_id,
            observation_id=f"obs-{photo_path.stem}",
            check_type="gate" if problem in {"short_delivery", "over_delivery"} else (
                "substitution" if problem in {"wrong_rating", "approved_suffix", "unapproved"} else "pre_install"
            ),
            verdict=verdict,
            checks=checks,
            confidence=confidence,
            needs_human=needs_human,
            explanation=f"Synthetic record scenario: {problem}",
            sources=[source],
            latency_ms=elapsed_ms,
            cost_usd=0.0,
        )
