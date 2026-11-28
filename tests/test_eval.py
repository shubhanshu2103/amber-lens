from pathlib import Path

import pytest

from eval.run_eval import DummyPipeline, score


def test_dummy_pipeline_scores_safely(tmp_path: Path):
    rows = [
        {
            "_photo_path": str(tmp_path / "normal.jpg"),
            "true_verdict": "GO",
            "planted_problem": "none",
        }
    ]
    totals = score(rows, DummyPipeline())
    assert totals.total == 1
    assert totals.abstentions == 1
    assert totals.wrong_gos == 0
    assert totals.go_expected == 1


def test_missing_true_verdict_is_rejected(tmp_path: Path, monkeypatch):
    from eval.run_eval import load_labels

    data_dir = tmp_path / "data"
    photo_dir = data_dir / "photos" / "tuning"
    photo_dir.mkdir(parents=True)
    (photo_dir / "fx_01.jpg").write_bytes(b"not used")
    (data_dir / "labels.csv").write_text(
        "photo_id,file_name,split,true_verdict,planted_problem\nfx_01,fx_01.jpg,tuning,,none\n",
        encoding="utf-8",
    )
    monkeypatch.setattr("eval.run_eval.DATA_DIR", data_dir)
    monkeypatch.setattr("eval.run_eval.LABELS_PATH", data_dir / "labels.csv")

    with pytest.raises(SystemExit, match="has no true_verdict"):
        load_labels("tuning")


def test_amber_pipeline_returns_planted_verdicts():
    from eval.amber_lens import AmberLensPipeline
    from amber_lens.schemas import VerdictCode

    pipeline = AmberLensPipeline()
    labels = pipeline.labels
    cases = {
        "wrong_rating": VerdictCode.DEVIATES,
        "wrong_room": VerdictCode.HOLD,
        "short_delivery": VerdictCode.SHORT,
        "over_delivery": VerdictCode.OVER,
        "no_po_line": VerdictCode.CANT_MATCH,
    }
    for problem, expected in cases.items():
        file_name = next(name for name, row in labels.items() if row["planted_problem"] == problem)
        split = labels[file_name]["split"]
        photo = Path(__file__).resolve().parents[1] / "data" / "photos" / split / file_name
        assert pipeline.run(photo).verdict == expected


def test_baseline_accepts_groq_credentials(monkeypatch):
    from eval.baseline import BaselinePipeline

    monkeypatch.delenv("VISION_MODEL_NAME", raising=False)
    monkeypatch.delenv("VISION_MODEL_API_KEY", raising=False)
    monkeypatch.delenv("VISION_MODEL_ENDPOINT", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_MODEL", "test-model")

    pipeline = BaselinePipeline()
    assert pipeline.model == "test-model"
    assert pipeline.api_key == "test-key"
    assert pipeline.endpoint == "https://api.groq.com/openai/v1/chat/completions"
