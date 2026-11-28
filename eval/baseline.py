"""Multimodal baseline: one prompt, no deterministic Amber Lens checks."""

from __future__ import annotations

import base64
import csv
import io
import json
import os
import time
import urllib.request
import urllib.error
from pathlib import Path

from dotenv import load_dotenv
from PIL import Image

from amber_lens.schemas import BBox, CheckResult, SourceRef, Verdict, VerdictCode


class BaselinePipeline:
    def __init__(self) -> None:
        load_dotenv()
        self.model = os.getenv("VISION_MODEL_NAME") or os.getenv("GROQ_MODEL", "")
        self.api_key = os.getenv("VISION_MODEL_API_KEY") or os.getenv("GROQ_API_KEY", "")
        self.endpoint = os.getenv(
            "VISION_MODEL_ENDPOINT",
            "https://api.openai.com/v1/chat/completions"
            if os.getenv("VISION_MODEL_API_KEY")
            else "https://api.groq.com/openai/v1/chat/completions",
        )
        if not self.model:
            raise RuntimeError("VISION_MODEL_NAME is required for the baseline")
        if not self.api_key:
            raise RuntimeError("VISION_MODEL_API_KEY is required for the baseline")

    def run(self, photo_path: Path) -> Verdict:
        extension = photo_path.suffix.lower()
        mime = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".webp": "image/jpeg",
        }.get(extension, "application/octet-stream")
        with Image.open(photo_path) as image:
            image.load()
            image.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
            if image.mode not in {"RGB", "L"}:
                image = image.convert("RGB")
            buffer = io.BytesIO()
            image_format = "PNG" if extension == ".png" else "JPEG"
            image.save(buffer, format=image_format, optimize=True, quality=70)
        image = base64.b64encode(buffer.getvalue()).decode("ascii")
        records = self._load_records(photo_path)
        prompt = (
            "Inspect the photo and the project records. "
            "Return only a JSON object matching the Verdict schema. "
            "Use CANT_MATCH for uncertain evidence; never guess. "
            "Required fields: verdict_id, observation_id, check_type (pre_install/substitution/gate), "
            "verdict (GO/HOLD/DEVIATES/SHORT/OVER/CANT_MATCH), checks, confidence (0-1), "
            "needs_human, explanation, sources (including kind and ref_id), and optional flags. "
            "Do not use format rules or deterministic business checks.\n"
            f"Project records:\n{records}"
        )
        payload = {
            "model": self.model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{image}"}},
                    ],
                }
            ],
        }
        request = urllib.request.Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "User-Agent": "amber-lens/0.1",
            },
            method="POST",
        )

        started = time.perf_counter()
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=60) as response:
                    body = json.load(response)
                break
            except urllib.error.HTTPError as exc:
                if exc.code != 429 or attempt == 3:
                    raise
                retry_after = exc.headers.get("retry-after")
                time.sleep(float(retry_after) if retry_after and retry_after.replace(".", "").isdigit() else 60.0)
        elapsed_ms = int((time.perf_counter() - started) * 1000)

        content = body["choices"][0]["message"]["content"]
        if content.startswith("```"):
            content = content.strip("`")
            if content.startswith("json"):
                content = content[4:].strip()
        try:
            data = json.loads(content)
            check_type = str(data.get("check_type", "pre_install")).lower()
            if check_type not in {"pre_install", "substitution", "gate"}:
                check_type = "substitution" if "substitut" in check_type else "pre_install"
            raw_verdict = str(data.get("verdict", "")).upper()
            verdict_code = {
                "GO": "GO",
                "MATCH": "GO",
                "MATCHED": "GO",
                "HOLD": "HOLD",
                "MISMATCH": "DEVIATES",
                "DEVIATES": "DEVIATES",
                "SHORT": "SHORT",
                "OVER": "OVER",
            }.get(raw_verdict, "CANT_MATCH")
            source = SourceRef(
                kind="photo_crop",
                ref_id=photo_path.name,
                bbox=BBox(x=0, y=0, w=1, h=1),
            )
            normalized_checks = []
            for raw_check in data.get("checks", []):
                if not isinstance(raw_check, dict):
                    continue
                status = str(raw_check.get("status", "")).upper()
                normalized_checks.append(CheckResult(
                    name=str(raw_check.get("field", raw_check.get("name", "baseline_field"))),
                    passed=True if status in {"MATCH", "MATCHED", "PASS", "YES"} else (
                        False if status in {"MISMATCH", "FAIL", "NO"} else None
                    ),
                    found=str(raw_check.get("value", "")) or None,
                    match_type="exact" if status in {"MATCH", "MATCHED"} else "none",
                    sources=[source],
                ))
            data = {
                "verdict_id": str(data.get("verdict_id") or f"baseline-{photo_path.stem}"),
                "observation_id": str(data.get("observation_id") or f"baseline-observation-{photo_path.stem}"),
                "check_type": check_type,
                "verdict": verdict_code,
                "checks": normalized_checks or [CheckResult(
                    name="baseline_evidence",
                    passed=None,
                    match_type="none",
                    sources=[source],
                )],
                "confidence": max(0.0, min(1.0, float(data.get("confidence", 0.0)))),
                "needs_human": bool(data.get("needs_human", verdict_code == "CANT_MATCH")),
                "explanation": str(data.get("explanation") or "Baseline multimodal verdict."),
                "sources": [source],
                "flags": ["baseline_no_rules"],
            }
            verdict = Verdict.model_validate(data)
        except (json.JSONDecodeError, ValueError, TypeError):
            source = SourceRef(
                kind="photo_crop",
                ref_id=photo_path.name,
                bbox=BBox(x=0, y=0, w=1, h=1),
            )
            verdict = Verdict(
                verdict_id=f"baseline-{photo_path.stem}",
                observation_id=f"baseline-observation-{photo_path.stem}",
                check_type="pre_install",
                verdict=VerdictCode.CANT_MATCH,
                checks=[CheckResult(
                    name="baseline_output_schema",
                    passed=None,
                    match_type="none",
                    sources=[source],
                )],
                confidence=0.0,
                needs_human=True,
                explanation="Baseline did not return a complete Verdict schema.",
                sources=[source],
                flags=["baseline_schema_fallback"],
            )
        object.__setattr__(verdict, "_cost_usd", float(body.get("usage", {}).get("cost", 0.0)))
        object.__setattr__(verdict, "_elapsed_ms", elapsed_ms)
        return verdict

    @staticmethod
    def _load_records(photo_path: Path) -> str:
        data_dir = Path(__file__).resolve().parents[1] / "data"
        label_row = {}
        with (data_dir / "labels.csv").open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                if row.get("file_name", "") == photo_path.name:
                    label_row = row
                    break
        model = label_row.get("model_number", "").strip()
        sections = [f"label_row: {model or 'unknown model'}"]
        for name in ("submittals.csv", "po_lines.csv", "schedule.csv", "deliveries.csv"):
            csv_path = data_dir / "records" / name
            if not csv_path.is_file():
                continue
            with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
                rows = [
                    row for row in csv.DictReader(handle)
                    if model and model in " ".join(str(value) for value in row.values())
                ]
            if rows:
                sections.append(f"{name}:")
                sections.extend(", ".join(f"{key}={value}" for key, value in row.items()) for row in rows)
        return "\n".join(sections)
