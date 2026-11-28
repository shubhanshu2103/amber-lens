# Review UI (#29)

Two screens in one Streamlit app:

- **Verdicts:** one card per check with the photo, each field read and its evidence crop, the checks against the
  records with their sources, the verdict, the confidence and why, and the next action.
- **Site PR queue:** open Site PRs with the finding, the record change and the self-check note. The project manager
  approves or rejects with a note, an approved change is written once and read back, and the full status history
  comes from the ledger.

## Run

```bash
pip install -e ".[ui,ocr,capture]"
python -m amber_lens.ui.demo            # reads tuning photos, writes .cache/review_demo
streamlit run src/amber_lens/ui/app.py
```

The demo uses real tuning photos, the real reader, the real verdict checks and the real Site PR ledger. The records
are synthetic, written around each photo's labels with one planted problem per scene (wrong room, changed rating,
short and over delivery on the synthetic ticket), and so are the room scans. Rerun the demo command to reset the queue.

## Data source

`AMBER_REVIEW_API` unset: the demo folder (`AMBER_REVIEW_DEMO`, default `.cache/review_demo`).
`AMBER_REVIEW_API=http://host:port`: Site PRs come from the review API (#52). Verdict cards, ledger history and
writing still use the demo folder until the API serves them (#28).
