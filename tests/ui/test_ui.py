import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from amber_lens.schemas import (
    BBox,
    Observation,
    PerceptionResult,
    RecordChange,
    SitePR,
    SourceRef,
    Verdict,
    VerdictCode,
)
from amber_lens.sitepr import Ledger, MockRecordStore, SitePRService
from amber_lens.ui import router as ui_router
from amber_lens.ui.serve import build_app

PHOTO = "data/photos/tuning/mdi-ept0754_01.jpg.jpg"
CROP = SourceRef(kind="photo_crop", ref_id="obs-1", bbox=BBox(x=10, y=10, w=40, h=12))


def bundle(oid: str, photo_path: str, verdict_id: str) -> dict:
    obs = Observation(observation_id=oid, kind="delivery_ticket", device_id="d", role="storekeeper", photo_path=photo_path)
    perception = PerceptionResult(observation_id=oid, fields=[], tag_read_ok=False, model_name="m", latency_ms=1,
                                  cost_usd=0)
    verdict = Verdict(verdict_id=verdict_id, observation_id=oid, check_type="gate", verdict=VerdictCode.OVER, checks=[],
                      confidence=1.0, needs_human=False, explanation="Delivered 2, outstanding 1.", sources=[CROP])
    return {"observation": obs.model_dump(mode="json"), "perception": perception.model_dump(mode="json"),
            "verdict": verdict.model_dump(mode="json"), "planted": "synthetic: planted delivery ticket"}


def seed(out: Path, bundles: list[dict]) -> SitePRService:
    out.mkdir(parents=True, exist_ok=True)
    (out / "verdicts.json").write_text(json.dumps(bundles), encoding="utf-8")
    service = SitePRService(Ledger(out / "ledger.db"), MockRecordStore(out / "store.db"))
    for pid in ("sitepr-0001", "sitepr-0002"):
        service.draft(SitePR(site_pr_id=pid, verdict_id="v-1", finding="Over by 1 on PO line PO-ALPHA-1001:4.",
                             changes=[RecordChange(record_kind="claim", record_id="PO-ALPHA-1001:4", field="over_qty",
                                                   old_value=None, new_value="1")],
                             evidence=[CROP], confidence=1.0, idempotency_key=f"{pid}:claim:v1"))
        service.submit(pid)
    return service


@pytest.fixture
def client(tmp_path):
    seed(tmp_path, [bundle("obs-1", PHOTO, "v-1"),
                    bundle("obs-heldout", "data/photos/heldout/any.jpg", "v-2"),
                    bundle("obs-outside", "../outside.jpg", "v-3")])
    return TestClient(build_app(tmp_path))


def test_the_page_and_its_files_are_served(client):
    page = client.get("/ui")
    assert page.status_code == 200 and "Waiting for your decision" in page.text
    assert client.get("/ui/static/app.js").headers["content-type"].startswith("text/javascript")
    assert client.get("/ui/static/router.py").status_code == 404


def test_the_data_endpoints_return_what_the_page_renders(client):
    prs = client.get("/site-prs").json()
    assert [p["status"] for p in prs] == ["pending_review", "pending_review"]
    [first, *_] = client.get("/ui/data/verdicts").json()
    assert first["verdict"]["verdict_id"] == prs[0]["verdict_id"] and first["planted"].startswith("synthetic")
    assert [e["type"] for e in client.get("/ui/data/site-prs/sitepr-0001/events").json()] == ["drafted", "submitted"]


@pytest.mark.parametrize("action,status", [("approve", "approved"), ("reject", "rejected")])
def test_decisions_go_through_the_review_api(client, action, status):
    r = client.post(f"/site-prs/sitepr-0001/{action}", json={"reviewer_role": "project manager", "note": "checked"})
    assert r.status_code == 200 and r.json()["status"] == status
    assert client.get("/ui/data/site-prs/sitepr-0001/events").json()[-1]["payload"]["note"] == "checked"


def test_only_the_project_manager_can_approve(client):
    r = client.post("/site-prs/sitepr-0001/approve", json={"reviewer_role": "storekeeper"})
    assert r.status_code == 403 and client.get("/site-prs/sitepr-0001").json()["status"] == "pending_review"


def test_a_saved_tuning_photo_is_served_by_observation_id(client):
    r = client.get("/ui/data/photos/obs-1")
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"


@pytest.mark.parametrize("oid,code", [("obs-heldout", 403), ("obs-outside", 403), ("..%2F..%2Fpyproject.toml", 404),
                                      ("unknown", 404)])
def test_photos_outside_tuning_and_captures_are_refused(client, oid, code):
    assert client.get(f"/ui/data/photos/{oid}").status_code == code


def test_the_ui_routes_are_read_only(tmp_path):
    routes = ui_router.create_ui_router(seed(tmp_path, []), tmp_path / "verdicts.json").routes
    assert routes and all(r.methods == {"GET"} for r in routes)


def test_empty_state(tmp_path):
    c = TestClient(build_app(tmp_path))
    assert c.get("/site-prs").json() == [] and c.get("/ui/data/verdicts").json() == []
    assert "Nothing is waiting for you." in (Path(ui_router.__file__).parent / "static" / "app.js").read_text("utf-8")


def test_all_ledger_events_in_order(client):
    types = [(e["site_pr_id"], e["type"]) for e in client.get("/ui/data/events").json()]
    assert types == [("sitepr-0001", "drafted"), ("sitepr-0001", "submitted"),
                     ("sitepr-0002", "drafted"), ("sitepr-0002", "submitted")]


@pytest.mark.parametrize("table", ["rooms", "schedule", "po_lines", "deliveries"])
def test_project_alpha_tables_are_served_as_rows(client, table):
    rows = client.get(f"/ui/data/records/{table}").json()
    assert rows and all(isinstance(r, dict) for r in rows)


@pytest.mark.parametrize("table", ["submittals", "..%2Flabels", "ledger"])
def test_other_tables_are_not_served(client, table):
    assert client.get(f"/ui/data/records/{table}").status_code == 404


@pytest.mark.parametrize("model,voltage", [("EPT0754", "575 V"), ("M3538", "230/460 V")])
def test_only_the_planted_model_gets_a_changed_rating(model, voltage):
    from amber_lens.records.store import RecordStore
    from amber_lens.ui.runner import DATA, PlantedRatings

    planted = PlantedRatings(RecordStore.from_csv_dir(DATA / "records"))
    assert planted.submittal_for_model(model).item.ratings["voltage"] == voltage
    assert planted.po_line("PO-ALPHA-1001", 1) is not None  # every other lookup is the real store


# #55: the API-mode gaps of the Streamlit UI, checked on the dashboard that replaced it


def test_the_dashboard_starts_on_a_folder_that_does_not_exist_yet(tmp_path):
    c = TestClient(build_app(tmp_path / "never" / "created"))
    assert c.get("/ui").status_code == 200 and c.get("/site-prs").json() == []
    assert c.get("/ui/data/verdicts").json() == [] and c.get("/ui/data/events").json() == []


def test_a_refusal_reaches_the_page_with_its_reason(client):
    r = client.post("/site-prs/sitepr-0001/approve", json={"reviewer_role": "storekeeper"})
    assert r.status_code == 403 and "reviewer role" in r.json()["detail"]
    api_js = (Path(ui_router.__file__).parent / "static" / "api.js").read_text("utf-8")
    assert "data.detail" in api_js  # the page shows the API's reason, not just the status


def test_approve_and_write_uses_the_api_write_endpoint_and_ends_verified(client):
    api_js = (Path(ui_router.__file__).parent / "static" / "api.js").read_text("utf-8")
    assert "write: (id) => `/site-prs/${id}/write`" in api_js
    # what "Approve and write" does: approve as the project manager, then the write URL above
    assert client.post("/site-prs/sitepr-0001/approve", json={"reviewer_role": "project manager"}).status_code == 200
    r = client.post("/site-prs/sitepr-0001/write", json={})
    assert r.status_code == 200 and r.json()["status"] == "verified"
    types = [e["type"] for e in client.get("/ui/data/site-prs/sitepr-0001/events").json()]
    assert types[-3:] == ["approved", "written", "verified"]


def test_history_comes_from_the_ledger_the_api_writes(client):
    client.post("/site-prs/sitepr-0002/reject", json={"reviewer_role": "project manager", "note": "recounted"})
    [*_, last] = client.get("/ui/data/site-prs/sitepr-0002/events").json()
    assert (last["type"], last["actor"], last["payload"]["note"]) == ("rejected", "project manager", "recounted")
