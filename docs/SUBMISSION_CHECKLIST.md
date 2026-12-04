# Submission checklist (Dec 4, buffer to Dec 6)

What is done, and what is still needed before the Devpost form is submitted (#36). Update the boxes as you go.

## Still to do

- [ ] **Record the demo video, 5 minutes or less (#34, Vrushali).** Script and shot list: `docs/pitch/demo_script.md`.
      Run `python -m amber_lens.ui.runner`, then `python -m amber_lens.ui.serve`. Keep the yellow "synthetic" tags visible.
      Upload it, then paste the link into the Devpost form and into `docs/DEVPOST.md`.
- [ ] **Make the slides (#35).** Issue #35 was closed on the outline, not on finished slides. Build them from
      `docs/pitch/deck_outline.md` (9 slides). Slide 7 uses the numbers in `docs/RESULTS.md`, copied unchanged. Link or
      attach the deck on Devpost.
- [ ] **Submit on Devpost (#36, Shubhanshu).** Copy each section from `docs/DEVPOST.md`. Add a screenshot of the
      submission to #36.
- [ ] **Confirm the team list.** The names and affiliations in `README.md` and `docs/DEVPOST.md` come from the repo and
      from Shubhanshu. Vikas's full name is not in the repo, so each person should check their own line (full name,
      affiliation) before it goes on the form.
- [ ] **Give judges a way to try the live scan.** The dashboard (https://amber-lens.onrender.com/ui) is open. Scanning at
      `/live` needs `AMBER_ACCESS_CODE` (Render dashboard, service `amber-lens`, Environment tab). Put the code in the
      Devpost "testing instructions" field, not in the repo. Open the URL a minute before judging: the free plan sleeps.
- [ ] **Keep the Groq key's daily budget free** while judging: no long evals on the same key.

## Decisions for the team

- [ ] **Photo rights.** 34 of the 45 committed photos have no recorded redistribution licence (see `data/SOURCES.md`).
      The repo is public. Decide whether to keep them public for the judging period.
- [ ] **GitHub repo page.** There is no description or topics yet. Suggested description: "Phone-camera checks on a
      construction site that end in a reviewable Site PR. Kaya AI Grand Challenge, Track 02."

## Done

| Area | State | Where |
| --- | --- | --- |
| Three checks (pre-install, substitution, gate) | Done, tested | `src/amber_lens/verdict/` |
| Site PR lifecycle: ledger, write once, read-back verify, self-check, reopen | Done, tested | `src/amber_lens/sitepr/` |
| Perception: capture page, reader with OCR-must-confirm, injection flag, tickets | Done | `src/amber_lens/perception/` |
| Records, API, MCP server (6 tools), one-command setup | Done | `src/amber_lens/records/`, `api/`, `mcp_server/` |
| Review dashboard, "Approve and write" through the API | Done | `src/amber_lens/ui/` |
| Hosted demo with gated live scan | Live | https://amber-lens.onrender.com, `deploy/README.md` |
| Labels: 45 photos, human-checked | Done | `data/labels.csv`, `data/SOURCES.md` |
| Tuning-set eval (ours) | Done: 0 wrong GOs of 267 | `docs/EVAL_TUNING.md` |
| Tuning-set baseline | Partial (free-tier quota) | `docs/EVAL_TUNING_BASELINE.md` |
| Held-out run, ours and baseline, once on frozen rules | Done: 0 vs 18 wrong GOs of 142 | `docs/RESULTS.md`, tag `rules-final` |
| Licence | MIT for the code | `LICENSE` |
| Secrets in git | None found | scanned for key patterns on Dec 4 |

## Known gaps (stated in the README and on the form)

- Plates with two rating sets do not read a current or voltage (#61, open): the main cause of misses.
- Records are synthetic; room scans in the eval are simulated; a typed room tag never returns GO.
- Labels were checked by one person. The baseline on the tuning set is partial.
- Dropped on purpose: team photos and datasheets (#5), mentor hours (#2).
