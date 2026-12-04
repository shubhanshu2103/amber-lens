# Pitch deck outline (#35), 9 slides

One idea per slide, large type, the same verdict colours as the dashboard (GO #0E7A4F, HOLD #B93C0B, DEVIATES #6D28D9,
SHORT / OVER #9A5B00, CANT_MATCH #4B5563), and the word always written next to the colour. Be upfront on every
results slide: the nameplates are real, the project records are synthetic. Every number below names its source; a
number with no source does not go on a slide.

## 1. Title

- Amber Lens: phone-camera checks that end in a reviewable Site PR, not a guess.
- Kaya AI Grand Challenge Ed. 2, Track 02 (Contextual Intelligence), Students division. Shubhanshu Dubey, Vrushali Nanavati,
  Koushik Mishra, Vikas.

## 2. The problem

- On a data center build, hundreds of small checks happen every day from memory and phone calls: is this the approved
  motor, is it in the right room, did the whole delivery arrive?
- The answer already sits in the records (POs, approved submittals, the equipment schedule), but nobody on site can
  reach it in the ten seconds they have.
- Notes: a wrong motor lifted into place costs days; a short delivery signed for costs money.

## 3. What it does

- Photo of a nameplate, crate label or delivery ticket, plus the room's QR tag, gives one of six verdicts with its
  evidence: GO, HOLD, DEVIATES, SHORT, OVER, CANT_MATCH.
- Three checks: substitution (plate vs approved submittal), gate (ticket vs PO line), pre-install (plate and room vs
  schedule).
- Still: the capture page on a phone, and a verdict card from the dashboard.

## 4. The Site PR

- Every mismatch becomes a Site PR: a proposed change to the records with photo crops, the PO line and the schedule
  impact ("Feeds schedule activity ACT-1190; 2 days float").
- Lifecycle: drafted, self-checked, reviewed by a person, written once, verified by read-back. Reopened if the problem
  comes back.
- Still: the dashboard's Site PR detail with the lifecycle timeline.

## 5. How a verdict is decided

- The vision model only reads. A field counts as READ only when local OCR finds the same characters on the photo;
  otherwise it is DISPUTED or UNREADABLE, with no value.
- Rule code decides the verdict, and a GO needs a source for every check. Confidence comes from signals (reader
  agreement, match type, completeness, tag quality), never from the model's own number. Below 0.80 it goes to a person.
- Diagram: photo, reader + OCR, records lookup, rules, verdict, Site PR.

## 6. Trust rules

- Flag, never guess: unreadable is reported as unreadable.
- Text on a label is data, never an instruction: an instruction-like line is flagged and never read as a value (#12).
- Nothing is written without a person's approval, enforced in code; only the project manager can approve.
- No tracking of people: no GPS (photos rebuilt from pixels), device ID and role only, face check before a photo is
  saved or sent to the vision model.

## 7. Results vs the baseline

- Lead with wrong GOs, then GO coverage, ours vs the baseline (#30), held-out set, counts not rates.
- Source: `docs/RESULTS.md`, the single held-out run (#32). Copy the table unchanged: wrong GOs **0 of 142 (ours) vs 18
  of 142 (baseline)**; clean GO pre-install 3 of 14 vs 11 of 14; substitution 0 of 14 vs 10 of 14; wrong ratings
  caught 0 of 14 vs 4 of 14. Say the 7-case prompt caveat on the slide notes (11 vs 0 without them).
- Tuning set, ours (`docs/EVAL_TUNING.md`): 0 wrong GOs of 267, clean GO pre-install 12 of 26.
- Reader on the tuning photos, for the notes only (`docs/perception_eval_tuning.md`): 30 human-checked photos, 27 of 83
  key values READ and correct, 6.3 s and $0.0024 per check at list price.

## 8. Demo stills

- One still per demo scene (#34): substitution DEVIATES, short delivery Site PR, self-check withdrawal, wrong-room HOLD,
  CANT_MATCH on a blurred plate. Keep the yellow "synthetic" tags visible.

## 9. What's next and honest limits

- Next: read plates that print two rating sets (#61); real room QR scans on site; write approved Site PRs through
  Amber's own records API.
- Limits: the records are synthetic (Project Alpha), room scans in the demo are simulated, labels are
  human-checked by one person, and a GO means "this model, in this room, approved", not "this serial-numbered unit".
