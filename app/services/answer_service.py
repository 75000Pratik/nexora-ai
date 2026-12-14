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

        generated_answer = self.llm_service.generate(
            prompt=prompt,
            system_prompt=system_prompt,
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
                original_answer = generated_answer

                citation_repair_prompt = (
                    "Add valid source citations to the answer below. "
                    "Use the retrieved context to identify which source "
                    "supports each factual sentence. "
                    "Preserve every original word and sentence exactly. "
                    "Only append citations in the format [Source N]. "
                    "Do not rewrite, summarize, reorder, add, or remove "
                    "any claims. "
                    "Use only source numbers present in the context. "
                    "If a claim cannot be matched to a source, do not "
                    "invent a citation.\n\n"
                    f"Original answer:\n{original_answer}\n\n"
                    f"Retrieved context:\n{context}"
                )

                generated_answer = self.llm_service.generate(
                    prompt=citation_repair_prompt,
                    system_prompt=(
                        "You are a citation formatting assistant. "
                        "Your only task is to append accurate source "
                        "citations to existing factual sentences. "
                        "Do not change the original answer's wording "
                        "or claims."
                    ),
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
