from io import BytesIO

import pandas as pd
import pytest
from pydantic import ValidationError

from resume_screener.config import Settings
from resume_screener.export import NOT_EVALUATED, results_csv
from resume_screener.models import CandidateResult, LLMEvaluation, RecruiterStatus
from resume_screener.ranking import combine_scores, rank_candidates


def evaluation(**changes):
    values = {
        "candidate_id": "C001",
        "match_score": 90,
        "matched_skills": ["Python", "SQL"],
        "missing_skills": [],
        "justification": "Clear evidence.",
    }
    return LLMEvaluation(**(values | changes))


@pytest.mark.parametrize(
    ("semantic", "llm", "weights", "expected"),
    [(50, 100, (0.4, 0.6), 80.0), (50, 100, (2, 2), 75.0), (50, None, (0.4, 0.6), 50.0), (50, 0, (0.4, 0.6), 20.0)],
)
def test_combine_scores(semantic, llm, weights, expected):
    assert combine_scores(semantic, llm, *weights) == expected


def test_rank_order_and_tie_break():
    results = [
        CandidateResult("C1", "a", 40, 60),
        CandidateResult("C2", "b", 50, 60),
        CandidateResult("C3", "c", 10, 90),
    ]
    assert [(r.rank, r.candidate_id) for r in rank_candidates(results)] == [(1, "C3"), (2, "C2"), (3, "C1")]


@pytest.mark.parametrize("changes", [{"match_score": 101}, {"match_score": -1}, {"justification": "word " * 81}])
def test_evaluation_limits(changes):
    with pytest.raises(ValidationError):
        evaluation(**changes)


def test_csv_has_every_required_column_and_blocks_formulas():
    results = [
        CandidateResult("C001", "=cmd.pdf", 70, 82, evaluation(), 1, RecruiterStatus.SHORTLISTED),
        CandidateResult("C002", "b.pdf", 30, 30, None, 2),
    ]
    frame = pd.read_csv(BytesIO(results_csv(results)))
    assert list(frame.columns) == [
        "Rank", "Candidate", "File", "Final score", "Semantic score", "LLM score",
        "Matched skills", "Missing skills", "Justification", "Status",
    ]  # fmt: skip
    assert frame.loc[0, "File"] == "'=cmd.pdf"
    assert frame.loc[0, "Matched skills"] == "Python, SQL"
    assert frame.loc[0, "Status"] == "Shortlisted"
    assert frame.loc[1, "Justification"] == NOT_EVALUATED
    assert pd.isna(frame.loc[1, "LLM score"])


@pytest.mark.parametrize(
    "changes",
    [
        {"top_n": 4},
        {"top_n": 26},
        {"groq_temperature": 0.5},
        {"semantic_weight": 0, "llm_weight": 0},
        {"chunk_words": 30},
    ],
)
def test_settings_reject_values_outside_the_srs(changes):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **changes)


def test_settings_read_a_password_hash_from_env_file(tmp_path, monkeypatch):
    monkeypatch.delenv("RECRUITER_PASSWORD_HASH", raising=False)
    env = tmp_path / ".env"
    env.write_text("RECRUITER_USERNAME=hr\nRECRUITER_PASSWORD_HASH='$argon2id$v=19$m=8,t=1,p=1$abc$def'\nGROQ_MODEL=\n")
    settings = Settings(_env_file=env)
    assert settings.login_configured
    assert settings.recruiter_password_hash.get_secret_value() == "$argon2id$v=19$m=8,t=1,p=1$abc$def"
    assert settings.groq_model == "openai/gpt-oss-20b"
