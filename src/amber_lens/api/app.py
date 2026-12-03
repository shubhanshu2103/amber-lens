"""HTTP API for the review UI. A thin layer over SitePRService: no Site PR logic lives here."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from amber_lens.schemas import SitePR, SitePRStatus
from amber_lens.sitepr import SitePRService, TransitionError
from amber_lens.sitepr.service import REVIEWER_ROLES
from amber_lens.ui.router import create_ui_router
from amber_lens.ui.runner import OUT


class Review(BaseModel):
    reviewer_role: str
    note: str = ""


def create_app(service: SitePRService, verdicts_path: Path | None = None) -> FastAPI:
    app = FastAPI(title="Amber Lens review API")

    def _known(site_pr_id: str) -> None:
        if not service.ledger.events(site_pr_id):
            raise HTTPException(status_code=404, detail=f"unknown Site PR {site_pr_id!r}")

    def _reviewer(role: str) -> None:
        if role not in REVIEWER_ROLES:
            raise HTTPException(status_code=403, detail=f"{role!r} is not a reviewer role; only a person may decide")

    @app.get("/site-prs", response_model=list[SitePR])
    def list_site_prs(status: SitePRStatus | None = None):
        return service.list(status)

    @app.get("/site-prs/{site_pr_id}", response_model=SitePR)
    def get_site_pr(site_pr_id: str):
        _known(site_pr_id)
        return service.get(site_pr_id)

    @app.post("/site-prs/{site_pr_id}/approve", response_model=SitePR)
    def approve_site_pr(site_pr_id: str, body: Review):
        _known(site_pr_id)
        _reviewer(body.reviewer_role)
        try:
            return service.approve(site_pr_id, body.reviewer_role, body.note)
        except TransitionError as e:
            raise HTTPException(status_code=409, detail=str(e)) from e

    @app.post("/site-prs/{site_pr_id}/reject", response_model=SitePR)
    def reject_site_pr(site_pr_id: str, body: Review):
        _known(site_pr_id)
        _reviewer(body.reviewer_role)
        try:
            return service.reject(site_pr_id, body.reviewer_role, body.note)
        except TransitionError as e:
            raise HTTPException(status_code=409, detail=str(e)) from e

    @app.post("/site-prs/{site_pr_id}/write", response_model=SitePR)
    def write_site_pr(site_pr_id: str):
        _known(site_pr_id)
        try:
            if service.get(site_pr_id).status != SitePRStatus.WRITTEN:  # written but never verified: only verify
                service.write(site_pr_id)
            pr = service.verify(site_pr_id)
        except TransitionError as e:
            raise HTTPException(status_code=409, detail=str(e)) from e
        if pr.status != SitePRStatus.VERIFIED:  # the read-back did not match, so this is not a success
            raise HTTPException(
                status_code=409, detail=f"{site_pr_id}: the read-back did not match; the Site PR is {pr.status.value}"
            )
        return pr

    app.include_router(create_ui_router(service, verdicts_path or OUT / "verdicts.json"))
    return app
