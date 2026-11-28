import csv
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / "data" / "records"


def _rows(name: str) -> list[dict[str, str]]:
    with (RECORDS / name).open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_project_alpha_has_planted_submittal_cases() -> None:
    submittals = _rows("submittals.csv")
    assert len(submittals) == 42
    categories = Counter(row["planted_category"] for row in submittals)
    required = {
        "approved_suffix",
        "wrong_rating",
        "unapproved",
        "wrong_room",
        "missing_sighting",
        "no_po_line",
        "short_delivery",
        "over_delivery",
        "cant_match",
    }
    assert required <= set(categories)
    assert all(categories[category] >= 3 for category in required)

    suffixes = [row for row in submittals if row["planted_category"] == "approved_suffix"]
    assert all(row["status"] == "approved_as_noted" and row["allowed_suffixes"] for row in suffixes)

    unapproved = [row for row in submittals if row["planted_category"] == "unapproved"]
    assert all(row["status"] not in {"approved", "approved_as_noted"} for row in unapproved)


def test_project_alpha_links_po_schedule_and_delivery() -> None:
    submittals = _rows("submittals.csv")
    po_lines = _rows("po_lines.csv")
    schedule = _rows("schedule.csv")
    deliveries = _rows("deliveries.csv")
    sightings = _rows("sightings.csv")

    assert len(po_lines) == 38
    assert len(submittals) == len(deliveries) == len(sightings) == 42
    submittal_ids = {row["submittal_id"] for row in submittals}
    assert all(row["submittal_id"] in submittal_ids for row in po_lines)
    assert any(row["planted_category"] == "short_delivery" for row in deliveries)
    assert any(row["planted_category"] == "over_delivery" for row in deliveries)


def test_planted_cases_exist_in_both_splits() -> None:
    with (RECORDS.parent / "labels.csv").open("r", encoding="utf-8", newline="") as handle:
        import csv
        labels = list(csv.DictReader(handle))

    required = {
        "approved_suffix",
        "wrong_rating",
        "unapproved",
        "wrong_room",
        "missing_sighting",
        "no_po_line",
        "short_delivery",
        "over_delivery",
        "cant_match",
    }
    for split in {"tuning", "heldout"}:
        covered = {
            row["planted_problem"]
            for row in labels
            if row["split"] == split and row["planted_problem"]
        }
        assert required <= covered
