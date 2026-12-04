FROM python:3.11-slim

# tesseract is the second OCR reader; libgomp1 is needed by onnxruntime
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
# the records, the tuning photos and the hosted demo's snapshot; compose mounts ./data over this for local use
COPY data ./data
COPY demo ./demo
# editable on purpose: the code finds the repo root (.env, data/, .cache/, captures/) from the source folder
RUN pip install --no-cache-dir -e ".[mcp,ocr,capture]"

CMD ["uvicorn", "--factory", "amber_lens.ui.serve:build_app", "--host", "0.0.0.0", "--port", "8000"]
