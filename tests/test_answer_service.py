from uuid import uuid4
from unittest.mock import Mock

from app.schemas.retrieval import RetrievalResult
from app.services.answer_service import AnswerService

TEST_USER_ID = uuid4()


def test_answer_keeps_negative_reranking_scores_when_threshold_is_zero(monkeypatch):
    service = AnswerService()

    results = [
        RetrievalResult(
            document_id="doc-1",
            chunk_index=2,
            text="The RAG pipeline used Amazon Bedrock.",
            score=5.7,
            start_char=0,
            end_char=40,
        ),
        RetrievalResult(
            document_id="doc-1",
            chunk_index=5,
            text="A separate project used Amazon EMR.",
            score=-3.2,
            start_char=100,
            end_char=135,
        ),
    ]

    service.retrieval_service.retrieve = Mock(
        return_value=results
    )
    service.llm_service.generate = Mock(
        return_value="The RAG pipeline used Amazon Bedrock. [Source 1]"
    )

    service.validation_service.is_supported = Mock(
        return_value=True
    )

    service.validation_service.are_citations_supported = Mock(
        return_value=True
    )

    monkeypatch.setattr(
        "app.services.answer_service.settings.reranking_min_score",
        0.0,
    )

    response = service.answer(
        user_id=TEST_USER_ID,
        query="Which service did the RAG pipeline use?"
    )

    assert len(response.sources) == 2
    assert response.sources[0].chunk_index == 2
    assert response.sources[1].chunk_index == 5

    prompt = service.llm_service.generate.call_args.kwargs["prompt"]

    assert "Amazon Bedrock" in prompt
    assert "A separate project used Amazon EMR." in prompt


def test_answer_does_not_claim_unsupported_project_details(monkeypatch):
    service = AnswerService()

    results = [
        RetrievalResult(
            document_id="doc-1",
            chunk_index=2,
            text=(
                "The RAG pipeline used Amazon Bedrock. "
                "A separate project used Amazon EMR and Amazon EKS."
            ),
            score=5.7,
            start_char=0,
            end_char=100,
        ),
    ]

    service.retrieval_service.retrieve = Mock(return_value=results)
    service.llm_service.generate = Mock(
        return_value=(
            "The RAG pipeline used Amazon Bedrock, "
            "Amazon EMR, and Amazon EKS. [Source 1]"
        )
    )
    service.validation_service.is_supported = Mock(
        return_value=False
    )

    monkeypatch.setattr(
        "app.services.answer_service.settings.reranking_min_score",
        0.0,
    )

    response = service.answer(
        user_id=TEST_USER_ID,
        query="Which service did the RAG pipeline use?"
    )

    assert "Amazon Bedrock" not in response.answer
    assert "Amazon EMR" not in response.answer
    assert "Amazon EKS" not in response.answer
    assert "couldn't verify" in response.answer


def test_answer_passes_project_id_to_retrieval():
    service = AnswerService()

    service.retrieval_service.retrieve = Mock(
        return_value=[]
    )

    service.answer(
        user_id=TEST_USER_ID,
        query="What does this project contain?",
        project_id="project-123",
    )

    service.retrieval_service.retrieve.assert_called_once_with(
        user_id=TEST_USER_ID,
        query="What does this project contain?",
        limit=3,
        document_id=None,
        project_id="project-123",
    )


def test_has_valid_citations_accepts_existing_sources():
    assert AnswerService._has_valid_citations(
        answer="The project uses RAG. [Source 1] [Source 2]",
        source_count=2,
    )


def test_has_valid_citations_rejects_nonexistent_source():
    assert not AnswerService._has_valid_citations(
        answer="The project uses RAG. [Source 3]",
        source_count=2,
    )


def test_has_valid_citations_rejects_source_zero():
    assert not AnswerService._has_valid_citations(
        answer="The project uses RAG. [Source 0]",
        source_count=2,
    )


def test_has_valid_citations_rejects_malformed_source():
    assert not AnswerService._has_valid_citations(
        answer="The project uses RAG. [Source abc]",
        source_count=2,
    )


def test_has_valid_citations_rejects_missing_citations():
    assert not AnswerService._has_valid_citations(
        answer="The project uses RAG.",
        source_count=2,
    )


def test_has_valid_citations_rejects_unclosed_source():
    assert not AnswerService._has_valid_citations(
        answer="The project uses RAG. [Source 1",
        source_count=2,
    )

def test_answer_rejects_generated_answer_without_citations(monkeypatch):
    service = AnswerService()

    results = [
        RetrievalResult(
            document_id="doc-1",
            chunk_index=0,
            text="TECHNICAL SKILLS: Python, FastAPI.",
            score=2.0,
            start_char=0,
            end_char=35,
        ),
    ]

    service.retrieval_service.retrieve = Mock(return_value=results)
    service.llm_service.generate = Mock(
        return_value="The resume mentions Python and FastAPI."
    )
    service.validation_service.is_supported = Mock(
        return_value=True
    )

    service.validation_service.are_citations_supported = Mock(
        return_value=True
    )

    monkeypatch.setattr(
        "app.services.answer_service.settings.reranking_min_score",
        0.0,
    )

    response = service.answer(
        user_id=TEST_USER_ID,
        query="What skills are mentioned?",
    )

    assert response.answer == (
        "The resume mentions Python and FastAPI. [Source 1]"
    )



def test_answer_repairs_missing_citations(monkeypatch):
    service = AnswerService()

    results = [
        RetrievalResult(
            document_id="doc-1",
            chunk_index=0,
            text="TECHNICAL SKILLS: Python, FastAPI.",
            score=2.0,
            start_char=0,
            end_char=35,
        ),
    ]

    service.retrieval_service.retrieve = Mock(return_value=results)

    service.llm_service.generate = Mock(
        return_value="The resume mentions Python and FastAPI."
    )

    service.validation_service.is_supported = Mock(return_value=True)

    service.validation_service.are_citations_supported = Mock(
    return_value=True
    )

    service.validation_service.assign_citations = Mock(
        return_value=(
            "The resume mentions Python and FastAPI. [Source 1]"
        )
    )

    monkeypatch.setattr(
        "app.services.answer_service.settings.reranking_min_score",
        0.0,
    )

    response = service.answer(
        user_id=TEST_USER_ID,
        query="What skills are mentioned?",
    )

    assert response.answer == (
        "The resume mentions Python and FastAPI. [Source 1]"
    )
    assert service.llm_service.generate.call_count == 1
    service.validation_service.assign_citations.assert_called_once()


def test_extracts_technical_skill_categories_from_resume():
    context = """
    [Source 1]
    TECHNICAL SKILLS
    AI / GenAI: RAG, semantic search, sentence embeddings,
    ChromaDB, Hugging Face, prompt engineering, tool calling,
    voice AI, CNNs, TensorFlow, Keras, scikit-learn

    Backend / MLOps: Python, FastAPI, Flask, REST APIs,
    WebSockets, asyncio, Docker, GitHub Actions CI/CD,
    pytest, Gunicorn

    Data / Tools: SQL, pandas, NumPy, Jupyter,
    Git/GitHub, Power BI; Java and C++ fundamentals
    """

    service = AnswerService()

    result = service._extract_technical_skill_categories(
        context=context,
    )

    assert result["programming languages"] == [
        "Python",
        "Java",
        "C++",
    ]

    assert result["backend frameworks"] == [
        "FastAPI",
        "Flask",
    ]

    assert "RAG" in result["AI technologies"]
    assert "TensorFlow" in result["AI technologies"]
    assert "scikit-learn" in result["AI technologies"]


def test_builds_technical_skill_category_answer():
    results = [
        Mock(
            text=(
                "AI / GenAI: RAG, TensorFlow\n"
                "Backend / MLOps: Python, FastAPI"
            )
        ),
        Mock(
            text=(
                "AI / GenAI: ChromaDB\n"
                "Backend / MLOps: Java, Flask"
            )
        ),
    ]

    answer = AnswerService._build_technical_skill_category_answer(
        query=(
            "List programming languages, AI technologies, "
            "and backend frameworks."
        ),
        results=results,
    )

    assert "Programming Languages: Python, Java. [Source 1] [Source 2]" in answer
    assert "Ai Technologies: RAG, TensorFlow, ChromaDB. [Source 1] [Source 2]" in answer
    assert "Backend Frameworks: FastAPI, Flask. [Source 1] [Source 2]" in answer


def test_category_answer_returns_none_when_category_is_missing():
    results = [
        Mock(
            text=(
                "AI / GenAI: RAG, TensorFlow\n"
                "Backend / MLOps: Python, Java"
            )
        )
    ]

    answer = AnswerService._build_technical_skill_category_answer(
        query=(
            "List programming languages, AI technologies, "
            "and backend frameworks."
        ),
        results=results,
    )

    assert answer is None


def test_answer_filters_results_below_positive_reranking_threshold(monkeypatch):
    service = AnswerService()

    results = [
        RetrievalResult(
            document_id="doc-1",
            chunk_index=0,
            text="Python is a programming language.",
            score=0.8,
            start_char=0,
            end_char=35,
        ),
        RetrievalResult(
            document_id="doc-1",
            chunk_index=1,
            text="FastAPI is a backend framework.",
            score=0.2,
            start_char=40,
            end_char=72,
        ),
    ]

    service.retrieval_service.retrieve = Mock(return_value=results)
    service.llm_service.generate = Mock(
        return_value="Python is a programming language. [Source 1]"
    )
    service.validation_service.is_supported = Mock(return_value=True)
    service.validation_service.are_citations_supported = Mock(
        return_value=True
    )

    monkeypatch.setattr(
        "app.services.answer_service.settings.reranking_min_score",
        0.5,
    )

    response = service.answer(
        user_id=TEST_USER_ID,
        query="Which programming language is mentioned?",
    )

    assert len(response.sources) == 1
    assert response.sources[0].chunk_index == 0
    assert "Python is a programming language." in response.answer


def test_answer_returns_fallback_when_citation_assignment_fails(monkeypatch):
    service = AnswerService()

    results = [
        RetrievalResult(
            document_id="doc-1",
            chunk_index=0,
            text="The resume mentions Python.",
            score=2.0,
            start_char=0,
            end_char=28,
        ),
    ]

    service.retrieval_service.retrieve = Mock(return_value=results)
    service.llm_service.generate = Mock(
        return_value="The resume mentions Python."
    )
    service.validation_service.is_supported = Mock(return_value=True)
    service.validation_service.assign_citations = Mock(
        return_value=None
    )

    monkeypatch.setattr(
        "app.services.answer_service.settings.reranking_min_score",
        0.0,
    )

    response = service.answer(
        user_id=TEST_USER_ID,
        query="Which programming language is mentioned?",
    )

    assert "valid source citations" in response.answer
    assert len(response.sources) == 1


def test_answer_returns_fallback_when_second_support_validation_fails(monkeypatch):
    service = AnswerService()

    results = [
        RetrievalResult(
            document_id="doc-1",
            chunk_index=0,
            text="The resume mentions Python.",
            score=2.0,
            start_char=0,
            end_char=28,
        ),
    ]

    service.retrieval_service.retrieve = Mock(return_value=results)
    service.llm_service.generate = Mock(
        return_value="The resume mentions Python."
    )
    service.validation_service.is_supported = Mock(
        side_effect=[True, False]
    )
    service.validation_service.assign_citations = Mock(
        return_value="The resume mentions Python. [Source 1]"
    )

    monkeypatch.setattr(
        "app.services.answer_service.settings.reranking_min_score",
        0.0,
    )

    response = service.answer(
        user_id=TEST_USER_ID,
        query="Which programming language is mentioned?",
    )

    assert "couldn't verify" in response.answer
    assert service.validation_service.is_supported.call_count == 2


def test_answer_returns_fallback_when_assigned_citations_remain_invalid(monkeypatch):
    service = AnswerService()

    results = [
        RetrievalResult(
            document_id="doc-1",
            chunk_index=0,
            text="The resume mentions Python.",
            score=2.0,
            start_char=0,
            end_char=28,
        ),
    ]

    service.retrieval_service.retrieve = Mock(return_value=results)
    service.llm_service.generate = Mock(
        return_value="The resume mentions Python."
    )
    service.validation_service.is_supported = Mock(return_value=True)
    service.validation_service.assign_citations = Mock(
        return_value="The resume mentions Python. [Source 2]"
    )
    service.validation_service.are_citations_supported = Mock(
    return_value=True
)

    monkeypatch.setattr(
        "app.services.answer_service.settings.reranking_min_score",
        0.0,
    )

    response = service.answer(
        user_id=TEST_USER_ID,
        query="Which programming language is mentioned?",
    )

    assert "valid source citations" in response.answer
    assert service.validation_service.is_supported.call_count == 2
    service.validation_service.are_citations_supported.assert_not_called()


def test_answer_returns_fallback_when_citations_do_not_support_claims(monkeypatch):
    service = AnswerService()

    results = [
        RetrievalResult(
            document_id="doc-1",
            chunk_index=0,
            text="The resume mentions Python.",
            score=2.0,
            start_char=0,
            end_char=28,
        ),
    ]

    service.retrieval_service.retrieve = Mock(return_value=results)
    service.llm_service.generate = Mock(
        return_value="The resume mentions Python."
    )
    service.validation_service.is_supported = Mock(return_value=True)
    service.validation_service.assign_citations = Mock(
        return_value="The resume mentions Python. [Source 1]"
    )
    service.validation_service.are_citations_supported = Mock(
    return_value=False
)

    monkeypatch.setattr(
        "app.services.answer_service.settings.reranking_min_score",
        0.0,
    )

    response = service.answer(
        user_id=TEST_USER_ID,
        query="Which programming language is mentioned?",
    )

    assert "citations support each claim" in response.answer
    assert service.validation_service.is_supported.call_count == 2
    service.validation_service.are_citations_supported.assert_called_once()


def test_builds_general_skill_list_from_resume_chunks():
    results = [
        Mock(
            chunk_index=1,
            text=(
                "CORE COMPETENCIES & SKILLS\n"
                "Customer Operations: Voice Support, "
                "Email & Chat Support, Active Listening\n"
                "Technical & Data: Data Entry, "
                "CRM Systems Awareness\n"
                "EDUCATION: Graduation"
            ),
        ),
        Mock(
            chunk_index=2,
            text=(
                "Professional Strengths: Problem Solving, "
                "Time Management, Adaptability\n"
                "EDUCATION: Graduation\n"
                "Languages & Additional Information: "
                "English, Hindi, Marathi"
            ),
        ),
    ]

    answer = AnswerService._build_general_skill_list_answer(
        query="List all the skills mentioned in this document.",
        results=results,
    )

    assert "Voice Support [Source 1]" in answer
    assert "Data Entry [Source 1]" in answer
    assert "Problem Solving [Source 2]" in answer
    assert "English" not in answer
    assert "Hindi" not in answer


def test_general_skill_list_returns_none_without_skills_section():
    results = [
        Mock(
            chunk_index=0,
            text="Python, FastAPI, and Docker.",
        )
    ]

    answer = AnswerService._build_general_skill_list_answer(
        query="List all the skills mentioned.",
        results=results,
    )

    assert answer is None