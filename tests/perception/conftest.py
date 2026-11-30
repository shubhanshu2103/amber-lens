import importlib.util
import json
import urllib.request

import pytest

from amber_lens.perception.config import load_settings
from amber_lens.perception.ocr import OcrUnavailable, find_tesseract


def pytest_configure(config) -> None:
    config.addinivalue_line("markers", "local_model: needs the configured vision provider and both OCR engines")


def _ocr_available() -> bool:
    try:
        find_tesseract()
    except OcrUnavailable:
        return False
    return importlib.util.find_spec("rapidocr") is not None


def _local_model_available() -> bool:
    """The real-model tests run on the default provider: Groq needs its key, Ollama needs the model pulled."""
    settings = load_settings()
    if settings.vision_provider == "groq":
        return bool(settings.groq_api_key) and _ocr_available()
    try:
        with urllib.request.urlopen(f"{settings.ollama_host}/api/tags", timeout=2) as response:
            names = {m["name"] for m in json.load(response)["models"]}
        find_tesseract()
    except (OSError, OcrUnavailable, ValueError, KeyError):
        return False
    return settings.vision_model in names and importlib.util.find_spec("rapidocr") is not None


def pytest_collection_modifyitems(config, items) -> None:
    local = [item for item in items if "local_model" in item.keywords]
    if local and not _local_model_available():
        for item in local:
            item.add_marker(pytest.mark.skip(reason="the vision provider (Groq key or Ollama model) or an OCR engine is missing"))
