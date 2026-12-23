from uuid import uuid4
from app.services.retrieval_service import RetrievalService
from types import SimpleNamespace
from unittest.mock import Mock

def test_retrieval_with_fake_document_id_returns_no_results():
    service = RetrievalService()

    user_id = uuid4()

    results = service.retrieve(
        query = "What machine learning projects has this person worked on?",
        user_id=user_id,
        limit = 3,
        document_id = "11111111-1111-1111-1111-111111111111",
    )

    assert results == []


def test_retrieval_converts_search_results():
    service = RetrievalService.__new__(RetrievalService)

    service.embedding_service = Mock()
    service.embedding_service.embed_text.return_value = [0.1, 0.2]

    service.vector_store = Mock()
    service.vector_store.search.return_value = [
        SimpleNamespace(
            payload={
                "document_id": "doc-123",
                "chunk_index": 2,
                "text": "Machine learning project experience.",
                "start_char": 100,
                "end_char": 140,
            },
            score=0.95,
        )
    ]

    user_id = uuid4()

    results = service.retrieve(
        user_id=user_id,
        query="Machine learning projects",
    )

    assert len(results) == 1
    assert results[0].document_id == "doc-123"
    assert results[0].chunk_index == 2
    assert results[0].text == "Machine learning project experience."
    assert results[0].score == 0.95
    assert results[0].start_char == 100
    assert results[0].end_char == 140

    service.embedding_service.embed_text.assert_called_once_with(
        "Machine learning projects"
    )