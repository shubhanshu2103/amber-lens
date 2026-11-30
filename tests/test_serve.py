from amber_lens.ui.serve import build_app


def test_the_dashboard_starts_before_the_runner_has_ever_run(tmp_path):
    out = tmp_path / "review"  # does not exist yet, as on a fresh clone or a first `docker compose up`
    app = build_app(out)
    assert out.is_dir() and (out / "ledger.db").is_file()
    assert any(getattr(r, "path", "") == "/site-prs" for r in app.routes)
