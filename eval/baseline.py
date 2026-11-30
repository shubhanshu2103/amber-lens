"""Baseline (#30): one multimodal model, the photo and the records in one prompt, asked for the verdicts. No rules.

    python -m eval.tuning --pipeline baseline     # scores it on the same cases as ours

This is the column that makes our numbers mean something, so it is built to be fair, not weak:
- the same vision model our reader uses (Groq), the same photo, the same scanned room;
- the full record tables, with the scenario's planted change, so it sees exactly what our checks see. It is never
  given the label or told which record is the right one (an earlier draft put the label's model in the prompt);
- the verdicts are defined in plain words, the way a person would be told. There are no format rules, no
  deterministic checks, no OCR cross-check and no "flag, never guess" instruction.

One call answers both checks for a photo in one scenario. Answers are cached on disk per photo and prompt, so a rerun
costs nothing. Photos with a face are never sent (the same check as the reader).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from amber_lens.perception.cache import ResponseCache
from amber_lens.perception.faces import FaceInPhoto
from amber_lens.perception.vision import VisionError, VisionPrompt
from amber_lens.schemas import BBox, CheckResult, Observation, SourceRef, Verdict, VerdictCode

PROMPT_VERSION = "baseline-v1"
ALLOWED = {"pre_install": {"GO", "HOLD", "CANT_MATCH"}, "substitution": {"GO", "DEVIATES", "CANT_MATCH"}}

QUESTION = """You are checking a piece of equipment on a construction site. The photo shows its nameplate.
It was scanned in room {room}.

Answer two questions using the photo and the project records below.

1. pre_install: may this item be installed here?
   GO if the model on the nameplate is on the equipment schedule for this room, is on a purchase order line, and its
   submittal is approved (or approved as noted). HOLD if it is scheduled for a different room, has no purchase order
   line, or its submittal is not approved. CANT_MATCH if you cannot tell.
2. substitution: does the item match its approved submittal?
   GO if the model and every approved rating match the nameplate. DEVIATES if an approved rating differs from the
   nameplate. CANT_MATCH if you cannot tell.

A submittal's allowed suffixes are approved variants of its model.

Reply with JSON only: {{"pre_install": "...", "substitution": "...", "explanation": "one sentence"}}

PROJECT RECORDS
{records}
"""


def records_text(tables: dict[str, list[dict[str, str]]]) -> str:
    """The three tables the two checks need, compact (the free tier allows 8K tokens a minute, images included)."""
    out = ["Equipment schedule (equipment_tag, model_number, room_tag):"]
    out += [f"{r['equipment_tag']}, {r['model_number']}, {r['room_tag']}" for r in tables.get("schedule", [])]
    out += ["", "Purchase order lines (po_number, line, equipment_tag, model_number, qty, submittal_id):"]
    out += [f"{r['po_number']}, {r['line']}, {r['equipment_tag']}, {r['model_number']}, {r['qty']}, {r['submittal_id']}"
            for r in tables.get("po_lines", [])]
    out += ["", "Submittals (submittal_id, model_number, status, approved ratings, allowed suffixes):"]
    for r in tables.get("submittals", []):
        ratings = json.loads(r.get("ratings") or "{}")
        rated = "; ".join(f"{k} {v}" for k, v in ratings.items()) or "none"
        out.append(f"{r['submittal_id']}, {r['model_number']}, {r['status']}, {rated}, "
                   f"{(r.get('allowed_suffixes') or '').replace('|', ' ') or 'none'}")
    return "\n".join(out)


def prompt_for(room: str | None, tables) -> VisionPrompt:
    text = QUESTION.format(room=room or "unknown", records=records_text(tables))
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    return VisionPrompt(version=f"{PROMPT_VERSION}-{digest}", text=text, fields=("pre_install", "substitution"))


def parse(raw: str) -> dict:
    try:
        answer = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return {}
    return answer if isinstance(answer, dict) else {}


def to_verdict(check: str, answer: dict, obs: Observation, photo: Path) -> Verdict:
    """The model's answer as a Verdict the harness can score. Anything outside the check's allowed answers is
    CANT_MATCH. The model gives no sources or confidence of its own, so the source is the photo and confidence is 0."""
    said = str(answer.get(check, "")).strip().upper().replace(" ", "_")
    code = VerdictCode(said) if said in ALLOWED[check] else VerdictCode.CANT_MATCH
    src = SourceRef(kind="photo_crop", ref_id=photo.name, detail="whole photo", bbox=BBox(x=0, y=0, w=1, h=1))
    return Verdict(
        verdict_id=f"baseline-{obs.observation_id}-{check}", observation_id=obs.observation_id, check_type=check,
        verdict=code, checks=[CheckResult(name="baseline_answer", passed=True if code == VerdictCode.GO else None,
                                          found=said or None, sources=[src])],
        confidence=0.0, needs_human=True, explanation=str(answer.get("explanation") or answer.get("error") or ""),
        sources=[src], flags=["baseline"],
    )


class Baseline:
    name = "baseline"

    def __init__(self, vision):
        self.vision = vision  # anything with .read(image_path, VisionPrompt) -> VisionCall, e.g. GroqVision

    @classmethod
    def from_settings(cls) -> Baseline:
        from amber_lens.perception.config import load_settings
        from amber_lens.perception.groq import GroqVision

        s = load_settings()
        return cls(GroqVision(s.groq_api_key, s.groq_model, ResponseCache(s.cache_dir / "baseline")))

    def decide(self, photo: Path, perception, obs: Observation, store, tables) -> dict[str, Verdict]:
        try:
            answer = parse(self.vision.read(photo, prompt_for(obs.room_tag, tables)).raw_text)
        except (VisionError, FaceInPhoto) as e:
            answer = {"error": f"no answer: {e}"}
        return {check: to_verdict(check, answer, obs, photo) for check in ALLOWED}
