import asyncio
import json

import pytest

pytest.importorskip("mcp")

from fakes import crate_label, gate_records, good_records, perception, ticket

from amber_lens.mcp_server import server
from amber_lens.perception.reader import PerceptionError
from amber_lens.sitepr import Ledger, MockRecordStore, SitePRService


class Both:
    """The one object a Context holds as `records`: schedule/PO/submittal lookups plus the gate lookups."""

    def __init__(self, a, b):
        self.a, self.b = a, b

    def __getattr__(self, name):
        return getattr(self.a if hasattr(self.a, name) else self.b, name)


@pytest.fixture
def ctx(tmp_path):
    svc = SitePRService(Ledger(tmp_path / "l.db"), MockRecordStore(tmp_path / "r.db"))
    return server.Context(Both(gate_records(), good_records()), svc)  # gate fake answers po_line first


def call(ctx, tool, **args):
    mcp = server.build_server(ctx)
    out = asyncio.run(mcp.call_tool(tool, args))
    if hasattr(out, "content"):  # mcp 2.x returns a CallToolResult
        blocks = out.content
    else:  # mcp 1.x returns the blocks, or (blocks, structured)
        blocks = out[0] if isinstance(out, tuple) else out
    return json.loads(blocks[0].text)


def reader(monkeypatch, result):
    def fake(obs, **_):
        if isinstance(result, Exception):
            raise result
        return result.model_copy(update={"observation_id": obs.observation_id})

    monkeypatch.setattr(server, "read_observation", fake)


def test_check_item_returns_a_go_with_sources_and_confidence(ctx, monkeypatch):
    reader(monkeypatch, perception())
    out = call(ctx, "check_item", photo_path="p.jpg", room_tag="RM-201")
    assert out["verdict"]["verdict"] == "GO" and out["sources"] and out["confidence"] > 0.8


def test_a_reader_failure_comes_back_as_data_not_an_exception(ctx, monkeypatch):
    reader(monkeypatch, PerceptionError("no photo"))
    out = call(ctx, "check_item", photo_path="p.jpg")
    assert out == {"error": "no photo", "sources": [], "confidence": 0.0}


def test_short_delivery_drafts_one_site_pr_and_a_rescan_adds_no_second(ctx, monkeypatch):
    reader(monkeypatch, ticket(lines=(("ACME-50HP", "10", "1"),)))
    first = call(ctx, "check_delivery", ticket_photo_path="t.jpg", po_number="PO-7")
    assert first["results"][0]["verdict"]["verdict"] == "SHORT" and first["results"][0]["site_pr"]
    call(ctx, "check_delivery", ticket_photo_path="t.jpg", po_number="PO-7")
    assert len(ctx.service.list()) == 1


def test_a_ticket_for_another_po_goes_to_a_person_and_drafts_nothing(ctx, monkeypatch):
    reader(monkeypatch, ticket(lines=(("ACME-50HP", "10", "1"),)))
    out = call(ctx, "check_delivery", ticket_photo_path="t.jpg", po_number="PO-99")
    assert "warning" in out and out["results"][0]["verdict"]["needs_human"]
    assert "po_number_mismatch" in out["results"][0]["verdict"]["flags"] and ctx.service.list() == []


def test_a_crate_label_with_no_po_match_is_not_guessed(ctx, monkeypatch):
    reader(monkeypatch, crate_label(po="PO-7", line="9"))
    out = call(ctx, "check_delivery", ticket_photo_path="c.jpg", po_number="PO-7")
    assert out["results"][0]["verdict"]["verdict"] == "CANT_MATCH"


def test_approving_through_the_tool_is_off_unless_switched_on(ctx, monkeypatch):
    reader(monkeypatch, ticket(lines=(("ACME-50HP", "10", "1"),)))
    pr = call(ctx, "check_delivery", ticket_photo_path="t.jpg", po_number="PO-7")["results"][0]["site_pr"]
    pid = pr["site_pr_id"]
    ctx.service.submit(pid)
    monkeypatch.delenv("AMBER_MCP_ALLOW_APPROVE", raising=False)
    out = call(ctx, "approve_site_pr", site_pr_id=pid, reviewer_role="project manager", decision="approve")
    assert "error" in out and ctx.service.get(pid).status.value == "pending_review"
    monkeypatch.setenv("AMBER_MCP_ALLOW_APPROVE", "1")
    ok = call(ctx, "approve_site_pr", site_pr_id=pid, reviewer_role="project manager", decision="approve")
    assert ok["site_pr"]["status"] == "approved"


def test_list_rejects_an_unknown_status_and_filters_a_known_one(ctx):
    assert "error" in call(ctx, "list_site_prs", status="submitted")
    assert call(ctx, "list_site_prs", status="pending_review")["site_prs"] == []


def test_get_evidence_for_a_seen_verdict_and_an_unknown_id(ctx, monkeypatch):
    reader(monkeypatch, perception())
    vid = call(ctx, "check_item", photo_path="p.jpg", room_tag="RM-201")["verdict"]["verdict_id"]
    ev = call(ctx, "get_evidence", id=vid)
    assert ev["kind"] == "verdict" and ev["fields_read"] and ev["checks"]
    assert "error" in call(ctx, "get_evidence", id="nope")
