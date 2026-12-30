"""Integration tests: parser, matcher, ranking and export working together on the samples."""

import pytest
from conftest import FakeEvaluator

from resume_screener.export import results_csv
from resume_screener.models import ParseStatus, UploadedResume
from resume_screener.ranking import EvaluationError, ServiceUnavailableError


def test_full_run_on_the_samples(make_pipeline, sample_uploads, job_description):
    evaluator = FakeEvaluator()
    outcome = make_pipeline(evaluator).run(sample_uploads, job_description)
    statuses = {item.file_name: item.status for item in outcome.parsing_report}
    assert statuses["scanned_resume.pdf"] is ParseStatus.FAILED
    assert statuses["aarav_mehta_copy.pdf"] is ParseStatus.DUPLICATE
    assert len(outcome.results) == 10
    finals = [result.final_score for result in outcome.results]
    assert finals == sorted(finals, reverse=True)
    assert [result.rank for result in outcome.results] == list(range(1, 11))
    assert outcome.notices == []


def test_no_contact_details_reach_the_evaluator(make_pipeline, sample_uploads, job_description):
    evaluator = FakeEvaluator()
    make_pipeline(evaluator).run(sample_uploads, job_description)
    sent = " ".join(text for _, text in evaluator.calls).lower()
    for secret in ("@example.com", "98765", "linkedin", "mehta", "diya", "qureshi"):
        assert secret not in sent


def test_only_top_n_are_sent_to_the_model(make_pipeline, sample_uploads, job_description):
    evaluator = FakeEvaluator()
    outcome = make_pipeline(evaluator, top_n=5).run(sample_uploads, job_description)
    assert len(evaluator.calls) == 5
    evaluated = {result.candidate_id for result in outcome.results if result.evaluation}
    best = sorted(outcome.results, key=lambda result: -result.semantic_score)[:5]
    assert evaluated == {result.candidate_id for result in best}


def test_service_failure_falls_back_to_semantic_ranking(make_pipeline, sample_uploads, job_description):
    everyone = {f"C{number:03d}": ServiceUnavailableError("down") for number in range(1, 13)}
    evaluator = FakeEvaluator(errors=everyone)
    outcome = make_pipeline(evaluator).run(sample_uploads, job_description)
    assert len(evaluator.calls) == 1
    assert all(result.final_score == result.semantic_score for result in outcome.results)
    assert "10 candidate(s)" in outcome.notices[0]


def test_one_failed_evaluation_does_not_stop_the_rest(make_pipeline, sample_uploads, job_description):
    outcome = make_pipeline(FakeEvaluator(errors={"C001": EvaluationError("bad")})).run(sample_uploads, job_description)
    assert [result.candidate_id for result in outcome.results if result.evaluation is None] == ["C001"]
    assert "1 candidate(s)" in outcome.notices[0]


def test_without_a_groq_key_the_run_still_completes(make_pipeline, sample_uploads, job_description):
    outcome = make_pipeline(None).run(sample_uploads, job_description)
    assert outcome.results
    assert "No Groq API key" in outcome.notices[0]


def test_unreadable_batch_gives_a_report_and_no_ranking(make_pipeline, job_description):
    outcome = make_pipeline(None).run([UploadedResume("a.pdf", b"broken")], job_description)
    assert outcome.results == []
    assert outcome.parsing_report[0].status is ParseStatus.FAILED


def test_sessions_are_separate_and_removed_at_the_end(make_pipeline, store, sample_uploads, job_description):
    pipeline = make_pipeline(None)
    first = pipeline.run(sample_uploads[:1], job_description)
    second = pipeline.run(sample_uploads[2:3], job_description)
    assert first.session.namespace != second.session.namespace
    pipeline.end_session(first.session)
    assert store.query(first.session.namespace, [0.0] * 384, 5) == []
    assert store.query(second.session.namespace, [0.0] * 384, 5) != []


def test_failed_run_leaves_no_vectors_behind(make_pipeline, store, monkeypatch, sample_uploads, job_description):
    monkeypatch.setattr(store, "query", lambda *_: (_ for _ in ()).throw(ConnectionError("offline")))
    with pytest.raises(ConnectionError):
        make_pipeline(None).run(sample_uploads, job_description)
    assert store._namespaces == {}


def test_ai_never_sets_a_recruiter_status(make_pipeline, sample_uploads, job_description):
    outcome = make_pipeline(FakeEvaluator(score=0)).run(sample_uploads, job_description)
    assert {str(result.recruiter_status) for result in outcome.results} == {"Not Reviewed"}
    assert b"Not Reviewed" in results_csv(outcome.results)
