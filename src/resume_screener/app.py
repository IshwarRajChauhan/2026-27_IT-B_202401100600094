"""Streamlit interface. Start it with `uv run main.py`."""

import logging
import time

import streamlit as st

from resume_screener.auth import LOGIN_ERROR, authenticate
from resume_screener.config import Settings
from resume_screener.export import results_csv, results_frame
from resume_screener.models import RecruiterStatus, ScreeningOutcome, UploadedResume
from resume_screener.parsing.clean import clean_text
from resume_screener.parsing.extract import JD_EXTRACTORS, extract_text
from resume_screener.parsing.service import TooManyFilesError
from resume_screener.pipeline import ScreeningPipeline, build_pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("resume_screener.app")

MIN_JD_WORDS = 50
HELP = """
1. Upload resumes as PDF or DOCX, up to {files} files of {size} MB each.
2. Paste the job description or upload it as a file.
3. Select **Run screening**.
4. Review the ranking, set a status for each candidate and download the CSV.

**Semantic score** shows how close the resume's meaning is to the job description. **LLM score** is the AI
model's rating of the evidence in the resume. **Final score** combines both. Compare scores only within one
screening. Scores can be wrong, so read the resume before you decide.

Emails, phone numbers, links and the name at the top of a resume are hidden from the AI. Files marked
**Parse Failed** need a manual review.
"""


@st.cache_resource(show_spinner="Loading the language model. The first start can take a few minutes.")
def get_pipeline() -> ScreeningPipeline:
    pipeline = build_pipeline(Settings())
    try:
        pipeline.purge_expired_sessions()
    except Exception:
        log.exception("could not purge expired sessions")
    return pipeline


def end_session(*, sign_out: bool = False) -> None:
    """Delete stored vectors and clear results (REQ-6.1)."""
    outcome: ScreeningOutcome | None = st.session_state.pop("outcome", None)
    for name in ("table_key", "table_frame"):
        st.session_state.pop(name, None)
    if outcome:
        try:
            get_pipeline().end_session(outcome.session)
        except Exception:
            log.exception("could not delete a session namespace")
            st.session_state.flash = "The stored vectors could not be deleted now. They will be removed automatically."
    st.session_state.upload_round = st.session_state.get("upload_round", 0) + 1
    if sign_out:
        st.session_state.pop("last_active", None)


def show_login(settings: Settings) -> None:
    st.title("Resume Screening")
    if not settings.login_configured:
        st.error("Login is not set up yet. Add RECRUITER_USERNAME and RECRUITER_PASSWORD_HASH. See the README.")
        return
    with st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", type="primary")
    if submitted:
        expected_hash = settings.recruiter_password_hash.get_secret_value()
        if authenticate(username, password, settings.recruiter_username, expected_hash):
            st.session_state.last_active = time.time()
            st.rerun()
        st.error(LOGIN_ERROR)
    with st.expander("Help"):
        st.write("Log in with the recruiter account your administrator gave you.")


def read_job_description(pasted: str, uploaded) -> str:
    if uploaded is None:
        return pasted.strip()
    return clean_text(extract_text(uploaded.name, uploaded.getvalue(), JD_EXTRACTORS))


def show_inputs(settings: Settings) -> None:
    upload_round = st.session_state.get("upload_round", 0)
    left, right = st.columns(2)
    files = left.file_uploader(
        "Resumes (PDF or DOCX)", type=["pdf", "docx"], accept_multiple_files=True, key=f"resumes-{upload_round}"
    )
    pasted = right.text_area("Job description", height=200, key=f"jd-{upload_round}")
    jd_file = right.file_uploader("Or upload it", type=["pdf", "docx", "txt"], key=f"jd-file-{upload_round}")

    try:
        job_description = read_job_description(pasted, jd_file)
    except Exception:
        log.warning("job description file could not be read")
        st.error("The job description file could not be read. Please paste the text instead.")
        return
    if job_description and len(job_description.split()) < MIN_JD_WORDS:
        st.warning(f"The job description has fewer than {MIN_JD_WORDS} words, so matching may be less accurate.")

    if not st.button("Run screening", type="primary", disabled=not (files and job_description)):
        return
    previous: ScreeningOutcome | None = st.session_state.get("outcome")
    bar = st.progress(0.0, "Starting")
    try:
        pipeline = get_pipeline()
        outcome = pipeline.run(
            [UploadedResume(file.name, file.getvalue()) for file in files],
            job_description,
            lambda d, t: bar.progress(d, t),
        )
    except TooManyFilesError as error:
        bar.empty()
        st.error(str(error))
        return
    except Exception:
        log.exception("screening failed")
        bar.empty()
        st.error("Screening could not be completed. Check the connection and API keys, then try again.")
        return
    bar.empty()
    if previous:  # one job description per session (BR-2)
        try:
            pipeline.end_session(previous.session)
        except Exception:
            log.exception("could not delete the previous session namespace")
    st.session_state.outcome = outcome


def show_parsing_report(outcome: ScreeningOutcome) -> None:
    unread = [resume for resume in outcome.parsing_report if resume.reason]
    title = f"Parsing report: {len(outcome.parsing_report)} files, {len(unread)} need attention"
    with st.expander(title, expanded=bool(unread)):
        st.dataframe(
            [
                {"File": r.file_name, "Status": str(r.status), "Candidate": r.candidate_id, "Note": r.reason}
                for r in outcome.parsing_report
            ],
            hide_index=True,
        )


def show_results(outcome: ScreeningOutcome) -> None:
    for notice in outcome.notices:
        st.warning(notice)
    show_parsing_report(outcome)
    if not outcome.results:
        return

    st.subheader("Ranked shortlist")
    st.caption("These are AI recommendations. The final decision is yours.")
    minimum = st.slider("Minimum final score", 0, 100, 0)
    visible = [result for result in outcome.results if result.final_score >= minimum]
    if visible:
        # The editor drops an edit if its input changes between reruns, so keep one snapshot per view.
        key = f"table-{outcome.session.session_id}-{minimum}"
        if st.session_state.get("table_key") != key:
            st.session_state.table_key = key
            st.session_state.table_frame = results_frame(visible)
        frame = st.session_state.table_frame
        edited = st.data_editor(
            frame,
            hide_index=True,
            column_order=[*frame.columns[:3], "Status", *frame.columns[3:-1]],
            disabled=[column for column in frame.columns if column != "Status"],
            column_config={
                "Status": st.column_config.SelectboxColumn(options=[str(s) for s in RecruiterStatus], required=True),
                "Justification": st.column_config.TextColumn(width="large"),
            },
            key=key,
        )
        for result, status in zip(visible, edited["Status"], strict=True):
            result.recruiter_status = RecruiterStatus(status)
    else:
        st.info("No candidate reaches this score.")

    download, end = st.columns(2)
    download.download_button(
        "Download CSV", results_csv(outcome.results), "screening_results.csv", "text/csv", on_click="ignore"
    )
    end.button("End session", on_click=end_session, help="Deletes the stored vectors and clears the results.")


def main() -> None:
    st.set_page_config(page_title="Resume Screening", layout="wide")
    settings = Settings()

    last_active = st.session_state.get("last_active")
    if last_active and time.time() - last_active > settings.session_timeout_minutes * 60:
        end_session(sign_out=True)
        last_active = None
        st.info("You were logged out after a period of inactivity.")
    if not last_active:
        show_login(settings)
        return
    st.session_state.last_active = time.time()

    header, sign_out = st.columns([6, 1])
    header.title("Resume Screening")
    sign_out.button("Log out", on_click=end_session, kwargs={"sign_out": True})
    if message := st.session_state.pop("flash", None):
        st.warning(message)
    with st.expander("Help"):
        st.markdown(HELP.format(files=settings.max_files, size=settings.max_file_mb))
    if not settings.pinecone_api_key.get_secret_value():
        st.info("No Pinecone key is configured. Vectors are kept in this app's memory instead.")

    show_inputs(settings)
    if outcome := st.session_state.get("outcome"):
        show_results(outcome)


main()
