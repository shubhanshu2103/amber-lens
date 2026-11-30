# Devpost submission (draft, #36)

Paste-ready text for the Devpost form. Fill the `TODO` lines before submitting. Numbers come from `docs/EVAL_TUNING.md` (as corrected in #63)
and, after #32, `docs/RESULTS.md`. Replace the tuning numbers with the held-out ones then, exactly as they come out.

## Form fields

- **Track:** 02, Contextual Intelligence
- **Problem we chose:** "Is this the right thing, in the right place?", closed through to "What should happen next?"
- **Division:** Students
- **Repo:** TODO (public link, or access for the judges)
- **Video (<= 5 min):** TODO (#34)
- **Deck:** TODO (#35)
- **Team (name, affiliation):**
  - Shubhanshu Dubey, TODO
  - Vrushali, TODO
  - Koushik Mishra, BS in Data Science and Applications, IIT Madras
  - Vikas, TODO

## Tagline

Phone-camera checks on a construction site that end in a reviewable Site PR, not a guess.

## Inspiration

On a data center build, hundreds of small checks happen every day from memory and phone calls: is this the motor we
approved, is it in the right room, did the whole delivery arrive? The answer is already in the project's records (POs,
approved submittals, the equipment schedule), but nobody on site can reach it in the ten seconds they have. A wrong
motor lifted into place costs days. A short delivery signed for costs money.

## What it does

Point a phone at a nameplate, a crate label or a delivery ticket, scan the room tag, and Amber Lens answers with one of
six verdicts, each with its evidence:

- **GO**: item, room and approval all match, and every check cites its source
- **HOLD**: right item, wrong place, or not approved
- **DEVIATES**: the nameplate differs from the approved submittal (for example a different voltage)
- **SHORT / OVER**: the delivery count differs from what the PO line still expects
- **CANT_MATCH**: not enough evidence, so it goes to a person

Every mismatch becomes a **Site PR**: a proposed change to the records with the photo crops, the PO line and the schedule
impact ("Feeds schedule activity ACT-1020; 6 days float"). The system drafts it and self-checks it against open Site PRs
(and recent sightings, once the site memory is filled), withdrawing duplicates. A project manager approves it. It is then written once, under an
idempotency key, and verified by reading it back. If the same problem comes back after approval, the Site PR reopens
instead of trusting the old fix.

## How we built it

- **Perception:** a vision model (Groq) reads the fields, and local OCR (RapidOCR + Tesseract) has to confirm the
  characters before a field counts as READ. Anything else is DISPUTED or UNREADABLE. Text that looks like an instruction
  is flagged and treated as data.
- **Records:** Project Alpha, 37 equipment models with POs, approved submittals, the equipment schedule, rooms and deliveries, in SQLite. Every lookup reports how it matched (exact, normalised, approved alias, fuzzy), and fuzzy never decides anything. The schedule also gives each non-GO verdict its impact line.
- **Verdicts:** deterministic rule code. The model only reads fields. Confidence comes from signals (reader agreement,
  match type, completeness, tag quality), never from the model's own number. Below 0.80 it goes to a person.
- **Site PRs:** an append-only SQLite ledger is the source of truth. Allowed state transitions are enforced, and a write
  can't happen without a person's approval.
- **Privacy:** no GPS and no names. Every photo is rebuilt from its pixels, so no EXIF or GPS metadata is kept.
  Captures carry only a device ID and a role. A face check (YuNet, best-effort) runs before any photo is saved or sent
  to the vision model, and a photo with a face is rejected.
- **Surfaces:** a capture page for the phone, a review dashboard for the project manager, a REST API, and an MCP server
  with six tools so Amber can call it. Approving through MCP is off by default; a person approves in the dashboard.

## Results

Tuning set, our pipeline (`docs/EVAL_TUNING.md`): 30 real nameplate photos with human-checked labels. Each is checked
clean and with four planted record problems: wrong room, wrong approved rating, unapproved submittal, and model off the
schedule.

- **0 wrong GOs** in 189 scored verdicts. Every miss was a safe "send to a person".
- GO on clean photos: pre-install 10 of 26, substitution 1 of 26. Most misses come from one reader bug we found and
  filed (#60). Four photos are deliberately blurred or hard to read, and they correctly go to a person.
- Planted wrong ratings caught: 4 of 25. None slipped through as a GO; the rest went to a person.

TODO after #32: the held-out table, ours vs the baseline (#30), copied from `docs/RESULTS.md` unchanged.

We report counts, not rates. On this many photos, "0 wrong GOs" says the true rate is probably low, not that it is zero.

## Challenges

- Real nameplates print ratings in many shapes (two voltage sets for 50 and 60 Hz, delta and wye, decimal commas).
  Most of our misses come from refusing to guess on those, which is the trade we chose.
- Keeping the model out of the decision. It reads, the rules decide, and every GO must cite a source for every check.
- Making write-back safe: idempotency keys, crash recovery, read-back verification and reopen on recurrence.

## Accomplishments we're proud of

- Zero wrong GOs on the tuning set, including against planted problems.
- The loop from photo to verdict to Site PR to approval is clickable in the dashboard. The write and the read-back
  check run in the Site PR service.

## What we learned

TODO (team)

## What's next

- Read the plates that print two rating sets (#61), and fix the cases where both readers agree but the field is still
  disputed (#60). That should raise clean pre-install GO.
- Real room QR scans on site instead of simulated ones.
- Write approved Site PRs through Amber's own API instead of the mock record store.

## Honest limits

- The records are synthetic (Project Alpha), and the room scans in the eval are simulated.
- Labels were read off the photos by a model first, then checked by a person (#67).
- A GO means "this model, in this room, approved", not "this exact serial-numbered unit".
