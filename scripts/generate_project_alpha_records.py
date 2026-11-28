"""Generate synthetic Project Alpha records for the planted-eval scenarios."""

from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RECORDS = DATA / "records"


def write_csv(name: str, fieldnames: list[str], rows: list[dict[str, str | int]]) -> None:
    with (RECORDS / name).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    RECORDS.mkdir(parents=True, exist_ok=True)
    with (DATA / "labels.csv").open("r", encoding="utf-8-sig", newline="") as handle:
        labels = [row for row in csv.DictReader(handle) if row.get("model_number", "").strip()]

    selected = labels[:42]
    if len(selected) != 42:
        raise SystemExit(f"Need 42 label rows; found {len(selected)}")

    submittals: list[dict[str, str | int]] = []
    po_lines: list[dict[str, str | int]] = []
    schedule: list[dict[str, str | int]] = []
    rooms: list[dict[str, str | int]] = []
    deliveries: list[dict[str, str | int]] = []
    sightings: list[dict[str, str | int]] = []

    categories = [
        "baseline",
        "approved_suffix",
        "wrong_rating",
        "unapproved",
        "wrong_room",
        "missing_sighting",
        "no_po_line",
        "short_delivery",
        "over_delivery",
        "cant_match",
    ]
    category_counts: dict[str, int] = {}

    verdict_by_category = {
        "baseline": "GO",
        "approved_suffix": "GO",
        "wrong_rating": "DEVIATES",
        "unapproved": "CANT_MATCH",
        "wrong_room": "HOLD",
        "missing_sighting": "HOLD",
        "no_po_line": "CANT_MATCH",
        "short_delivery": "SHORT",
        "over_delivery": "OVER",
        "cant_match": "CANT_MATCH",
    }
    split_positions: dict[str, int] = {}

    for index, label in enumerate(selected, start=1):
        split = label["split"].strip()
        split_positions[split] = split_positions.get(split, 0) + 1
        category = categories[(split_positions[split] - 1) % len(categories)]
        model = label["model_number"].strip()
        submittal_id = f"SUB-{index:03d}"
        equipment_tag = f"TAG-{index:03d}"
        room_tag = f"R-{(index % 12) + 1:02d}"
        po_number = f"PO-2026-{(index // 12) + 1:03d}"
        ratings = (
            f"voltage={label.get('voltage', '').strip()}"
            f"|power={label.get('hp_or_kw', '').strip()}"
            f"|amps={label.get('amps', '').strip()}"
        )
        category_counts[category] = category_counts.get(category, 0) + 1

        if category == "approved_suffix":
            status = "approved_as_noted"
            suffixes = "A|E|F"
        elif category == "wrong_rating":
            status = "approved"
            suffixes = ""
            ratings = ratings.replace(
                f"power={label.get('hp_or_kw', '').strip()}",
                "power=PLANTED-LOWER-RATING",
            )
        elif category == "unapproved":
            status = "pending"
            suffixes = ""
        elif category == "cant_match":
            status = "approved"
            suffixes = ""
            ratings = ""
        else:
            status = "approved"
            suffixes = ""

        submittals.append({
            "submittal_id": submittal_id,
            "model_number": model,
            "status": status,
            "datasheet_path": "",
            "datasheet_source_url": "",
            "ratings": ratings,
            "allowed_suffixes": suffixes,
            "planted_category": category,
        })
        if category != "no_po_line":
            po_lines.append({
                "po_number": po_number,
                "line": (index % 12) + 1,
                "equipment_tag": equipment_tag,
                "model_number": model,
                "description": label.get("equipment_type", "equipment").strip(),
                "qty": 12 if category in {"short_delivery", "over_delivery"} else 1,
                "submittal_id": submittal_id,
            })
        if category != "missing_sighting":
            schedule.append({
                "equipment_tag": equipment_tag,
                "model_number": model,
                "room_tag": "R-WRONG" if category == "wrong_room" else room_tag,
                "drawing_ref": f"DWG-E-{index:03d}",
                "activity_id": f"ACT-{index:03d}",
                "float_days": (index % 5) - 2,
            })
        rooms.append({
            "room_tag": room_tag,
            "name": f"Plant Room {room_tag}",
            "drawing_ref": f"DWG-A-{index:03d}",
            "floor": (index % 3) + 1,
        })
        qty_received = 10 if category == "short_delivery" else (14 if category == "over_delivery" else 1)
        deliveries.append({
            "delivery_id": f"DEL-{index:03d}",
            "po_number": po_number,
            "line": (index % 12) + 1,
            "qty_received": qty_received,
            "status": "partial" if category == "short_delivery" else "received",
            "planted_category": category,
        })
        sightings.append({
            "observation_id": f"OBS-{index:03d}",
            "model_number": model,
            "equipment_tag": equipment_tag,
            "room_tag": "R-WRONG" if category == "wrong_room" else room_tag,
            "seen_at": "2026-11-28T09:00:00+05:30",
            "planted_category": category,
        })

    write_csv(
        "submittals.csv",
        ["submittal_id", "model_number", "status", "datasheet_path", "datasheet_source_url",
         "ratings", "allowed_suffixes", "planted_category"],
        submittals,
    )
    write_csv(
        "po_lines.csv",
        ["po_number", "line", "equipment_tag", "model_number", "description", "qty", "submittal_id"],
        po_lines,
    )
    write_csv(
        "schedule.csv",
        ["equipment_tag", "model_number", "room_tag", "drawing_ref", "activity_id", "float_days"],
        schedule,
    )
    write_csv(
        "rooms.csv",
        ["room_tag", "name", "drawing_ref", "floor"],
        rooms,
    )
    write_csv(
        "deliveries.csv",
        ["delivery_id", "po_number", "line", "qty_received", "status", "planted_category"],
        deliveries,
    )
    write_csv(
        "sightings.csv",
        ["observation_id", "model_number", "equipment_tag", "room_tag", "seen_at", "planted_category"],
        sightings,
    )

    with (DATA / "labels.csv").open("r", encoding="utf-8-sig", newline="") as handle:
        label_reader = csv.DictReader(handle)
        label_fields = list(label_reader.fieldnames or [])
        label_rows = list(label_reader)
    category_by_model = {
        row["model_number"]: row["planted_category"]
        for row in submittals
        if row["model_number"]
    }
    for label_row in label_rows:
        category = category_by_model.get(label_row["model_number"].strip())
        if category:
            label_row["true_verdict"] = verdict_by_category[category]
            label_row["planted_problem"] = category
    with (DATA / "labels.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=label_fields)
        writer.writeheader()
        writer.writerows(label_rows)

    split_counts: dict[str, dict[str, int]] = {}
    for label_row in label_rows:
        split = label_row["split"]
        problem = label_row["planted_problem"]
        split_counts.setdefault(split, {})
        split_counts[split][problem] = split_counts[split].get(problem, 0) + 1
    print(f"generated {len(submittals)} submittals and {len(po_lines)} PO lines")
    print(category_counts)
    print(split_counts)


if __name__ == "__main__":
    main()
