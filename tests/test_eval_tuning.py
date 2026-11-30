import csv
from pathlib import Path

import pytest
from fakes import model_field, rating

from amber_lens.perception.dataset import DatasetError
from amber_lens.records.store import RecordStore
from amber_lens.schemas import PerceptionResult, VerdictCode
from eval.tuning import EXPECTED, SCENARIOS, expected, load_tables, outcome, plant, run, store_from, to_markdown

GO, HOLD, CANT, DEV = VerdictCode.GO, VerdictCode.HOLD, VerdictCode.CANT_MATCH, VerdictCode.DEVIATES
REAL = Path(__file__).parent.parent / "data"


def test_outcome_buckets():
    assert outcome(GO, frozenset({GO})) == "correct"
    assert outcome(GO, frozenset({HOLD})) == "wrong_go"
    assert outcome(CANT, frozenset({HOLD})) == "abstained"
    assert outcome(HOLD, frozenset({GO})) == "wrong_call"


def test_a_hard_to_read_plate_may_go_to_a_person_but_it_is_not_counted_as_correct():
    want = expected("wrong_room", "pre_install")
    assert outcome(CANT, want, readable=False) == "abstained_ok"
    assert outcome(CANT, want, readable=True) == "abstained"
    assert outcome(GO, want, readable=False) == "wrong_go"
    assert expected("wrong_room", "substitution") is None  # not scored there


@pytest.fixture
def tables():
    return load_tables(REAL / "records")


@pytest.fixture
def store(tables):
    return store_from(tables)


def test_the_store_built_from_tables_matches_the_csv_loader(tables):
    a, b = store_from(tables), RecordStore.from_csv_dir(REAL / "records")
    assert a.submittal_for_model("M3538").item == b.submittal_for_model("M3538").item
    assert [m.item for m in a.po_lines("EPT0754")] == [m.item for m in b.po_lines("EPT0754")]


def test_planted_records_change_only_the_one_model(tables):
    pend = store_from(plant(tables, "M3538", "unapproved"))
    assert pend.submittal_for_model("M3538").item.status == "pending"
    assert pend.submittal_for_model("EPT0754").item.status == "approved"
    assert store_from(plant(tables, "M3538", "not_on_schedule")).schedule_rows("M3538") == []
    assert store_from(plant(tables, "M3538", "no_po_line")).po_lines("M3538") == []
    wrong = store_from(plant(tables, "M3538", "wrong_rating"))
    assert wrong.submittal_for_model("M3538").item.ratings["voltage"] == "600 V"
    assert tables["submittals"][0]["status"] == "approved"  # the original tables are never touched


def test_an_approved_suffix_is_found_as_an_alias_of_the_shortened_model(tables):
    suffixed = store_from(plant(tables, "GS 632-2 B34", "approved_suffix"))
    m = suffixed.submittal_for_model("GS 632-2 B34")
    assert m.match_type == "alias" and m.item.model_number == "GS 632-2 B" and "34" in m.item.allowed_suffixes
    assert suffixed.schedule_rows("GS 632-2 B34")[0].match_type == "alias"


def _data_dir(tmp_path, readable="yes", photo_id="m.jpg", model="M3538", true_verdict=""):
    with open(REAL / "labels.csv", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames
    (tmp_path / "photos" / "tuning").mkdir(parents=True)
    (tmp_path / "photos" / "tuning" / "m.jpg").write_bytes(b"x")
    row = dict.fromkeys(header, "")
    row.update(photo_id=photo_id, split="tuning", readable=readable, model_number=model, true_verdict=true_verdict)
    with open(tmp_path / "labels.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        w.writerow(row)
    return tmp_path


def perfect_read(store, as_read="M3538"):
    ratings = store.submittal_for_model("M3538").item.ratings

    def read(path, oid):
        fields = [model_field(as_read), *(rating(k, v) for k, v in ratings.items())]
        return PerceptionResult(observation_id=oid, fields=fields, tag_read_ok=True, model_name="fake", latency_ms=1,
                                cost_usd=0.0)

    return read


def test_a_perfect_read_is_right_in_every_scenario(tmp_path, tables, store):
    report = run(tables, perfect_read(store), _data_dir(tmp_path))
    assert report.photos == 1 and report.reads["read_right"] == 1
    assert {(c.scenario, c.check) for c in report.cases} == {(s, k) for s in SCENARIOS for k in EXPECTED[s]}
    assert report.counts()["correct"] == len(report.cases), [(c.scenario, c.check, c.why) for c in report.cases]
    assert "**Wrong GOs: 0**" in to_markdown(report)


def test_an_unread_plate_abstains_and_never_goes(tmp_path, tables):
    def blind(path, oid):
        return PerceptionResult(observation_id=oid, fields=[], tag_read_ok=True, model_name="fake", latency_ms=1,
                                cost_usd=0.0)

    report = run(tables, blind, _data_dir(tmp_path))
    c = report.counts()
    assert c["wrong_go"] == 0 and c["abstained"] > 0 and report.reads["not_read"] == 1
    assert "| m.jpg | clean | pre_install | GO | CANT_MATCH |" in to_markdown(report)


def test_a_reformatted_read_still_gets_the_planted_change(tmp_path, tables, store):
    report = run(tables, perfect_read(store, as_read="M-3538"), _data_dir(tmp_path))
    assert report.counts()["wrong_go"] == 0
    assert report.verdicts("wrong_rating", "substitution")[DEV] == 1
    assert report.verdicts("unapproved", "pre_install")[HOLD] == 1


def test_an_unreadable_plate_counts_as_neither_a_go_nor_a_catch(tmp_path, tables):
    def blind(path, oid):
        return PerceptionResult(observation_id=oid, fields=[], tag_read_ok=True, model_name="fake", latency_ms=1,
                                cost_usd=0.0)

    report = run(tables, blind, _data_dir(tmp_path, readable="no"))
    want_not_go = sum(1 for s_ in SCENARIOS for w in EXPECTED[s_].values() if GO not in w and CANT in w)
    assert report.counts()["correct"] == want_not_go  # only the not-GO expectations; no abstention is called correct
    text = to_markdown(report, when="t", commit="c")
    assert "pre-install **0 of 1**" in text and "**0 of 1**; 1 more went to a person" in text


def test_a_model_missing_from_the_records_is_scored_as_must_not_go(tmp_path, tables, store):
    report = run(tables, perfect_read(store, as_read="ZZ-9"), _data_dir(tmp_path, model="ZZ-9"))
    assert {c.scenario for c in report.cases} == {"not_in_records"}
    assert report.counts()["wrong_go"] == 0


def test_a_photo_not_on_disk_is_listed_with_its_reason(tmp_path, tables, store):
    report = run(tables, perfect_read(store), _data_dir(tmp_path, photo_id="gone.jpg"))
    assert report.skipped == {"photo not on disk": ["gone.jpg"]}


def test_a_filled_true_verdict_is_refused_not_ignored(tmp_path, tables, store):
    with pytest.raises(ValueError, match="true_verdict"):
        run(tables, perfect_read(store), _data_dir(tmp_path, true_verdict="HOLD"))


def test_a_row_pointing_into_the_held_out_set_stops_the_run(tmp_path, tables):
    opened = []
    with pytest.raises(DatasetError):
        run(tables, lambda p, o: opened.append(p), _data_dir(tmp_path, photo_id="../heldout/x.jpg"))
    assert opened == []
