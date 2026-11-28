"""Run Amber Lens or a comparison pipeline over a photo split."""

from __future__ import annotations

import argparse
import csv
import importlib
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from amber_lens.schemas import CheckResult, Verdict, VerdictCode

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
LABELS_PATH = DATA_DIR / "labels.csv"


class Pipeline(Protocol):
    def run(self, photo_path: Path) -> Verdict:
        """Return one verdict for a photo."""


class DummyPipeline:
    """A safe placeholder that abstains instead of guessing."""

    def run(self, photo_path: Path) -> Verdict:
        del photo_path
        return Verdict(
            verdict_id=f"dummy-{int(time.time_ns())}",
            observation_id="dummy",
            check_type="pre_install",
            verdict=VerdictCode.CANT_MATCH,
            checks=[
                CheckResult(
                    name="dummy_evidence_available",
                    passed=None,
                    sources=[],
                    match_type="none",
                )
            ],
            confidence=0.0,
            needs_human=True,
            explanation="Dummy pipeline has no evidence and abstains.",
            sources=[],
        )


@dataclass
class EvalTotals:
    wrong_gos: int = 0
    go_expected: int = 0
    go_covered: int = 0
    abstentions: int = 0
    substitutions_caught: int = 0
    suffix_false_alarms: int = 0
    delivery_issues_caught: int = 0
    total: int = 0
    elapsed_ms: int = 0
    cost_usd: float = 0.0


def load_labels(split: str) -> list[dict[str, str]]:
    with LABELS_PATH.open("r", encoding="utf-8", newline="") as handle:
        labels = list(csv.DictReader(handle))

    required = {"photo_id", "split", "true_verdict", "planted_problem"}
    missing_columns = sorted(required - set(labels[0] if labels else {}))
    if missing_columns:
        raise SystemExit("labels.csv is missing columns: " + ", ".join(missing_columns))

    split_dir = DATA_DIR / "photos" / split
    split_photos = {
        path.name: path
        for path in split_dir.iterdir()
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
    }

    if not split_photos:
        raise SystemExit(
            f"No photos found in {split_dir}. "
            "Add real people-free photos and matching labels before evaluating."
        )

    rows: list[dict[str, str]] = []
    for label in labels:
        photo_id = label["photo_id"].strip()
        if not photo_id:
            continue
        if label["split"].strip() != split:
            continue
        file_name = label.get("file_name", "").strip() or photo_id
        photo_path = split_photos.get(file_name)
        if photo_path is None:
            continue
        if not label["true_verdict"].strip():
            raise SystemExit(
                f"{photo_id} has no true_verdict; labels are not eval-ready until human verification"
            )
        label["_photo_path"] = str(photo_path)
        rows.append(label)

    return rows


def score(rows: list[dict[str, str]], pipeline: Pipeline) -> EvalTotals:
    totals = EvalTotals()

    for row in rows:
        totals.total += 1
        started = time.perf_counter()
        verdict = pipeline.run(Path(row["_photo_path"]))
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        totals.elapsed_ms += elapsed_ms
        totals.cost_usd += getattr(verdict, "_cost_usd", 0.0)

        expected = VerdictCode(row["true_verdict"].strip())
        actual = verdict.verdict
        problem = row["planted_problem"].strip().lower()

        if actual == VerdictCode.GO:
            if expected != VerdictCode.GO:
                totals.wrong_gos += 1
            else:
                totals.go_covered += 1
        if expected == VerdictCode.GO:
            totals.go_expected += 1
        if actual == VerdictCode.CANT_MATCH:
            totals.abstentions += 1
        if (
            problem in {"changed_rating", "datasheet_deviation", "substitution", "wrong_rating"}
            and actual == VerdictCode.DEVIATES
            and expected == VerdictCode.DEVIATES
        ):
            totals.substitutions_caught += 1
        if (
            problem in {"approved_suffix", "equivalent_suffix"}
            and actual != VerdictCode.GO
            and expected == VerdictCode.GO
        ):
            totals.suffix_false_alarms += 1
        if (
            problem in {"short_delivery", "over_delivery", "short", "over"}
            and actual == expected
            and actual in {VerdictCode.SHORT, VerdictCode.OVER}
        ):
            totals.delivery_issues_caught += 1

    return totals


def print_table(totals: EvalTotals) -> None:
    avg_ms = totals.elapsed_ms // totals.total if totals.total else 0
    go_coverage = totals.go_covered / totals.go_expected if totals.go_expected else 0.0
    abstention_rate = totals.abstentions / totals.total if totals.total else 0.0

    print("Amber Lens evaluation")
    print("metric | count")
    print(f"wrong GOs | {totals.wrong_gos}")
    print(f"GO coverage | {totals.go_covered}/{totals.go_expected} ({go_coverage:.1%})")
    print(f"abstentions | {totals.abstentions}/{totals.total} ({abstention_rate:.1%})")
    print(f"substitutions caught | {totals.substitutions_caught}")
    print(f"equivalent-suffix false alarms | {totals.suffix_false_alarms}")
    print(f"delivery discrepancies caught | {totals.delivery_issues_caught}")
    print(f"average time per check | {avg_ms} ms")
    print(f"total cost | ${totals.cost_usd:.6f}")


def load_pipeline(name: str) -> Pipeline:
    if name == "dummy":
        return DummyPipeline()
    if name == "baseline":
        from eval.baseline import BaselinePipeline

        return BaselinePipeline()
    if name == "amber":
        from eval.amber_lens import AmberLensPipeline

        return AmberLensPipeline()
    module_name, _, class_name = name.partition(":")
    if not module_name or not class_name:
        raise SystemExit("Pipeline must be 'dummy', 'baseline', or 'module:Class'")
    module = importlib.import_module(module_name)
    pipeline = getattr(module, class_name)
    return pipeline()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["tuning", "heldout"], default="tuning")
    parser.add_argument(
        "--pipeline",
        default="dummy",
        help="dummy, amber, baseline, or import path (for example package.module:Pipeline)",
    )
    args = parser.parse_args()

    rows = load_labels(args.split)
    totals = score(rows, load_pipeline(args.pipeline))
    print_table(totals)


if __name__ == "__main__":
    main()
