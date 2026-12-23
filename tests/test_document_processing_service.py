from unittest.mock import patch

from app.schemas.chunk import DocumentChunk
from app.services.document_processing_service import (
    process_document_text,
)


@patch("app.services.document_processing_service.embedding_service")
@patch("app.services.document_processing_service.chunk_text")
@patch("app.services.document_processing_service.normalize_text")
def test_process_document_text_runs_complete_pipeline(
    mock_normalize,
    mock_chunk_text,
    mock_embedding_service,
):
    cleaned_text = "Cleaned document text"

    chunks = [
        DocumentChunk(
            text="First chunk",
            start_char=0,
            end_char=11,
            chunk_index=0,
        ),
        DocumentChunk(
            text="Second chunk",
            start_char=12,
            end_char=24,
            chunk_index=1
        ),
    ]

    embeddings = [[0.1, 0.2], [0.3, 0.4]]

    mock_normalize.return_value = cleaned_text
    mock_chunk_text.return_value = chunks
    mock_embedding_service.embed_texts.return_value = embeddings

    result_chunks, result_embeddings = process_document_text(
        "  Original document text  "
    )

    mock_normalize.assert_called_once_with(
        "  Original document text  "
    )
    mock_chunk_text.assert_called_once_with(
        cleaned_text,
        chunk_size=1000,
        overlap=150,
    )
    mock_embedding_service.embed_texts.assert_called_once_with(
        ["First chunk", "Second chunk"]
    )

    assert result_chunks == chunks
    assert result_embeddings == embeddings


@patch("app.services.document_processing_service.embedding_service")
@patch("app.services.document_processing_service.chunk_text")
@patch("app.services.document_processing_service.normalize_text")
def test_process_document_text_handles_no_chunks(
    mock_normalize,
    mock_chunk_text,
    mock_embedding_service,
):
    mock_normalize.return_value = ""
    mock_chunk_text.return_value = []
    mock_embedding_service.embed_texts.return_value = []

    chunks, embeddings = process_document_text("")

    assert chunks == []
    assert embeddings == []

    mock_embedding_service.embed_texts.assert_called_once_with([])


@patch("app.services.document_processing_service.embedding_service")
@patch("app.services.document_processing_service.chunk_text")
@patch("app.services.document_processing_service.normalize_text")
def test_process_document_text_returns_embedding_results(
    mock_normalize,
    mock_chunk_text,
    mock_embedding_service,
):
    chunks = [
        DocumentChunk(
            text="Sample text",
            start_char=0,
            end_char=11,
            chunk_index=0,
        )
    ]

    mock_normalize.return_value = "Sample text"
    mock_chunk_text.return_value = chunks
    mock_embedding_service.embed_texts.return_value = [[0.5, 0.6]]

    _, embeddings = process_document_text("Sample text")

    assert embeddings == [[0.5, 0.6]]