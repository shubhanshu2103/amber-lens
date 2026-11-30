import json
from pathlib import Path

import pytest
from test_eval_tuning import REAL, _data_dir

from amber_lens.perception.vision import VisionCall, VisionError
from amber_lens.schemas import VerdictCode
from eval.baseline import Baseline, parse, prompt_for, records_text, to_verdict
from eval.tuning import SCENARIOS, load_tables, plant, run, to_markdown


class FakeVision:
    """Answers with a fixed reply, or a function of the prompt; records every prompt it was shown."""

    def __init__(self, reply):
        self.reply, self.prompts = reply, []

    def read(self, image_path, prompt):
        self.prompts.append(prompt.text)
        reply = self.reply(prompt.text) if callable(self.reply) else self.reply
        if isinstance(reply, Exception):
            raise reply
        return VisionCall("fake", prompt.version, "0" * 64, json.dumps(reply), 1, 0, False)


@pytest.fixture
def tables():
    return load_tables(REAL / "records")


def no_read(path, oid):
    from amber_lens.schemas import PerceptionResult

    return PerceptionResult(observation_id=oid, fields=[], tag_read_ok=True, model_name="fake", latency_ms=1,
                            cost_usd=0.0)


def test_the_prompt_carries_the_planted_records_but_never_the_label(tmp_path, tables):
    vision = FakeVision({"pre_install": "GO", "substitution": "GO"})
    run(tables, no_read, _data_dir(tmp_path), pipeline=Baseline(vision))
    assert len(vision.prompts) == len(SCENARIOS)  # one call per scenario (M3538 can be planted in every one)
    assert any("M3538, pending" in p for p in vision.prompts)  # the unapproved scenario's change is visible
    assert all("readable" not in p and "human_checked" not in p for p in vision.prompts)


def test_a_baseline_that_always_says_go_is_scored_as_wrong_gos(tmp_path, tables):
    report = run(tables, no_read, _data_dir(tmp_path), pipeline=Baseline(FakeVision({"pre_install": "GO",
                                                                                      "substitution": "GO"})))
    assert report.counts()["wrong_go"] > 0 and report.pipeline == "baseline"
    assert "# Tuning-set eval: baseline" in to_markdown(report, when="t", commit="c")


def test_an_answer_outside_the_allowed_verdicts_or_a_failed_call_is_cant_match(tmp_path):
    from eval.tuning import _obs

    obs = _obs("m.jpg", "clean", "R-401", tmp_path / "m.jpg", tmp_path)
    assert to_verdict("pre_install", {"pre_install": "DEVIATES"}, obs, Path("m.jpg")).verdict == VerdictCode.CANT_MATCH
    assert to_verdict("substitution", {"substitution": "deviates"}, obs, Path("m.jpg")).verdict == VerdictCode.DEVIATES
    assert parse("not json") == {}
    out = Baseline(FakeVision(VisionError("down"))).decide(Path("m.jpg"), None, obs, None, {})
    assert {v.verdict for v in out.values()} == {VerdictCode.CANT_MATCH} and "down" in out["pre_install"].explanation


def test_records_text_lists_every_row_with_ratings_and_suffixes(tables):
    text = records_text(plant(tables, "GS 632-2 B34", "approved_suffix"))
    assert text.count("\n") > len(tables["schedule"]) + len(tables["po_lines"]) + len(tables["submittals"])
    assert "GS 632-2 B, approved" in text and ", 34" in text


def test_a_different_planted_change_is_a_different_cached_prompt(tables):
    a = prompt_for("R-401", plant(tables, "M3538", "clean"))
    b = prompt_for("R-401", plant(tables, "M3538", "unapproved"))
    assert a.version != b.version and a.version == prompt_for("R-401", plant(tables, "M3538", "clean")).version
