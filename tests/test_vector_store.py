
import pytest

from uuid import uuid4
from app.schemas.chunk import DocumentChunk
from app.services.vector_store_service import VectorStoreService


def test_store_document_chunks_rejects_length_mismatch():
    service = VectorStoreService()
    user_id = uuid4()

    chunks = [
        DocumentChunk(
            chunk_index=0,
            text="hello",
            start_char=0,
            end_char=5,
        )
    ]

    embeddings = []

    with pytest.raises(ValueError):
        service.store_document_chunks(
            document_id="123e4567-e89b-12d3-a456-426614174000",
            user_id=user_id,
            chunks=chunks,
            embeddings=embeddings,
        )


def test_delete_document_chunks(monkeypatch):
    service = VectorStoreService()

    deleted_data = {}

    def fake_delete(**kwargs):
        deleted_data.update(kwargs)

    monkeypatch.setattr(
        service.client,
        "delete",
        fake_delete,
    )

    document_id = "123e4567-e89b-12d3-a456-426614174000"

    service.delete_document_chunks(document_id)

    assert deleted_data["collection_name"] == service.collection_name
    assert deleted_data["wait"] is True

    selector = deleted_data["points_selector"]
    conditions = selector.filter.must

    assert len(conditions) == 1
    assert conditions[0].key == "document_id"
    assert conditions[0].match.value == document_id


def test_ensure_collection_does_nothing_if_collection_exists(
    monkeypatch,
):
    service = VectorStoreService()

    monkeypatch.setattr(
        service.client,
        "collection_exists",
        lambda name: True,
    )

    def fail_if_called(**kwargs):
        raise AssertionError("create_collection should not be called")

    monkeypatch.setattr(
        service.client,
        "create_collection",
        fail_if_called,
    )

    service.ensure_collection()


def test_ensure_collection_creates_missing_collection(
    monkeypatch,
):
    service = VectorStoreService()

    created_data = {}

    monkeypatch.setattr(
        service.client,
        "collection_exists",
        lambda name: False,
    )

    def fake_create_collection(**kwargs):
        created_data.update(kwargs)

    monkeypatch.setattr(
        service.client,
        "create_collection",
        fake_create_collection,
    )

    service.ensure_collection()

    assert created_data["collection_name"] == service.collection_name
    assert created_data["vectors_config"].size == 384


def test_store_document_chunks_successfully(monkeypatch):
    service = VectorStoreService()
    user_id = uuid4()
    document_id = "test-document"

    chunks = [
        DocumentChunk(
            chunk_index=0,
            text="Hello Nexora",
            start_char=0,
            end_char=12,
        )
    ]

    embeddings = [[0.1, 0.2, 0.3]]

    upserted_data = {}

    def fake_upsert(**kwargs):
        upserted_data.update(kwargs)

    monkeypatch.setattr(
        service.client,
        "upsert",
        fake_upsert,
    )

    service.store_document_chunks(
        document_id=document_id,
        user_id=user_id,
        chunks=chunks,
        embeddings=embeddings,
        project_id="project-123",
    )

    assert upserted_data["collection_name"] == service.collection_name

    point = upserted_data["points"][0]

    assert point.vector == embeddings[0]
    assert point.payload["document_id"] == document_id
    assert point.payload["user_id"] == str(user_id)
    assert point.payload["project_id"] == "project-123"
    assert point.payload["chunk_index"] == 0
    assert point.payload["text"] == "Hello Nexora"


def test_search_applies_user_document_and_project_filters(
    monkeypatch,
):
    service = VectorStoreService()
    user_id = uuid4()

    expected_points = [object()]
    query_data = {}

    class FakeResult:
        points = expected_points

    def fake_query_points(**kwargs):
        query_data.update(kwargs)
        return FakeResult()

    monkeypatch.setattr(
        service.client,
        "query_points",
        fake_query_points,
    )

    result = service.search(
        query_vector=[0.1, 0.2],
        user_id=user_id,
        limit=5,
        document_id="document-123",
        project_id="project-123",
    )

    assert result == expected_points
    assert query_data["collection_name"] == service.collection_name
    assert query_data["query"] == [0.1, 0.2]
    assert query_data["limit"] == 5

    conditions = query_data["query_filter"].must

    assert len(conditions) == 3
    assert conditions[0].key == "user_id"
    assert conditions[1].key == "document_id"
    assert conditions[2].key == "project_id"


def test_get_chunks_rejects_invalid_batch_size():
    service = VectorStoreService()

    with pytest.raises(ValueError, match="batch_size must be greater than zero"):
        service.get_chunks(
            user_id=uuid4(),
            batch_size=0,
        )


def test_get_chunks_retrieves_records_and_applies_filters(monkeypatch):
    service = VectorStoreService()
    user_id = uuid4()

    expected_records = [
        type(
            "Record",
            (),
            {
                "payload": {
                    "document_id": "document-123",
                    "chunk_index": 0,
                }
            },
        )()
    ]

    scroll_data = {}

    def fake_scroll(**kwargs):
        scroll_data.update(kwargs)
        return expected_records, None

    monkeypatch.setattr(service.client, "scroll", fake_scroll)

    result = service.get_chunks(
        user_id=user_id,
        document_id="document-123",
        project_id="project-123",
        batch_size=50,
    )

    assert result == expected_records
    assert scroll_data["collection_name"] == service.collection_name
    assert scroll_data["limit"] == 50
    assert scroll_data["with_payload"] is True
    assert scroll_data["with_vectors"] is False

    conditions = scroll_data["scroll_filter"].must

    assert len(conditions) == 3
    assert conditions[0].key == "user_id"
    assert conditions[1].key == "document_id"
    assert conditions[2].key == "project_id"


def test_get_chunks_handles_pagination_and_sorts_records(monkeypatch):
    service = VectorStoreService()
    user_id = uuid4()

    def make_record(document_id, chunk_index):
        return type(
            "Record",
            (),
            {
                "payload": {
                    "document_id": document_id,
                    "chunk_index": chunk_index,
                }
            },
        )()

    first_page = [
        make_record("document-b", 1),
        make_record("document-a", 2),
    ]
    second_page = [
        make_record("document-a", 0),
    ]

    calls = []

    def fake_scroll(**kwargs):
        calls.append(kwargs)

        if len(calls) == 1:
            return first_page, "next-page"

        return second_page, None

    monkeypatch.setattr(service.client, "scroll", fake_scroll)

    result = service.get_chunks(
        user_id=user_id,
        batch_size=2,
    )

    assert len(calls) == 2
    assert calls[0]["offset"] is None
    assert calls[1]["offset"] == "next-page"

    assert [
        (
            record.payload["document_id"],
            record.payload["chunk_index"],
        )
        for record in result
    ] == [
        ("document-a", 0),
        ("document-a", 2),
        ("document-b", 1),
    ]