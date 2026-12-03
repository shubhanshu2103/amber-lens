"""The single frozen-rules held-out run (#32): ours + baseline, once, on the 15 held-out photos.

    python -m eval.heldout            # writes docs/EVAL_HELDOUT.md for both pipelines

Only run this after `rules-final` is tagged and pushed. Results are committed to docs/RESULTS.md exactly as they
come out: no re-running after seeing them. Uses `allow_heldout=True`, the one deliberate, narrowly-scoped escape
hatch added for this issue; every other caller of the reader/dataset guard leaves that at its default (False).

Several Groq keys are rotated across calls (each account has its own daily token budget); a key that reports a
"tokens per day" limit is dropped from rotation for the rest of this run rather than retried.
"""

from __future__ import annotations

import re
import time
from pathlib import Path

from amber_lens.perception.cache import ResponseCache
from amber_lens.perception.config import load_settings
from amber_lens.perception.dataset import parse_label_rows
from amber_lens.perception.groq import GroqVision
from amber_lens.perception.reader import read_nameplate
from amber_lens.perception.vision import VisionCall, VisionError, VisionPrompt
from amber_lens.schemas import PerceptionResult
from eval.baseline import Baseline
from eval.tuning import DATA, ROOT, Case, Report, SCENARIOS, expected, load_tables, other_room, plant, store_from, \
    to_markdown

HELDOUT = "heldout"
OUT = ROOT / "docs" / "EVAL_HELDOUT.md"
# This script was run from a separate worktree without its own .env, hence the absolute path to the main
# checkout's. A key already at its daily cap is dropped automatically by RotatingGroq, so the full list below
# is safe to keep even on a day when some of them have no headroom left.
ENV_PATH = Path(r"D:\kayaAI\amber-lens\.env")
KEY_NAMES = ["GROQ_API_KEY_rk", "GROQ_API_KEY_vk", "GROQ_API_KEY_mota", "GROQ_API_KEY_mota2", "GROQ_API_KEY_dish"]
MODEL = "qwen/qwen3.8-27b"


def _load_env_keys(path: Path, names: list[str]) -> list[str]:
    text = path.read_text(encoding="utf-8")
    env = dict(m.groups() for m in re.finditer(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$", text, re.MULTILINE))
    missing = [n for n in names if not env.get(n)]
    if missing:
        raise RuntimeError(f"missing keys in {path}: {missing}")
    return [env[n] for n in names]


class RotatingGroq:
    """Same contract as GroqVision.read; round-robins across several keys and permanently drops one that
    reports its own daily (TPD) limit, so the run keeps going on whichever keys still have headroom today."""

    model = MODEL

    def __init__(self, keys: list[str], cache_root: Path) -> None:
        # One shared cache for every key: an answer depends only on the image/prompt, never on which account
        # fetched it, so sharding per key index broke lookups the moment the key list changed shape or order.
        shared_cache = ResponseCache(cache_root / "shared")
        self._visions = [GroqVision(k, MODEL, shared_cache) for k in keys]
        self._alive = list(range(len(self._visions)))
        self._pos = 0

    def read(self, image_path: Path, prompt: VisionPrompt) -> VisionCall:
        if not self._alive:
            raise VisionError("all rotated keys have hit their daily limit")
        tried = 0
        while tried < len(self._alive):
            idx = self._alive[self._pos % len(self._alive)]
            try:
                call = self._visions[idx].read(image_path, prompt)
                self._pos += 1
                return call
            except VisionError as e:
                if "tokens per day" in str(e) or "TPD" in str(e):
                    print(f"  [key index {idx} exhausted for today; dropping from rotation]", flush=True)
                    self._alive.remove(idx)
                    tried = 0
                    continue
                raise
        raise VisionError("all rotated keys have hit their daily limit")


class RotatingReader:
    """A minimal VisionReader (model + .read) wrapping RotatingGroq, for `read_nameplate(..., vision=...)`."""

    def __init__(self, rotating: RotatingGroq) -> None:
        self._rotating, self.model = rotating, rotating.model

    def read(self, image_path: Path, prompt: VisionPrompt) -> VisionCall:
        return self._rotating.read(image_path, prompt)


def load_heldout_labels(data_dir: Path):
    rows = parse_label_rows((data_dir / "labels.csv").read_text(encoding="utf-8"))
    return {r.photo_id: r for r in rows if r.split == HELDOUT}


class Ours:
    """The real checks, on what our reader (via the rotated keys) read."""

    name = "ours"

    def __init__(self, rotating: RotatingGroq) -> None:
        self._vision = RotatingReader(rotating)

    def read(self, photo: Path, oid: str) -> PerceptionResult:
        return read_nameplate(photo, oid, tag_read_ok=True, vision=self._vision, allow_heldout=True)

    def decide(self, photo: Path, perception: PerceptionResult, obs, store, tables) -> dict:
        from amber_lens.verdict.preinstall import check_pre_install
        from amber_lens.verdict.substitution import check_substitution

        return {"pre_install": check_pre_install(obs, perception, store),
                "substitution": check_substitution(obs, perception, store)}


def _obs(photo_id: str, scenario: str, room: str | None, photo: Path, data: Path):
    from amber_lens.schemas import Observation

    return Observation(observation_id=f"{photo_id}:{scenario}:heldout", kind="nameplate", device_id="eval",
                       role="site engineer", room_tag=room, photo_path=str(photo.relative_to(data.parent)))


def _norm(s: str | None) -> str:
    return "".join(ch for ch in (s or "").upper() if ch.isalnum())


def run_one_pipeline(tables, rotating: RotatingGroq, pipeline_name: str, data: Path = DATA) -> Report:
    """Mirrors eval.tuning.run()'s scenario logic, but over the held-out split and with allow_heldout=True."""
    ours = Ours(rotating) if pipeline_name == "ours" else None
    pipeline = ours if ours else Baseline(RotatingReader(rotating))
    report = Report(pipeline=pipeline_name)
    started = time.perf_counter()
    labels = load_heldout_labels(data)
    base = store_from(tables)
    for photo_id, row in sorted(labels.items()):
        photo = data / "photos" / "heldout" / row.file_name
        if not photo.is_file():
            report.skipped["photo not on disk"].append(photo_id)
            continue
        model = row.truth.get("model_number") or ""
        if not model:
            report.skipped["no model in the label"].append(photo_id)
            continue
        report.photos += 1
        if ours is not None:
            perception = ours.read(photo, photo_id)
            report.cost_usd += perception.cost_usd
            report.models.add(perception.model_name)
            got = {_norm(f.value) for f in perception.fields
                   if f.name in ("catalog_number", "model_number") and f.value}
            report.reads["not_read" if not got else "read_right" if _norm(model) in got else "read_wrong"] += 1
        else:
            perception = None
            report.models.add("baseline")

        scheduled = base.schedule_rows(model)
        if not scheduled:
            plan = [("not_in_records", tables, None)]
        else:
            room, record_model = scheduled[0].item.room_tag, scheduled[0].item.model_number
            plan = [(s, plant(tables, record_model, s), other_room(base, room) if s == "wrong_room" else room)
                    for s in SCENARIOS]
        for scenario, planted, scan in plan:
            if planted is None:
                continue
            store = base if planted is tables else store_from(planted)
            obs = _obs(photo_id, scenario, scan, photo, data)
            wanted = {k: w for k in ("pre_install", "substitution") if (w := expected(scenario, k)) is not None}
            got_verdicts = pipeline.decide(photo, perception, obs, store, planted)
            for check, want in wanted.items():
                report.cases.append(Case(photo_id, scenario, check, want, got_verdicts[check], row.readable))
    report.seconds = time.perf_counter() - started
    return report


def _heldout_markdown(report: Report) -> str:
    """eval.tuning.to_markdown() with the tuning-specific title/intro swapped for held-out wording; everything
    else (the table, headline, misses) is generated from this report's own cases, so it is unaffected."""
    text = to_markdown(report)
    lines = text.splitlines()
    run_line_i = next(i for i, l in enumerate(lines) if l.startswith("- Run:"))
    new_title = f"# Held-out eval (#32, single frozen-rules run): {report.pipeline}"
    new_intro = ["Real reader, real Project Alpha records, real checks, on the 15 held-out photos never used while",
                 "tuning (see `eval/heldout.py`). Run once after the `rules-final` tag; not re-run after seeing",
                 "results. Counts, not rates: the set is small."]
    return "\n".join([new_title, "", *new_intro, "", *lines[run_line_i:]]) + "\n"


def main() -> None:
    keys = _load_env_keys(ENV_PATH, KEY_NAMES)
    cache_root = ROOT / ".cache" / "perception" / "heldout"
    tables = load_tables(DATA / "records")
    for pipeline_name in ("ours", "baseline"):
        rotating = RotatingGroq(keys, cache_root / pipeline_name)
        print(f"\n=== running {pipeline_name} on held-out ===", flush=True)
        report = run_one_pipeline(tables, rotating, pipeline_name)
        text = _heldout_markdown(report)
        out = OUT if pipeline_name == "ours" else OUT.with_name("EVAL_HELDOUT_BASELINE.md")
        out.write_text(text, encoding="utf-8")
        print(text)


if __name__ == "__main__":
    main()
