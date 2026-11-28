import csv
from pathlib import Path


path = Path(__file__).resolve().parents[1] / "data" / "labels.csv"
with path.open("r", encoding="utf-8-sig", newline="") as handle:
    reader = csv.DictReader(handle)
    fieldnames = list(reader.fieldnames or [])
    rows = list(reader)

if "file_name" not in fieldnames:
    fieldnames.insert(fieldnames.index("photo_id") + 1, "file_name")
if "frequency" not in fieldnames:
    fieldnames.append("frequency")

with path.open("w", encoding="utf-8", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        row.setdefault("file_name", row["photo_id"])
        row.setdefault("frequency", "")
        writer.writerow(row)

print(f"aligned {len(rows)} label rows")
