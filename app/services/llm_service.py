import httpx
import logging
import time

from app.core.config import settings
from app.core.exceptions import (
    LLMServiceError,
    LLMServiceTimeoutError,
)

logger = logging.getLogger(__name__)


class LLMService:
    def __init__(
        self,
        client: httpx.Client | None = None,
    ) -> None:
        self.base_url = settings.ollama_url
        self.model = settings.llm_model
        self._owns_client = client is None
        self.client = (
            client if client is not None else httpx.Client()
        )

    def close(self) -> None:
        if self._owns_client:
            self.client.close()

    def set_client(self, client: httpx.Client) -> None:
        if self._owns_client:
            self.client.close()

        self.client = client
        self._owns_client = False

    def generate(
        self,
        prompt: str,
        system_prompt: str = (
            "You are Nexora AI, a helpful knowledge assistant."
        ),
    ) -> str:

        started_at = time.perf_counter()

        try:
            response = self.client.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": [
                        {
                            "role": "system",
                            "content": system_prompt,
                        },
                        {
                            "role": "user",
                            "content": prompt,
                        },
                    ],
                    "stream": False,
                    "options": {
                        "temperature": 0,
                        "num_predict": 512,
                    },
                },
                timeout=settings.llm_timeout_seconds,
            )

            response.raise_for_status()

            data = response.json()
            answer = data["message"]["content"]

            if not isinstance(answer, str) or not answer.strip():
                raise LLMServiceError(
                    "LLM provider returned an empty or invalid answer."
                )

            logger.info(
                "Ollama generation completed: model=%s, duration=%.2fs, "
                "prompt_chars=%d, answer_chars=%d",
                self.model,
                time.perf_counter() - started_at,
                len(prompt),
                len(answer),
)

            return answer.strip()

        except httpx.TimeoutException as exc:
            logger.warning(
                "Ollama request timed out: model=%s, duration=%.2fs, "
                "timeout=%.1fs, prompt_chars=%d",
                self.model,
                time.perf_counter() - started_at,
                settings.llm_timeout_seconds,
                len(prompt),
            )

            raise LLMServiceTimeoutError(
                "LLM provider request timed out."
            ) from exc

        except httpx.RequestError as exc:
            raise LLMServiceError(
                "Unable to communicate with the LLM provider."
            ) from exc

        except httpx.HTTPStatusError as exc:
            raise LLMServiceError(
                "LLM provider returned an unsuccessful HTTP response."
            ) from exc

        except (
            ValueError,
            KeyError,
            TypeError,
        ) as exc:
            raise LLMServiceError(
                "LLM provider returned an invalid response."
            ) from exc
