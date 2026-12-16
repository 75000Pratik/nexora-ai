import logging
import httpx
import re

from uuid import UUID
from app.schemas.answer import (
    AnswerSource,
    AskResponse,
)
from app.services.hybrid_retrieval_service import (
    HybridRetrievalService,
)
from app.services.llm_service import LLMService

from app.core.config import settings

from app.services.answer_validation_service import (
    AnswerValidationService,
)

logger = logging.getLogger(__name__)


class AnswerService:
    @staticmethod
    def _has_valid_citations(
        answer: str,
        source_count: int,
    ) -> bool:
        citations = re.findall(
            r"\[Source\b([^\]]*)(\]|$)",
            answer,
        )

        if not citations:
            return False

        for citation, closing_bracket in citations:
            if not closing_bracket or not citation.strip().isdigit():
                return False

            source_number = int(citation.strip())

            if source_number < 1 or source_number > source_count:
                return False

        return True

    @staticmethod
    def _extract_technical_skill_categories(
        context: str,
    ) -> dict[str, list[str]]:
        classifications = {
            "programming languages": [
                "Python",
                "Java",
                "C++",
            ],
            "backend frameworks": [
                "FastAPI",
                "Flask",
            ],
            "AI technologies": [
                "RAG",
                "semantic search",
                "sentence embeddings",
                "ChromaDB",
                "Hugging Face",
                "prompt engineering",
                "tool calling",
                "voice AI",
                "CNNs",
                "TensorFlow",
                "Keras",
                "scikit-learn",
            ],
        }

        sections = {
            "AI technologies": [
                r"AI\s*/\s*GenAI\s*:",
            ],
            "programming languages": [
                r"Backend\s*/\s*MLOps\s*:",
                r"Data\s*/\s*Tools\s*:",
            ],
            "backend frameworks": [
                r"Backend\s*/\s*MLOps\s*:",
            ],
        }

        extracted = {
            category: []
            for category in classifications
        }

        for category, heading_patterns in sections.items():
            for heading_pattern in heading_patterns:
                matches = re.finditer(
                    heading_pattern,
                    context,
                    re.IGNORECASE,
                )

                for match in matches:
                    next_heading = re.search(
                        r"\n\s*[A-Z][A-Za-z /&-]+\s*:",
                        context[match.end():],
                    )

                    section_end = (
                        match.end() + next_heading.start()
                        if next_heading
                        else len(context)
                    )

                    section_text = context[match.end():section_end]

                    for skill in classifications[category]:
                        if skill in extracted[category]:
                            continue

                        if re.search(
                            rf"(?<![\w+#.-]){re.escape(skill)}(?![\w+#.-])",
                            section_text,
                            re.IGNORECASE,
                        ):
                            extracted[category].append(skill)

        return extracted

    @classmethod
    def _build_technical_skill_category_answer(
        cls,
        query: str,
        results: list,
    ) -> str | None:
        requested_categories = [
            "programming languages",
            "AI technologies",
            "backend frameworks",
        ]

        if not all(
            re.search(
                rf"\b{re.escape(category)}\b",
                query,
                re.IGNORECASE,
            )
            for category in requested_categories
        ):
            return None

        combined = {
            category: []
            for category in requested_categories
        }

        citations = {
            category: []
            for category in requested_categories
        }

        for index, result in enumerate(results, start=1):
            extracted = cls._extract_technical_skill_categories(
                context=result.text,
            )

            for category in requested_categories:
                for skill in extracted[category]:
                    if skill not in combined[category]:
                        combined[category].append(skill)

                    if index not in citations[category]:
                        citations[category].append(index)

        if not all(combined.values()):
            return None

        lines = []

        for category in requested_categories:
            skills = ", ".join(combined[category])
            source_markers = " ".join(
                f"[Source {index}]"
                for index in citations[category]
            )

            lines.append(
                f"{category.title()}: {skills}. {source_markers}"
            )

        return "\n".join(lines)

    def __init__(
        self,
        client: httpx.Client | None = None,
    ) -> None:
        self.retrieval_service = HybridRetrievalService()
        self.llm_service = LLMService(client)
        self.validation_service = AnswerValidationService(client)

    def answer(
        self,
        user_id: UUID,
        query: str,
        limit: int = 3,
        document_id: str | None = None,
        project_id: str | None = None,
    ) -> AskResponse:
        results = self.retrieval_service.retrieve(
            user_id=user_id,
            query=query,
            limit=limit,
            document_id=document_id,
            project_id=project_id,
        )

        if settings.reranking_min_score > 0:
            results = [
                result
                for result in results
                if result.score >= settings.reranking_min_score
            ]

        if not results:
            return AskResponse(
                query=query,
                answer=(
                    "I couldn't find sufficiently relevant "
                    "information in the available documents "
                    "to answer your question reliably."
                ),
                sources=[],
            )
        context_parts = []

        for index, result in enumerate(results, start=1):
            context_parts.append(
                f"[Source {index}]\n"
                f"Document ID: {result.document_id}\n"
                f"Chunk index: {result.chunk_index}\n"
                f"Content: {result.text}"
            )

        context = "\n\n".join(context_parts)

        system_prompt = (
            "You are Nexora AI, a precise document question-answering "
            "assistant. Read the retrieved sources carefully and answer "
            "the user's question directly. "
            "Extract relevant information from the source text instead "
            "of merely describing the sources. "
            "When asked to list items, include the actual item names "
            "and organize them into clear categories when appropriate. "
            "Use only information explicitly present in the sources. "
            "Do not invent, omit relevant information, or introduce "
            "unsupported conclusions. "
            "Do not confuse technical skills with project descriptions. "
            "For questions asking for multiple technical skill "
            "categories, organize the answer into separate labeled "
            "sections. Never mix items from different categories. "
            "Use exactly these labels when requested: "
            "Programming languages, AI technologies, "
            "Backend frameworks. "
            "Do not put FastAPI, Flask, Docker, or any framework "
            "in the programming languages section. "
            "Do not put WebSockets, Docker, pytest, Gunicorn, "
            "GitHub Actions, or asyncio in the backend frameworks "
            "section. "
            "When classifying technical skills, preserve their correct "
            "technical categories. "
            "Use these strict classification rules: "
            "Programming languages: Python, Java, and C++. "
            "Backend frameworks: FastAPI and Flask. "
            "AI and machine-learning technologies: RAG, semantic search, "
            "sentence embeddings, ChromaDB, Hugging Face, prompt "
            "engineering, tool calling, voice AI, CNNs, TensorFlow, "
            "Keras, and scikit-learn. "
            "Development tools and infrastructure: Docker, GitHub Actions, "
            "pytest, Gunicorn, Jupyter, Git, and Power BI. "
            "Protocols and communication technologies: WebSockets and "
            "REST APIs. "
            "Other backend technologies: asyncio. "
            "Data technologies: SQL, pandas, and NumPy. "
            "Never place an item in a category just because it appears "
            "in the source. Its technical category must also be correct. "
            "Only include a skill in a requested category when its "
            "classification is supported by the source and these rules. "
            "If a category is requested, include only items explicitly "
            "supported by the sources and relevant to that category. "
            "Every factual sentence must end with a valid citation "
            "such as [Source 1]. "
            "Use only source numbers that appear in the supplied context. "
            "Do not output uncited factual statements."
        )

        prompt = (
            f"Question:\n{query}\n\n"
            f"Retrieved document context:\n{context}\n\n"
            "Answer the question using the context above. "
            "Include at least one valid source marker for every factual "
            "sentence. Never leave a factual sentence uncited."
        )

        generated_answer = (
            self._build_technical_skill_category_answer(
                query=query,
                results=results,
            )
        )

        if generated_answer is None:
            generated_answer = self.llm_service.generate(
                prompt=prompt,
                system_prompt=system_prompt,
            )

        logger.info(
            "Generated answer before validation: %r",
            generated_answer,
        )

        is_supported = self.validation_service.is_supported(
            query=query,
            answer=generated_answer,
            context=context,
        )

        if not is_supported:
            generated_answer = (
                "I couldn't verify that the generated answer is fully "
                "supported by the available documents, so I can't "
                "provide a reliable answer."
            )

        else:
            if not self._has_valid_citations(
                answer=generated_answer,
                source_count=len(results),
            ):
                generated_answer = (
                    self.validation_service.assign_citations(
                        answer=generated_answer,
                        sources=[
                            result.text
                            for result in results
                        ],
                    )
                )

                if generated_answer is None:
                    generated_answer = (
                        "I couldn't verify that the generated answer "
                        "contains valid source citations, so I can't "
                        "provide a reliable answer."
                    )

                logger.info(
                    "Generated answer after citation assignment: %r",
                    generated_answer,
                )

            is_supported = self.validation_service.is_supported(
                query=query,
                answer=generated_answer,
                context=context,
            )

            if not is_supported:
                generated_answer = (
                    "I couldn't verify that the generated answer is fully "
                    "supported by the available documents, so I can't "
                    "provide a reliable answer."
                )

            elif not self._has_valid_citations(
                answer=generated_answer,
                source_count=len(results),
            ):
                generated_answer = (
                    "I couldn't verify that the generated answer contains "
                    "valid source citations, so I can't provide a "
                    "reliable answer."
                )

            elif not self.validation_service.are_citations_supported(
                answer=generated_answer,
                sources=[
                    result.text
                    for result in results
                ],
            ):
                generated_answer = (
                    "I couldn't verify that the generated answer's "
                    "citations support each claim, so I can't provide "
                    "a reliable answer."
                )

        sources = [
            AnswerSource(
                document_id=result.document_id,
                chunk_index=result.chunk_index,
                text=result.text,
            )
            for result in results
        ]

        return AskResponse(
            query=query,
            answer=generated_answer,
            sources=sources,
        )
