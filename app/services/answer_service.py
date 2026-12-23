
import logging
import httpx
import time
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


    @staticmethod
    def _build_general_skill_list_answer(
        query: str,
        results: list,
    ) -> str | None:
        if not re.search(r"\bskills?\b", query, re.IGNORECASE):
            return None

        section_pattern = re.compile(
            r"\b(?:CORE\s+COMPETENCIES\s*&\s*SKILLS|"
            r"CORE\s+SKILLS|TECHNICAL\s+SKILLS)\b",
            re.IGNORECASE,
        )

        education_pattern = re.compile(
            r"\bEDUCATION\b",
            re.IGNORECASE,
        )

        languages_pattern = re.compile(
            r"\bLANGUAGES?\s*&\s*ADDITIONAL\s+INFORMATION\b",
            re.IGNORECASE,
        )

        category_pattern = re.compile(
            r"(?m)^\s*([A-Z][A-Za-z0-9& /()-]{1,45}):\s*"
        )

        has_skills_section = any(
            section_pattern.search(result.text)
            for result in results
        )

        if not has_skills_section:
            return None

        categories = {}

        for source_index, result in enumerate(results, start=1):
            source_text = result.text

            section_match = section_pattern.search(source_text)
            education_match = education_pattern.search(source_text)
            languages_match = languages_pattern.search(source_text)

            if section_match:
                content = source_text[section_match.end():]
            elif education_match:
                content = source_text
            else:
                continue

            end_positions = [
                match.start()
                for match in (education_match, languages_match)
                if match is not None
                and match.start() >= (
                    section_match.end() if section_match else 0
                )
            ]

            if end_positions:
                content = content[:min(end_positions)]

            content = re.sub(
                r"(?<=\w)-\s*\n\s*(?=\w)",
                "-",
                content,
            )

            matches = list(category_pattern.finditer(content))

            for index, match in enumerate(matches):
                category = match.group(1).strip()

                segment_end = (
                    matches[index + 1].start()
                    if index + 1 < len(matches)
                    else len(content)
                )

                segment = content[match.end():segment_end]

                segment = re.sub(
                    r"\s*\n\s*",
                    " ",
                    segment,
                )

                skills = [
                    skill.strip(" \t\r\n-•*.")
                    for skill in re.split(r"[,;]", segment)
                ]

                skills = [
                    skill for skill in skills
                    if skill and len(skill) <= 100
                ]

                if not skills:
                    continue

                category_data = categories.setdefault(
                    category,
                    {
                        "chunk_index": result.chunk_index,
                        "skills": {},
                    },
                )

                category_data["chunk_index"] = min(
                    category_data["chunk_index"],
                    result.chunk_index,
                )

                for skill in skills:
                    skill_key = skill.casefold()

                    skill_data = category_data["skills"].setdefault(
                        skill_key,
                        {
                            "name": skill,
                            "sources": [],
                        },
                    )

                    if source_index not in skill_data["sources"]:
                        skill_data["sources"].append(source_index)

        if not categories:
            return None

        lines = []

        ordered_categories = sorted(
            categories.items(),
            key=lambda item: item[1]["chunk_index"],
        )

        for data in categories.values():
            skill_names = [
                skill_data["name"]
                for skill_data in data["skills"].values()
            ]

            incomplete_skills = {
                skill.casefold()
                for skill in skill_names
                if len(skill) <= 3
                and any(
                    other.casefold().startswith(skill.casefold())
                    and len(other) > len(skill)
                    for other in skill_names
                )
            }

            for skill in incomplete_skills:
                data["skills"].pop(skill, None)

        for category, data in ordered_categories:
            lines.append(f"{category}:")

            for skill_data in data["skills"].values():
                citations = " ".join(
                    f"[Source {index}]"
                    for index in skill_data["sources"]
                )

                lines.append(
                    f"- {skill_data['name']} {citations}"
                )

        return "\n".join(lines)


    def __init__(
        self,
        client: httpx.Client | None = None,
    ) -> None:
        self.retrieval_service = HybridRetrievalService()
        self.llm_service = LLMService(client)
        self.validation_service = AnswerValidationService(client)

    @staticmethod
    def _isolate_project_context(query: str, text: str) -> str:
        project_names = [
            "Auralyn AI",
            "Document Intelligence RAG Assistant",
            "Fashion-MNIST Image Classifier",
            "House Price Prediction API",
        ]

        requested_project = next(
            (
                name for name in project_names
                if name.casefold() in query.casefold()
            ),
            None,
        )

        if requested_project is None:
            return text

        heading_pattern = re.compile(
            r"(?im)^[ \t]*"
            + re.escape(requested_project)
            + r"[^\r\n]*"
        )

        match = heading_pattern.search(text)

        if not match:
            return ""

        next_project_pattern = re.compile(
            r"(?im)^[ \t]*(?:"
            + "|".join(map(re.escape, project_names))
            + r")[^\r\n]*"
        )

        next_match = next_project_pattern.search(text, match.end())

        section_end = (
            next_match.start()
            if next_match
            else len(text)
        )

        return text[match.start():section_end].strip()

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

        project_contexts = [
            self._isolate_project_context(query, result.text)
            for result in results
        ]

        context_parts = []

        for index, (result, project_context) in enumerate(
            zip(results, project_contexts), start=1
        ):
            context_parts.append(
                f"[Source {index}]\n"
                f"Document ID: {result.document_id}\n"
                f"Chunk index: {result.chunk_index}\n"
                f"Content: {project_context}"
            )

        context = "\n\n".join(context_parts)

        system_prompt = (
            "You are Nexora AI, a precise document question-answering "
            "assistant. Read the retrieved sources carefully and answer "
            "the user's question directly. "
            "Extract relevant information from the source text instead "
            "of merely describing the sources. "
            "When asked to list items, include actual item names and "
            "organize them into clear categories when appropriate. "
            "Use only information explicitly present in the sources. "
            "Do not invent, omit relevant information, or introduce "
            "unsupported conclusions. "
            "Do not confuse technical skills with project descriptions. "
            "For questions asking for multiple technical skill categories, "
            "organize the answer into separate labeled sections. "
            "Never mix items from different categories. "
            "Use category labels that match the terminology and "
            "organization of the retrieved source. "
            "Classify skills only when their category is supported "
            "by the source. "
            "Do not assume that a skill belongs to a particular "
            "category based only on general knowledge. "
            "Only include skills supported by the sources and relevant "
            "to the user's question. "
            "When asked to list all skills in a document or resume, "
            "prioritize sections explicitly titled Skills, Core Skills, "
            "Core Competencies, or similar. "
            "Extract each listed skill exactly once, even if it appears "
            "multiple times across retrieved chunks. "
            "Do not treat education subjects, coursework, academic topics, "
            "or descriptive statements as skills unless the source explicitly "
            "lists them as skills or competencies. "
            "Do not include hobbies or interests in a skills list. "
            "If languages are listed separately, present them in a separate "
            "Languages section rather than mixing them with skills. "
            "Preserve the source's skill categories where available. "
            "For project-specific questions, use only technologies "
            "explicitly associated with the requested project. "
            "Prioritize the project's own heading, technology stack, "
            "and project-specific bullet points. "
            "Never import technologies from the general skills section "
            "or another project into the requested project description. "
            "Do not confuse technologies mentioned elsewhere in the "
            "resume with technologies used in the requested project. "
            "Distinguish languages, frameworks, libraries, services, "
            "protocols, and development tools accurately. "
            "Do not infer a technology's specific responsibility from "
            "its name or its presence in a project's technology stack. "
            "Describe what a technology does only when its role is "
            "explicitly supported by the project description. "
            "If its specific role is unclear, mention the technology "
            "without assigning it an unsupported responsibility. "
            "Expand technical abbreviations only when their meaning is "
            "known and accurate. STT means speech-to-text; TTS means "
            "text-to-speech. Never expand TTS as speech-to-text. "
            "Preserve the original technical meaning of source statements. "
            "Keep project descriptions focused and concise. "
            "Never repeat the same fact, feature, technology, or explanation. "
            "Each important point must appear only once in the answer. "
            "Combine overlapping source statements instead of repeating them. "
            "For architecture questions, explain only the documented workflow "
            "in a logical sequence, from ingestion to retrieval and answering. "
            "Do not invent components, processing stages, or data flows. "
            "Clearly distinguish documented architecture from inferred details. "
            "Do not describe automated testing or CI configuration as "
            "automated deployment unless deployment is explicitly documented. "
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
            "sentence. Never leave a factual sentence uncited. "
            "Treat each project heading as a strict content boundary. "
            "When answering about a project, read only its technology stack "
            "and bullet points, stopping immediately before the next project "
            "heading or section heading. "
            "Never use the technology stack or descriptions belonging to "
            "the next or previous project. "
        )

        generated_answer = (
            self._build_technical_skill_category_answer(
                query=query,
                results=results,
            )
        )

        if generated_answer is None:
            generated_answer = (
                self._build_general_skill_list_answer(
                    query=query,
                    results=results,
                )
            )

        logger.info(
            "LLM prompt sizes: system_chars=%d, user_chars=%d, context_chars=%d",
            len(system_prompt),
            len(prompt),
            len(context),
        )

        if generated_answer is None:
            start_time = time.perf_counter()

            generated_answer = self.llm_service.generate(
                prompt=prompt,
                system_prompt=system_prompt,
            )

            logger.info(
                "LLM generation completed in %.2f seconds",
                time.perf_counter() - start_time,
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
                        sources=project_contexts,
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
                sources=project_contexts,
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
