"""Chunks and indexes resumes, then scores them against a job description."""

from collections import defaultdict
from collections.abc import Sequence

import numpy as np
from langchain_text_splitters import RecursiveCharacterTextSplitter

from ..models import ParsedResume
from .embedding import Embedder
from .store import ChunkVector, VectorStore


def _word_count(text: str) -> int:
    return len(text.split())


class SemanticMatcher:
    def __init__(
        self,
        embedder: Embedder,
        store: VectorStore,
        chunk_words: int = 150,
        overlap_words: int = 30,
        best_chunks: int = 3,
    ):
        self._embedder = embedder
        self._store = store
        self._best_chunks = best_chunks
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_words,
            chunk_overlap=overlap_words,
            length_function=_word_count,
            separators=["\n\n", "\n", ". ", " "],
        )

    def split(self, text: str) -> list[str]:
        return self._splitter.split_text(text)

    def index(self, namespace: str, resumes: Sequence[ParsedResume]) -> int:
        """Embed and store every resume chunk. Returns the number stored."""
        chunks = [
            (resume.candidate_id, position, chunk)
            for resume in resumes
            for position, chunk in enumerate(self.split(resume.masked_text))
        ]
        if not chunks:
            return 0
        embeddings = self._embedder.embed([chunk for _, _, chunk in chunks])
        self._store.add(
            namespace,
            [ChunkVector(cid, position, row) for (cid, position, _), row in zip(chunks, embeddings, strict=True)],
        )
        return len(chunks)

    def score(self, namespace: str, job_description: str, chunk_count: int) -> dict[str, float]:
        """Return a 0-100 semantic score per candidate (REQ-3.6, REQ-3.7).

        For each job description segment, a candidate scores the mean similarity of their
        best chunks. The final value is the average over segments.
        """
        segments = self._embedder.embed(self.split(job_description))
        totals: dict[str, float] = defaultdict(float)
        for segment in segments:
            by_candidate: dict[str, list[float]] = defaultdict(list)
            for match in self._store.query(namespace, segment, chunk_count):
                by_candidate[match.candidate_id].append(match.score)
            for candidate_id, similarities in by_candidate.items():
                best = sorted(similarities, reverse=True)[: self._best_chunks]
                totals[candidate_id] += float(np.mean(best)) / len(segments)
        return {cid: round(min(max(total, 0.0), 1.0) * 100, 1) for cid, total in totals.items()}
