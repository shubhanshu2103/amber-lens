"""Review UI: verdict cards and the Site PR queue. Run: streamlit run src/amber_lens/ui/app.py

Built for a projector and the demo video: large type, one colour per verdict everywhere, the evidence crop next to
every field, and the reason behind the confidence on the card.
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st
from PIL import Image

from amber_lens.schemas import ReadStatus, SitePR, SitePRStatus
from amber_lens.sitepr import TransitionError
from amber_lens.ui.client import Card, make_client

ROOT = Path(__file__).resolve().parents[3]
REVIEWER_ROLES = ["project manager", "site engineer", "storekeeper", "quality inspector"]
COLOURS = {"GO": "#1b7f3b", "HOLD": "#b3261e", "DEVIATES": "#b3261e", "SHORT": "#b45309", "OVER": "#b45309",
           "CANT_MATCH": "#475569"}
STATUS_COLOURS = {"pending_review": "#b45309", "approved": "#1d4ed8", "written": "#1d4ed8", "verified": "#1b7f3b",
                  "rejected": "#475569", "withdrawn": "#475569", "reopened": "#b45309", "draft": "#475569"}
CSS = """<style>
html, body, [class*="css"] {font-size: 20px;}
.badge {display:inline-block; padding:.2em .7em; border-radius:.4em; color:#fff; font-weight:700; font-size:1.3em;}
.small {font-size:.9em; color:#64748b;}
</style>"""


def badge(text: str, colour: str) -> str:
    return f'<span class="badge" style="background:{colour}">{text}</span>'


@st.cache_data
def crop(photo_path: str, x: int, y: int, w: int, h: int) -> Image.Image:
    img = Image.open(ROOT / photo_path)
    pad = max(6, h // 2)
    return img.crop((max(0, x - pad), max(0, y - pad), min(img.width, x + w + pad), min(img.height, y + h + pad)))


def confidence_reason(card: Card) -> str:
    v = card.verdict
    why = list(v.flags)
    if v.needs_human:
        why.append("a person reviews this verdict")
    return f"Confidence {v.confidence:.0%}" + (f" · {', '.join(why)}" if why else "")


def show_fields(card: Card) -> None:
    for f in card.perception.fields:
        left, right = st.columns([2, 3])
        if f.status == ReadStatus.READ and f.source and f.source.bbox:
            b = f.source.bbox
            left.image(crop(card.observation.photo_path, b.x, b.y, b.w, b.h), use_container_width=True)
            right.markdown(f"**{f.name}**  \n{f.value}")
        else:
            note = "flagged as an instruction, quoted only" if f.injection_flag else f.reason or "not confirmed on the photo"
            left.markdown('<span class="small">no crop</span>', unsafe_allow_html=True)
            right.markdown(f"**{f.name}**  \n{f.status.value.upper()}: {note}")


def show_checks(card: Card) -> None:
    for c in card.verdict.checks:
        mark = {True: "✅", False: "❌", None: "❔"}[c.passed]
        detail = " · ".join(p for p in (f"expected {c.expected}" if c.expected else "",
                                        f"found {c.found}" if c.found else "", c.match_type) if p)
        refs = ", ".join(f"{s.kind} {s.ref_id}" for s in c.sources if s.kind != "photo_crop")
        st.markdown(f"{mark} **{c.name}** · {detail}" + (f"  \n<span class='small'>{refs}</span>" if refs else ""),
                    unsafe_allow_html=True)


def verdict_card(card: Card) -> None:
    v = card.verdict
    with st.container(border=True):
        st.markdown(f"### {card.title}  {badge(v.verdict.value, COLOURS[v.verdict.value])}", unsafe_allow_html=True)
        st.markdown(f"**{v.explanation}**  \nNext: {v.next_action or 'none'}  \n{confidence_reason(card)}")
        photo, fields, checks = st.columns([2, 3, 3])
        photo.image(str(ROOT / card.observation.photo_path), use_container_width=True)
        photo.markdown(f"<span class='small'>{v.check_type.replace('_', '-')} check · room "
                       f"{card.observation.room_tag or 'none'} · {card.note}</span>", unsafe_allow_html=True)
        with fields:
            show_fields(card)
        with checks:
            show_checks(card)


def review_actions(client, pr: SitePR) -> None:
    key = pr.site_pr_id
    if pr.status == SitePRStatus.PENDING_REVIEW:
        role = st.selectbox("Your role", REVIEWER_ROLES, key=f"role-{key}")
        note = st.text_input("Note", key=f"note-{key}")
        ok, no = st.columns(2)
        for col, label, act in ((ok, "Approve", client.approve), (no, "Reject", client.reject)):
            if col.button(label, key=f"{label}-{key}", use_container_width=True):
                try:
                    act(key, role, note)
                except (TransitionError, OSError) as e:  # shown to the reviewer, e.g. a role that may not approve
                    st.error(str(e))
                else:
                    st.rerun()
    elif pr.status == SitePRStatus.APPROVED and st.button("Write to the record", key=f"write-{key}"):
        client.write(key)
        st.rerun()


def site_pr_card(client, pr: SitePR) -> None:
    with st.container(border=True):
        st.markdown(f"### {pr.site_pr_id}  {badge(pr.status.value.replace('_', ' '), STATUS_COLOURS[pr.status.value])}",
                    unsafe_allow_html=True)
        st.markdown(f"**{pr.finding}**  \nConfidence {pr.confidence:.0%} · key `{pr.idempotency_key}`")
        for c in pr.changes:
            st.markdown(f"Change: {c.record_kind} `{c.record_id}` · {c.field}: {c.old_value or '—'} → **{c.new_value}**")
        if pr.self_check_note:
            st.markdown(f"Self-check: {pr.self_check_note}")
        review_actions(client, pr)
        with st.expander("History from the ledger"):
            for e in client.history(pr.site_pr_id):
                note = e.payload.get("note") or e.payload.get("reason") or ""
                st.markdown(f"`{e.at:%Y-%m-%d %H:%M:%S}` **{e.type}** by {e.actor}" + (f" · {note}" if note else ""))


def main() -> None:
    st.set_page_config(page_title="Amber Lens review", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    st.title("Amber Lens: review")
    client = make_client()
    cards_tab, queue_tab = st.tabs(["Verdicts", "Site PR queue"])
    with cards_tab:
        for card in client.cards():
            verdict_card(card)
    with queue_tab:
        prs = client.site_prs()
        st.caption(f"{sum(p.status == SitePRStatus.PENDING_REVIEW for p in prs)} waiting for review")
        for pr in prs:
            site_pr_card(client, pr)


main()
