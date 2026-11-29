import csv
import shutil
from pathlib import Path

import pytest
from fakes import model_field, rating

from amber_lens.records.store import RecordStore
from amber_lens.schemas import PerceptionResult, VerdictCode
from eval.tuning import EXPECTED, Planted, expected, outcome, run, to_markdown

GO, HOLD, CANT, DEV = VerdictCode.GO, VerdictCode.HOLD, VerdictCode.CANT_MATCH, VerdictCode.DEVIATES
REAL = Path(__file__).parent.parent / "data"


def test_outcome_buckets():
    assert outcome(GO, frozenset({GO})) == "correct"
    assert outcome(GO, frozenset({HOLD})) == "wrong_go"
    assert outcome(CANT, frozenset({HOLD})) == "abstained"
    assert outcome(HOLD, frozenset({GO})) == "wrong_call"


def test_a_hard_to_read_plate_may_go_to_a_person_but_never_to_a_wrong_go():
    want = expected("wrong_room", "pre_install", readable=False)
    assert outcome(CANT, want) == "correct" and outcome(GO, want) == "wrong_go"
    assert expected("wrong_room", "substitution", readable=True) is None  # not scored there


@pytest.fixture
def store():
    return RecordStore.from_csv_dir(REAL / "records")


def test_planted_records_change_only_the_one_model(store):
    pend = Planted(store, "M3538", "unapproved")
    assert pend.submittal_for_model("M3538").item.status == "pending"
    assert pend.submittal_for_model("EPT0754").item.status == "approved"
    assert Planted(store, "M3538", "not_on_schedule").schedule_rows("M3538") == []
    assert Planted(store, "M3538", "wrong_rating").submittal_for_model("M3538").item.ratings["voltage"] == "600 V"


def _data_dir(tmp_path, readable="yes"):
    with open(REAL / "labels.csv", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames
    (tmp_path / "photos" / "tuning").mkdir(parents=True)
    (tmp_path / "photos" / "tuning" / "m.jpg").write_bytes(b"x")
    row = dict.fromkeys(header, "")
    row.update(photo_id="m.jpg", split="tuning", readable=readable, model_number="M3538")
    with open(tmp_path / "labels.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        w.writerow(row)
    return tmp_path


def perfect_read(store):
    ratings = store.submittal_for_model("M3538").item.ratings

    def read(path, oid):
        fields = [model_field("M3538"), *(rating(k, v) for k, v in ratings.items())]
        return PerceptionResult(observation_id=oid, fields=fields, tag_read_ok=True, model_name="fake", latency_ms=1,
                                cost_usd=0.0)

    return read


def test_a_perfect_read_is_right_in_every_scenario(tmp_path, store):
    report = run(store, perfect_read(store), _data_dir(tmp_path))
    assert report.photos == 1 and report.reads["read_right"] == 1
    assert {(c.scenario, c.check) for c in report.cases} == {(s, k) for s, m in EXPECTED.items() for k in m}
    assert report.counts()["correct"] == len(report.cases), [(c.scenario, c.check, c.why) for c in report.cases]
    assert "**Wrong GOs: 0**" in to_markdown(report)


def test_an_unread_plate_abstains_and_never_goes(tmp_path, store):
    def blind(path, oid):
        return PerceptionResult(observation_id=oid, fields=[], tag_read_ok=True, model_name="fake", latency_ms=1,
                                cost_usd=0.0)

    report = run(store, blind, _data_dir(tmp_path))
    c = report.counts()
    assert c["wrong_go"] == 0 and c["abstained"] > 0 and report.reads["not_read"] == 1
    assert "| m.jpg | clean | pre_install | GO | CANT_MATCH |" in to_markdown(report)


def test_held_out_photos_are_never_opened(tmp_path, store, monkeypatch):
    data = _data_dir(tmp_path)
    shutil.move(data / "photos" / "tuning", data / "photos" / "heldout")
    (data / "photos" / "tuning").mkdir()
    opened = []
    report = run(store, lambda p, o: opened.append(p), data)
    assert opened == [] and report.photos == 0
