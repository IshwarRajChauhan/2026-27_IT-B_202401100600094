"""Vector stores. Each session writes to its own namespace (REQ-3.5, NFR-12)."""

import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Protocol

import numpy as np
from pinecone import NotFoundError, Pinecone, ServerlessSpec
from tenacity import RetryCallState, retry, retry_if_result, stop_after_delay, wait_exponential

log = logging.getLogger(__name__)

_NAMESPACE_DATE = re.compile(r"session-(\d{8})-")


@dataclass(frozen=True)
class ChunkVector:
    candidate_id: str
    chunk_index: int
    values: Sequence[float]


@dataclass(frozen=True)
class ChunkMatch:
    candidate_id: str
    score: float


class VectorStore(Protocol):
    def add(self, namespace: str, vectors: Sequence[ChunkVector]) -> None: ...

    def query(self, namespace: str, vector: Sequence[float], count: int) -> list[ChunkMatch]:
        """Return up to `count` closest chunks by cosine similarity."""
        ...

    def delete(self, namespace: str) -> None: ...

    def purge_expired(self, retention_days: int, today: date | None = None) -> int:
        """Delete namespaces of abandoned sessions and return how many were removed."""
        ...


class InMemoryVectorStore:
    """Used for tests, and when no Pinecone key is configured."""

    def __init__(self) -> None:
        self._namespaces: dict[str, list[ChunkVector]] = {}

    def add(self, namespace: str, vectors: Sequence[ChunkVector]) -> None:
        self._namespaces.setdefault(namespace, []).extend(vectors)

    def query(self, namespace: str, vector: Sequence[float], count: int) -> list[ChunkMatch]:
        stored = self._namespaces.get(namespace, [])
        if not stored:
            return []
        scores = np.array([item.values for item in stored]) @ np.asarray(vector)
        return [ChunkMatch(stored[i].candidate_id, float(scores[i])) for i in np.argsort(-scores)[:count]]

    def delete(self, namespace: str) -> None:
        self._namespaces.pop(namespace, None)

    def purge_expired(self, retention_days: int, today: date | None = None) -> int:
        expired = [name for name in self._namespaces if _is_expired(name, retention_days, today)]
        for name in expired:
            self.delete(name)
        return len(expired)


class PineconeVectorStore:
    def __init__(self, api_key: str, index_name: str, dimension: int, cloud: str, region: str):
        client = Pinecone(api_key=api_key)
        if not client.has_index(index_name):
            client.create_index(
                name=index_name,
                dimension=dimension,
                metric="cosine",
                spec=ServerlessSpec(cloud=cloud, region=region),
            )
        self._index = client.index(index_name)

    def add(self, namespace: str, vectors: Sequence[ChunkVector]) -> None:
        response = self._index.upsert(
            vectors=[
                (
                    f"{item.candidate_id}-{item.chunk_index}",
                    [float(value) for value in item.values],
                    {"candidate_id": item.candidate_id, "chunk_index": item.chunk_index},
                )
                for item in vectors
            ],
            namespace=namespace,
            batch_size=100,
            show_progress=False,
        )
        if response.upserted_count < len(vectors):
            raise RuntimeError("Pinecone did not store every resume section")

    def query(self, namespace: str, vector: Sequence[float], count: int) -> list[ChunkMatch]:
        """Pinecone is eventually consistent, so repeat until every new vector is visible."""

        def give_up(state: RetryCallState) -> list[ChunkMatch]:
            matches = state.outcome.result()
            log.warning("Pinecone returned %d of %d vectors", len(matches), count)
            return matches

        @retry(
            retry=retry_if_result(lambda matches: len(matches) < count),
            wait=wait_exponential(multiplier=0.5, max=4),
            stop=stop_after_delay(30),
            retry_error_callback=give_up,
        )
        def run() -> list[ChunkMatch]:
            response = self._index.query(
                vector=[float(value) for value in vector], top_k=count, namespace=namespace, include_metadata=True
            )
            return [ChunkMatch(match.metadata["candidate_id"], match.score) for match in response.matches]

        return run()

    def delete(self, namespace: str) -> None:
        try:
            self._index.namespaces.delete(name=namespace)
        except NotFoundError:
            log.info("namespace was already deleted")

    def purge_expired(self, retention_days: int, today: date | None = None) -> int:
        names = [item.name for page in self._index.namespaces.list(prefix="session-") for item in page.namespaces]
        expired = [name for name in names if _is_expired(name, retention_days, today)]
        for name in expired:
            self.delete(name)
        return len(expired)


def _is_expired(namespace: str, retention_days: int, today: date | None) -> bool:
    match = _NAMESPACE_DATE.match(namespace)
    if not match:
        return False
    created = datetime.strptime(match.group(1), "%Y%m%d").date()
    return (today or datetime.now(UTC).date()) - created >= timedelta(days=retention_days)
