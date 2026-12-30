"""Shared fixtures. Tests never call Pinecone or Groq and never download a model."""

from pathlib import Path

import numpy as np
import pytest
from sklearn.feature_extraction.text import HashingVectorizer

from resume_screener.config import Settings
from resume_screener.matching import InMemoryVectorStore
from resume_screener.models import LLMEvaluation, UploadedResume
from resume_screener.pipeline import ScreeningPipeline

SAMPLES = Path(__file__).parent.parent / "samples"


class WordHashEmbedder:
    """Counts shared words. It stands in for the real model, which also understands meaning."""

    def __init__(self):
        self._vectorizer = HashingVectorizer(n_features=384, norm="l2", alternate_sign=False, stop_words="english")

    def embed(self, texts):
        return self._vectorizer.transform(texts).toarray().astype(np.float32)


class FakeEvaluator:
    """Returns a fixed score, or raises the error given for a candidate."""

    def __init__(self, score=80, errors=None):
        self.score = score
        self.errors = errors or {}
        self.calls = []

    def evaluate(self, candidate_id, masked_resume, job_description):
        self.calls.append((candidate_id, masked_resume))
        if candidate_id in self.errors:
            raise self.errors[candidate_id]
        return LLMEvaluation(
            candidate_id=candidate_id,
            match_score=self.score,
            matched_skills=["Python"],
            missing_skills=["Redis"],
            justification="Shows Python work.",
        )


@pytest.fixture
def settings():
    return Settings(_env_file=None, pinecone_api_key="", groq_api_key="")


@pytest.fixture
def embedder():
    return WordHashEmbedder()


@pytest.fixture
def store():
    return InMemoryVectorStore()


@pytest.fixture
def make_pipeline(settings, embedder, store):
    def make(evaluator=None, **changes):
        return ScreeningPipeline(settings.model_copy(update=changes), embedder, store, evaluator)

    return make


@pytest.fixture(scope="session")
def job_description():
    return (SAMPLES / "job_description.txt").read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def sample_uploads():
    files = sorted(path for path in SAMPLES.iterdir() if path.suffix in {".pdf", ".docx"})
    return [UploadedResume(path.name, path.read_bytes()) for path in files]
