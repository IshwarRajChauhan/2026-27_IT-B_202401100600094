"""Integration tests of the Streamlit screens."""

from pathlib import Path

import pytest
import streamlit as st
from argon2 import PasswordHasher
from conftest import FakeEvaluator
from streamlit.testing.v1 import AppTest

from resume_screener import pipeline as pipeline_module
from resume_screener.auth import LOGIN_ERROR

APP = str(Path(pipeline_module.__file__).with_name("app.py"))
SAMPLES = Path(__file__).parents[2] / "samples"


@pytest.fixture
def app(monkeypatch, tmp_path, make_pipeline):
    monkeypatch.chdir(tmp_path)  # so a developer's own .env is not read
    monkeypatch.setenv("RECRUITER_USERNAME", "recruiter")
    monkeypatch.setenv("RECRUITER_PASSWORD_HASH", PasswordHasher(time_cost=1, memory_cost=8, parallelism=1).hash("Secret#123"))
    monkeypatch.setattr(pipeline_module, "build_pipeline", lambda _settings: make_pipeline(FakeEvaluator()))
    st.cache_resource.clear()
    return AppTest.from_file(APP, default_timeout=30)


def log_in(app, password="Secret#123"):
    app.run()
    app.text_input[0].input("recruiter")
    app.text_input[1].input(password)
    return app.button[0].click().run()


def button(app, label):
    return next(item for item in app.button if item.label == label)


def screen_samples(app, job_description, names=("aarav_mehta.pdf", "nikhil_verma.docx", "scanned_resume.pdf")):
    log_in(app)
    app.file_uploader[0].set_value(
        [(name, (SAMPLES / name).read_bytes(), "application/octet-stream") for name in names]
    )
    app.text_area[0].input(job_description)
    app.run()
    return button(app, "Run screening").click().run()


def test_wrong_password_shows_a_generic_message(app):
    log_in(app, "wrong")
    assert app.error[0].value == LOGIN_ERROR
    assert not app.file_uploader


def test_login_is_blocked_until_configured(app, monkeypatch):
    monkeypatch.setenv("RECRUITER_PASSWORD_HASH", "")
    app.run()
    assert "not set up" in app.error[0].value
    assert not app.text_input


def test_run_is_disabled_without_input(app):
    log_in(app)
    assert button(app, "Run screening").disabled


def test_short_job_description_warns(app):
    log_in(app)
    app.text_area[0].input("Python developer").run()
    assert "fewer than 50 words" in app.warning[0].value


def test_screening_shows_ranking_and_report(app, job_description):
    screen_samples(app, job_description)
    assert not app.exception
    outcome = app.session_state["outcome"]
    assert [result.file_name for result in outcome.results] == ["aarav_mehta.pdf", "nikhil_verma.docx"]
    assert "3 files, 1 need attention" in app.expander[1].label


def test_end_session_clears_results(app, job_description):
    screen_samples(app, job_description)
    button(app, "End session").click().run()
    assert "outcome" not in app.session_state


def test_inactive_user_is_logged_out(app):
    log_in(app)
    app.session_state["last_active"] -= 31 * 60
    app.run()
    assert "inactivity" in app.info[0].value
    assert app.text_input[0].label == "Username"
