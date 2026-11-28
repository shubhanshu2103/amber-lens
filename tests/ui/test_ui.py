import json
from pathlib import Path

import pytest

from amber_lens.schemas import (
    BBox,
    Observation,
    PerceptionResult,
    ReadField,
    ReadStatus,
    RecordChange,
    SitePR,
    SitePRStatus,
    SourceRef,
    Verdict,
    VerdictCode,
)
from amber_lens.ui import client as ui_client
from amber_lens.ui.client import HttpClient, LocalClient, make_client
from amber_lens.ui.demo import SCENES, DemoRecords, records_for

PHOTO = "tests/fixtures/perception/synthetic_ticket_dt_88213.png"
CROP = SourceRef(kind="photo_crop", ref_id="obs-1", bbox=BBox(x=10, y=10, w=40, h=12))
LABEL = {"model_number": "EPT0754", "voltage": "208–230/460 V", "hp_or_kw": "75 HP", "amps": ""}


def make_demo(tmp_path: Path) -> LocalClient:
    obs = Observation(observation_id="obs-1", kind="nameplate", device_id="d", role="site engineer",
                      room_tag="ELEC-2.04", photo_path=PHOTO)
    perception = PerceptionResult(observation_id="obs-1", tag_read_ok=True, model_name="m", latency_ms=1, cost_usd=0,
                                  fields=[ReadField(name="model_number", value="EPT0754", status=ReadStatus.READ,
                                                    source=CROP),
                                          ReadField(name="voltage", value=None, status=ReadStatus.DISPUTED)])
    verdict = Verdict(verdict_id="v-1", observation_id="obs-1", check_type="gate", verdict=VerdictCode.SHORT,
                      checks=[], confidence=0.9, needs_human=False, explanation="Delivered 10, outstanding 11.",
                      sources=[CROP])
    card = {"title": "t", "note": "synthetic", "observation": obs.model_dump(mode="json"),
            "perception": perception.model_dump(mode="json"), "verdict": verdict.model_dump(mode="json")}
    (tmp_path / "cards.json").write_text(json.dumps([card]), encoding="utf-8")
    c = LocalClient(tmp_path)
    c.service.draft(SitePR(site_pr_id="sitepr-0001", verdict_id="v-1", finding="Short by 1 on PO line P:1.",
                           changes=[RecordChange(record_kind="claim", record_id="P:1", field="short_qty",
                                                 old_value=None, new_value="1")],
                           evidence=[CROP], confidence=0.9, idempotency_key="sitepr-0001:claim:v1"))
    c.service.submit("sitepr-0001")
    return c


def test_full_flow_approve_write_verify_with_history(tmp_path):
    c = make_demo(tmp_path)
    assert c.cards()[0].verdict.verdict == VerdictCode.SHORT
    c.approve("sitepr-0001", "project manager", "checked the ticket")
    assert c.write("sitepr-0001").status == SitePRStatus.VERIFIED
    assert [e.type for e in c.history("sitepr-0001")] == ["drafted", "submitted", "approved", "written", "verified"]
    assert c.service.store.read("claim", "P:1", "short_qty") == "1"


@pytest.mark.parametrize("role", ["site engineer", "storekeeper"])
def test_only_the_project_manager_can_approve_from_the_ui(tmp_path, role):
    c = make_demo(tmp_path)
    with pytest.raises(Exception, match="not a reviewer role"):
        c.approve("sitepr-0001", role, "")
    assert c.site_prs()[0].status == SitePRStatus.PENDING_REVIEW


def test_reject_keeps_the_note_in_the_history(tmp_path):
    c = make_demo(tmp_path)
    c.reject("sitepr-0001", "project manager", "ticket was re-counted")
    assert c.history("sitepr-0001")[-1].payload["note"] == "ticket was re-counted"


@pytest.mark.parametrize("env,kind", [({}, LocalClient), ({"AMBER_REVIEW_API": "http://api:8000"}, HttpClient)])
def test_one_setting_switches_to_the_api(tmp_path, env, kind):
    assert type(make_client({"AMBER_REVIEW_DEMO": str(tmp_path), **env})) is kind


def test_http_client_uses_the_site_pr_endpoints(tmp_path, monkeypatch):
    c, calls = HttpClient("http://api:8000/", make_demo(tmp_path).demo), []
    pr = c.service.get("sitepr-0001").model_dump(mode="json")

    class Resp:
        def __init__(self, body):
            self.body = body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps(self.body).encode()

    def fake(req, timeout):
        calls.append((req.full_url, req.data and json.loads(req.data)))
        return Resp([pr] if req.full_url.endswith("/site-prs") else {**pr, "status": "approved"})

    monkeypatch.setattr(ui_client.urllib.request, "urlopen", fake)
    assert c.site_prs()[0].site_pr_id == "sitepr-0001"
    assert c.approve("sitepr-0001", "project manager", "ok").status == SitePRStatus.APPROVED
    assert calls[1] == ("http://api:8000/site-prs/sitepr-0001/approve", {"reviewer_role": "project manager", "note": "ok"})


@pytest.mark.parametrize("plant,room,power", [("", "ELEC-2.04", "75 HP"), ("wrong_room", "MECH-1.10", "75 HP"),
                                              ("rating_change", "ELEC-2.04", "1.5 HP")])
def test_demo_records_plant_one_problem_each(plant, room, power):
    scene = SCENES[0].__class__("x.jpg", "pre_install", "ELEC-2.04", plant)
    r = records_for(scene, LABEL, "P-101")
    assert r.schedule[0].room_tag == room and r.submittals[0].ratings["power"] == power
    assert r.schedule_rows("EPT-0754")[0].match_type == "normalised"
    assert DemoRecords().submittal_for_model("EPT0754") is None


def run_app(tmp_path, monkeypatch):
    testing = pytest.importorskip("streamlit.testing.v1")
    monkeypatch.setenv("AMBER_REVIEW_DEMO", str(tmp_path))
    monkeypatch.delenv("AMBER_REVIEW_API", raising=False)
    return testing.AppTest.from_file(str(Path(ui_client.__file__).with_name("app.py")), default_timeout=30).run()


def test_the_app_renders_both_screens(tmp_path, monkeypatch):
    make_demo(tmp_path)
    at = run_app(tmp_path, monkeypatch)
    assert not at.exception
    assert [t.label for t in at.tabs] == ["Verdicts", "Site PR queue"]
    assert any(b.label == "Approve" for b in at.button)


@pytest.mark.parametrize("role,status", [("project manager", SitePRStatus.APPROVED),
                                         ("storekeeper", SitePRStatus.PENDING_REVIEW)])
def test_clicking_approve_in_the_app(tmp_path, monkeypatch, role, status):
    c = make_demo(tmp_path)
    at = run_app(tmp_path, monkeypatch)
    at.selectbox(key="role-sitepr-0001").select(role)
    at.button(key="Approve-sitepr-0001").click().run()
    assert not at.exception
    assert c.service.get("sitepr-0001").status == status
    assert bool(at.error) == (status == SitePRStatus.PENDING_REVIEW)
