from unittest.mock import Mock, patch

from app.services.reranking_service import RerankingService


@patch("app.services.reranking_service.CrossEncoder")
def test_reranking_service_initializes_expected_model(mock_cross_encoder):
    RerankingService()

    mock_cross_encoder.assert_called_once_with(
        "cross-encoder/ms-marco-MiniLM-L-6-v2"
    )


@patch("app.services.reranking_service.CrossEncoder")
def test_rerank_returns_empty_list_for_no_documents(mock_cross_encoder):
    service = RerankingService()

    result = service.rerank(
        query="What is RAG?",
        documents=[],
    )

    assert result == []
    mock_cross_encoder.return_value.predict.assert_not_called()


@patch("app.services.reranking_service.CrossEncoder")
def test_rerank_sends_correct_query_document_pairs(mock_cross_encoder):
    model = mock_cross_encoder.return_value
    model.predict.return_value = [0.8, 0.4]

    service = RerankingService()

    result = service.rerank(
        query="What is RAG?",
        documents=["Document A", "Document B"],
    )

    model.predict.assert_called_once_with([
        ("What is RAG?", "Document A"),
        ("What is RAG?", "Document B"),
    ])

    assert result == [(0, 0.8), (1, 0.4)]


@patch("app.services.reranking_service.CrossEncoder")
def test_rerank_sorts_scores_descending_and_preserves_ties(
    mock_cross_encoder,
):
    model = mock_cross_encoder.return_value
    model.predict.return_value = [0.5, 0.9, 0.9, 0.2]

    service = RerankingService()

    result = service.rerank(
        query="test query",
        documents=["A", "B", "C", "D"],
    )

    assert result == [
        (1, 0.9),
        (2, 0.9),
        (0, 0.5),
        (3, 0.2),
    ]