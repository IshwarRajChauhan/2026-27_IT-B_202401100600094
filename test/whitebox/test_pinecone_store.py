"""White-box tests of the Pinecone adapter with a stand-in for the Pinecone client."""

from datetime import date
from types import SimpleNamespace as Obj

import pytest
from pinecone import NotFoundError

from resume_screener.matching import store as module
from resume_screener.matching.store import ChunkVector, PineconeVectorStore


class FakeIndex:
    def __init__(self):
        self.vectors, self.queries_until_visible, self.deleted = {}, 0, []
        self.namespaces = Obj(delete=self._delete, list=self._list)

    def upsert(self, vectors, namespace, batch_size, show_progress):
        self.vectors.setdefault(namespace, []).extend(vectors)
        return Obj(upserted_count=len(vectors))

    def query(self, vector, top_k, namespace, include_metadata):
        visible = self.vectors.get(namespace, []) if self.queries_until_visible == 0 else []
        self.queries_until_visible = max(0, self.queries_until_visible - 1)
        return Obj(matches=[Obj(metadata=meta, score=0.5) for _, _, meta in visible[:top_k]])

    def _delete(self, name):
        if name not in self.vectors:
            raise NotFoundError("missing")
        del self.vectors[name]

    def _list(self, prefix):
        yield Obj(namespaces=[Obj(name=name) for name in self.vectors if name.startswith(prefix)])


@pytest.fixture
def client(monkeypatch):
    fake = Obj(existing=set(), created=[], data=FakeIndex())
    fake.has_index = lambda name: name in fake.existing
    fake.create_index = lambda **options: fake.created.append(options)
    fake.index = lambda name: fake.data
    monkeypatch.setattr(module, "Pinecone", lambda api_key: fake)
    return fake


def make_store():
    return PineconeVectorStore("key", "resume-screening", 384, "aws", "us-east-1")


def test_index_is_created_only_when_missing(client):
    make_store()
    assert client.created[0]["dimension"] == 384
    assert client.created[0]["metric"] == "cosine"
    client.existing.add("resume-screening")
    make_store()
    assert len(client.created) == 1


def test_only_candidate_and_chunk_number_are_stored(client):
    make_store().add("ns", [ChunkVector("C001", 0, [0.1])])
    assert client.data.vectors["ns"] == [("C001-0", [0.1], {"candidate_id": "C001", "chunk_index": 0})]


def test_query_waits_until_new_vectors_are_visible(client):
    store = make_store()
    store.add("ns", [ChunkVector("C001", 0, [0.1])])
    client.data.queries_until_visible = 1
    assert [match.candidate_id for match in store.query("ns", [0.1], 1)] == ["C001"]


def test_deleting_twice_is_harmless(client):
    store = make_store()
    store.add("ns", [ChunkVector("C001", 0, [0.1])])
    store.delete("ns")
    store.delete("ns")


def test_purge_removes_only_old_sessions(client):
    store = make_store()
    for name in ("session-20261201-a", "session-20261220-b", "keep"):
        store.add(name, [ChunkVector("C001", 0, [0.1])])
    assert store.purge_expired(7, date(2026, 12, 21)) == 1
    assert set(client.data.vectors) == {"session-20261220-b", "keep"}
