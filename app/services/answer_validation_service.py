import logging
import re

import httpx

from app.schemas import answer
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)


class AnswerValidationService:
    def __init__(
        self,
        client: httpx.Client | None = None,
    ) -> None:
        self.llm_service = LLMService(client)

    def _has_unsupported_named_entities(
        self,
        answer: str,
        context: str,
    ) -> bool:
        pattern = (
            r"\b(?:Amazon\s+)?"
            r"[A-Z][a-zA-Z0-9]*(?:[-.][A-Za-z0-9]+)*\b"
        )

        answer_entities = {
            match.group(0).casefold()
            for match in re.finditer(pattern, answer)
        }
        context_entities = {
            match.group(0).casefold()
            for match in re.finditer(pattern, context)
        }

        ignored_entities = {
            "the",
            "a",
            "an",
            "your",
            "this",
            "these",
            "those",
            "programming",
            "languages",
            "technologies",
            "frameworks",
            "source",
        }

        answer_entities -= ignored_entities
        context_entities -= ignored_entities

        unsupported_entities = answer_entities - context_entities

        logger.info(
            "Unsupported named entities detected: %s",
            sorted(unsupported_entities),
        )

        return not answer_entities.issubset(context_entities)

    @staticmethod
    def _extract_cited_claims(
        answer: str,
        sources: list[str],
    ) -> list[tuple[str, list[str]]] | None:
        claims = []

        sentences = re.split(
            r"(?<=[.!?])\s+(?!\[Source\b)|"
            r"(?<=\])\s+(?=[A-Za-z])|"
            r"(?=\n-\s)",
            answer.strip(),
        )
        for sentence in sentences:
            if not sentence.strip():
                continue

            citations = re.findall(
                r"\[Source\b([^\]]*)(\]|$)",
                sentence,
            )

            if not citations:
                return None

            if any(
                not closing_bracket
                or not citation.strip().isdigit()
                for citation, closing_bracket in citations
            ):
                return None

            source_numbers = [
                int(citation.strip())
                for citation, _ in citations
            ]

            if any(
                number < 1 or number > len(sources)
                for number in source_numbers
            ):
                return None

            claim = re.sub(
                r"\s*\[Source\b[^\]]*\]",
                "",
                sentence,
            ).strip()

            if not claim:
                return None

            cited_sources = [
                sources[number - 1]
                for number in source_numbers
            ]

            claims.append((claim, cited_sources))

        return claims or None

    def are_citations_supported(
        self,
        answer: str,
        sources: list[str],
    ) -> bool:
        claims = self._extract_cited_claims(
            answer=answer,
            sources=sources,
        )

        if not claims:
            logger.warning(
                "Citation verification failed: no valid claims extracted."
            )   
            return False

        logger.info(
            "Citation verification started: claims=%d",
            len(claims),
        )

        system_prompt = (
            "You are a strict claim-level citation verifier. "
            "Verify whether the provided evidence supports "
            "the specific claim.\n"
            "Rules:\n"
            "1. Use only the supplied cited evidence.\n"
            "2. Do not use outside knowledge or assumptions.\n"
            "3. Verify every factual detail in the claim.\n"
            "4. Check named services, models, dates, numbers, "
            "and project associations carefully.\n"
            "5. If the evidence is insufficient or ambiguous, "
            "return UNSUPPORTED.\n"
            "Reply with exactly one word: SUPPORTED or UNSUPPORTED."
        )

        for index, (claim, cited_sources) in enumerate(
            claims,
            start=1,
        ):
            evidence = "\n\n".join(cited_sources)

            prompt = (
                f"Claim:\n{claim}\n\n"
                f"Cited evidence:\n{evidence}\n\n"
                "Does this evidence explicitly support the claim?"
            )

            try:
                verdict = self.llm_service.generate(
                    prompt=prompt,
                    system_prompt=system_prompt,
                )
            except Exception as exc:
                logger.warning(
                    "Citation verification LLM error: claim=%d, error_type=%s",
                    index,
                    type(exc).__name__,
                )
                return False

            is_supported = verdict.strip().upper() == "SUPPORTED"

            logger.info(
                "Citation verification result: claim=%d, supported=%s",
                index,
                is_supported,
            )

            if not is_supported:
                return False

        logger.info("Citation verification passed.")
        return True

    def _has_misclassified_technical_skills(
        self,
        query: str,
        answer: str,
        context: str,
    ) -> bool:
        if not re.search(
            r"\b(programming languages?|backend frameworks?|AI technologies)\b",
            query,
            re.IGNORECASE,
        ):
            return False

        invalid_by_category = {
            "programming languages": {
                "rag",
                "fastapi",
                "flask",
                "websockets",
                "docker",
                "pytest",
                "gunicorn",
                "scikit-learn",
                "tensorflow",
                "keras",
                "jupyter",
                "github",
                "power bi",
                "pandas",
                "numpy",
                "chromadb",
                "hugging face",
            },
            "backend frameworks": {
                "websockets",
                "docker",
                "pytest",
                "gunicorn",
                "github actions",
                "ci/cd",
                "rest apis",
                "asyncio",
            },
            "AI technologies": {
                "python",
                "java",
                "c++",
                "fastapi",
                "flask",
                "websockets",
                "docker",
                "pytest",
                "gunicorn",
                "github actions",
                "rest apis",
                "asyncio",
                "sql",
                "pandas",
                "numpy",
                "power bi",
            },
        }

        for category, invalid_skills in invalid_by_category.items():
            match = re.search(
                rf"\b{category}\b",
                answer,
                re.IGNORECASE,
            )

            if not match:
                continue

            section = answer[match.end():]

            next_category = re.search(
                r"\b(?:programming languages?|"
                r"backend frameworks?|AI technologies)\b",
                section,
                re.IGNORECASE,
            )

            if next_category:
                section = section[:next_category.start()]

            for skill in invalid_skills:
                if re.search(
                    rf"(?<!\w){re.escape(skill)}(?!\w)",
                    section,
                    re.IGNORECASE,
                ):
                    logger.warning(
                        "Misclassified technical skill: %s "
                        "under %s",
                        skill,
                        category,
                    )
                    return True

        return False
    def is_supported(
        self,
        query: str,
        answer: str,
        context: str,
    ) -> bool:
        logger.info("Validation started: checking named entities")

        if self._has_unsupported_named_entities(
            answer=answer,
            context=context,
        ):
            return False

        logger.info("Named entity validation passed")

        if self._has_unrelated_project_claim(
            answer=answer,
            context=context,
        ):
            return False

        logger.info("Checking technical skill categories")

        if self._has_misclassified_technical_skills(
            query=query,
            answer=answer,
            context=context,
        ):
            return False

        logger.info("Technical skill category validation passed")

        logger.info(
            "Project claim validation passed; calling LLM verifier"
        )

        system_prompt = (
            "You are a strict factual claim verifier. "
            "Your job is to detect unsupported information.\n"
            "Follow these rules carefully:\n"
            "1. Verify EVERY factual claim in the answer.\n"
            "2. The context is the ONLY source of truth.\n"
            "3. If the answer adds even ONE factual detail "
            "not supported by the context, return UNSUPPORTED.\n"
            "4. A fact about a different project does not "
            "support a claim about the project being asked about.\n"
            "5. Check which project, system, or component each "
            "service and model belongs to. A name appearing "
            "somewhere in the context is NOT sufficient evidence.\n"
            "6. Do not combine facts from separate projects "
            "to construct an answer about one project.\n"
            "7. Do not assume that a claim is true because it "
            "sounds plausible or is technically common.\n"
            "8. If the context is insufficient or ambiguous, "
            "return UNSUPPORTED.\n"
            "9. Return SUPPORTED only when every factual claim "
            "is explicitly supported and correctly associated "
            "with the project in the question.\n"
            "Reply with exactly one word: SUPPORTED or UNSUPPORTED."
        )

        prompt = (
            f"Question:\n{query}\n\n"
            f"Evidence context:\n{context}\n\n"
            f"Answer to verify:\n{answer}\n\n"
            "Does the evidence support every factual claim in "
            "the answer, including each named service, model, "
            "date, and project association?"
        )

        try:
            verdict = self.llm_service.generate(
                prompt=prompt,
                system_prompt=system_prompt,
            )
            logger.info("LLM verification verdict: %r", verdict)
        except Exception:
            logger.exception("Error occurred while verifying answer")
            return False

        return verdict.strip().upper() == "SUPPORTED"

    def _has_unrelated_project_claim(
        self,
        answer: str,
        context: str,
    ) -> bool:
        separate_project_pattern = (
            r"(?i)\b(?:a separate project|another project|"
            r"a different project)\b[^.]*\."
        )

        unrelated_sentences = re.findall(
            separate_project_pattern,
            context,
        )

        return any(
            any(
                entity.casefold() in sentence.casefold()
                for entity in re.findall(
                    r"\bAmazon\s+[A-Z][A-Za-z0-9]*\b",
                    answer,
                )
            )
            for sentence in unrelated_sentences
        )


    def assign_citations(
        self,
        answer: str,
        sources: list[str],
    ) -> str | None:
        lines = answer.splitlines()
        cited_lines = []

        for line in lines:
            stripped_line = line.strip()

            if not stripped_line:
                cited_lines.append(line)
                continue

            if stripped_line.endswith(":"):
                cited_lines.append(line)
                continue

            sentences = re.split(
                r"(?<=[.!?])\s+",
                stripped_line,
            )

            cited_sentences = []

            for sentence in sentences:
                sentence = sentence.strip()

                if not sentence:
                    continue

                supported_sources = []

                for index, source in enumerate(sources, start=1):
                    candidate = f"{sentence} [Source {index}]"

                    if self.are_citations_supported(
                        answer=candidate,
                        sources=[source],
                    ):
                        supported_sources.append(index)

                if not supported_sources:
                    return None

                citation_text = " ".join(
                    f"[Source {index}]"
                    for index in supported_sources
                )

                cited_sentences.append(
                    f"{sentence} {citation_text}"
                )

            leading_whitespace = line[
                :len(line) - len(line.lstrip())
            ]

            cited_lines.append(
                leading_whitespace
                + " ".join(cited_sentences)
            )

        return "\n".join(cited_lines)