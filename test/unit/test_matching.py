from datetime import date

import numpy as np
import pytest

from resume_screener.matching import InMemoryVectorStore, SemanticMatcher
from resume_screener.matching.store import ChunkVector
from resume_screener.models import ParsedResume, ParseStatus


class LookupEmbedder:
    """Gives each text a vector chosen by the test."""

    def __init__(self, vectors):
        self.vectors = vectors

    def embed(self, texts):
        return np.array([self.vectors[text] for text in texts], dtype=float)


def resume(candidate_id, text):
    return ParsedResume(f"{candidate_id}.pdf", ParseStatus.PARSED, candidate_id, text)


def test_chunks_follow_the_configured_size_and_overlap(embedder, store):
    words = [f"w{number}" for number in range(400)]
    chunks = [chunk.split() for chunk in SemanticMatcher(embedder, store).split(" ".join(words))]
    assert all(len(chunk) <= 150 for chunk in chunks)
    assert chunks[0][-30:] == chunks[1][:30]
    assert {word for chunk in chunks for word in chunk} == set(words)


def test_score_is_mean_of_best_chunks(store):
    matcher = SemanticMatcher(LookupEmbedder({"jd": [1, 0]}), store, best_chunks=2)
    store.add("ns", [ChunkVector("A", i, [value, 0]) for i, value in enumerate([0.9, 0.7, 0.1])])
    store.add("ns", [ChunkVector("B", 0, [-0.5, 0])])
    assert matcher.score("ns", "jd", 4) == {"A": 80.0, "B": 0.0}


def test_long_job_description_segments_are_averaged(store):
    embedder = LookupEmbedder({"one two": [1, 0], "three four": [0, 1]})
    matcher = SemanticMatcher(embedder, store, chunk_words=2, overlap_words=0)
    store.add("ns", [ChunkVector("A", 0, [1.0, 0.0])])
    assert matcher.score("ns", "one two\n\nthree four", 1) == {"A": 50.0}


def test_index_counts_chunks_and_accepts_an_empty_batch(embedder, store):
    matcher = SemanticMatcher(embedder, store)
    assert matcher.index("ns", []) == 0
    assert matcher.index("ns", [resume("A", "python api"), resume("B", "sql")]) == 2


def test_namespaces_are_isolated_and_deletable():
    store = InMemoryVectorStore()
    store.add("one", [ChunkVector("A", 0, [1.0])])
    store.add("two", [ChunkVector("B", 0, [1.0])])
    assert [match.candidate_id for match in store.query("one", [1.0], 5)] == ["A"]
    store.delete("one")
    assert store.query("one", [1.0], 5) == []
    assert len(store.query("two", [1.0], 5)) == 1


@pytest.mark.parametrize(("today", "removed"), [(date(2026, 12, 7), 0), (date(2026, 12, 8), 1)])
def test_abandoned_sessions_are_purged_after_seven_days(today, removed):
    store = InMemoryVectorStore()
    store.add("session-20261201-abc", [ChunkVector("A", 0, [1.0])])
    store.add("other-data", [ChunkVector("B", 0, [1.0])])
    assert store.purge_expired(7, today) == removed
    assert len(store.query("other-data", [1.0], 1)) == 1
