import ipaddress
import math
import re
from typing import Literal
from urllib.parse import urlparse

from limits.util import parse_many
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Nexora AI"
    app_version: str = "0.1.0"
    allowed_hosts: list[str] = ["localhost", "127.0.0.1", "pratik"]
    environment: Literal["development", "testing","staging", "production"] = "development"
    reranking_min_score: float = 0.0
    ask_rate_limit: str = "10/minute"
    search_rate_limit: str = "20/minute"
    upload_rate_limit: str = "5/minute"
    jwt_secret_key: str
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = 30

    database_url: str

    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "nexora_documents"

    ollama_url: str = "http://localhost:11434"
    llm_model: str = "qwen2.5:1.5b"
    llm_timeout_seconds: float = 120.0

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret_key(cls, value: str, info) -> str:
        if len(value) < 32:
            raise ValueError(
                "JWT secret key must be at least 32 characters long."
            )

        if info.data.get("environment") == "production":
            placeholders = {
                "your-secret-key-change-me-123456",
                "change-me",
                "secret",
                "your-secret-key",
            }

            if value.lower() in placeholders:
                raise ValueError(
                    "Production JWT secret cannot be a placeholder."
                )

            if len(value) < 43:
                raise ValueError(
                    "Production JWT secret must be at least 43 characters long."
                )

        return value

    @field_validator("qdrant_url")
    @classmethod
    def validate_qdrant_url(cls, value: str, info) -> str:
        if info.data.get("environment") == "production":
            parsed_url = urlparse(value)

            if parsed_url.scheme.lower() not in {"http", "https"}:
                raise ValueError(
                    "Production Qdrant URL must use HTTP or HTTPS."
                )

            if parsed_url.username or parsed_url.password:
                raise ValueError(
                    "Production Qdrant URL cannot contain credentials."
                )

            if parsed_url.query or parsed_url.fragment:
                raise ValueError(
                    "Production Qdrant URL cannot contain query strings or fragments."
                )

            try:
                parsed_url.port
            except ValueError as exc:
                raise ValueError(
                    "Production Qdrant URL must use a valid port."
                ) from exc

            hostname = parsed_url.hostname

            if not hostname:
                raise ValueError(
                    "Production Qdrant URL must include a hostname."
                )

            normalized_hostname = hostname.rstrip(".").lower()

            try:
                address = ipaddress.ip_address(normalized_hostname)
            except ValueError:
                address = None

            if normalized_hostname == "localhost" or (
                address is not None and address.is_loopback
            ):
                raise ValueError(
                    "Production Qdrant URL cannot use localhost."
                )

            if address is None:
                try:
                    ascii_hostname = (
                        normalized_hostname.encode("idna").decode("ascii")
                    )
                except UnicodeError as exc:
                    raise ValueError(
                        "Production Qdrant URL must use a valid hostname."
                    ) from exc

                if (
                    len(ascii_hostname) > 253
                    or any(
                        not re.fullmatch(
                            r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",
                            label,
                        )
                        for label in ascii_hostname.split(".")
                    )
                ):
                    raise ValueError(
                        "Production Qdrant URL must use a valid hostname."
                    )

        return value

    @field_validator("ollama_url")
    @classmethod
    def validate_ollama_url(cls, value: str, info) -> str:
        if info.data.get("environment") == "production":
            parsed_url = urlparse(value)

            if parsed_url.scheme.lower() not in {"http", "https"}:
                raise ValueError(
                    "Production Ollama URL must use HTTP or HTTPS."
                )

            if parsed_url.username or parsed_url.password:
                raise ValueError(
                    "Production Ollama URL cannot contain credentials."
                )

            if parsed_url.query or parsed_url.fragment:
                raise ValueError(
                    "Production Ollama URL cannot contain query strings or fragments."
                )

            try:
                parsed_url.port
            except ValueError as exc:
                raise ValueError(
                    "Production Ollama URL must use a valid port."
                ) from exc

            hostname = parsed_url.hostname

            if not hostname:
                raise ValueError(
                    "Production Ollama URL must include a hostname."
                )

            normalized_hostname = hostname.rstrip(".").lower()

            try:
                address = ipaddress.ip_address(normalized_hostname)
            except ValueError:
                address = None

            if normalized_hostname == "localhost" or (
                address is not None and address.is_loopback
            ):
                raise ValueError(
                    "Production Ollama URL cannot use localhost."
                )

            if address is None:
                try:
                    ascii_hostname = (
                        normalized_hostname.encode("idna").decode("ascii")
                    )
                except UnicodeError as exc:
                    raise ValueError(
                        "Production Ollama URL must use a valid hostname."
                    ) from exc

                if (
                    len(ascii_hostname) > 253
                    or any(
                        not re.fullmatch(
                            r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",
                            label,
                        )
                        for label in ascii_hostname.split(".")
                    )
                ):
                    raise ValueError(
                        "Production Ollama URL must use a valid hostname."
                    )

        return value

    @field_validator("access_token_expire_minutes")
    @classmethod
    def validate_access_token_expire_minutes(cls, value: int) -> int:
        if value <= 0:
            raise ValueError(
                "Access token expiration must be greater than zero."
            )

        return value

    @field_validator("reranking_min_score")
    @classmethod
    def validate_reranking_min_score(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError(
                "Reranking minimum score must be a finite number."
            )

        return value

    @field_validator("llm_timeout_seconds")
    @classmethod
    def validate_llm_timeout_seconds(cls, value: float) -> float:
        if not math.isfinite(value) or value <= 0:
            raise ValueError(
                "LLM timeout must be a finite number greater than zero."
            )

        return value

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator(
        "ask_rate_limit",
        "search_rate_limit",
        "upload_rate_limit",
    )
    @classmethod
    def validate_rate_limits(cls, value: str) -> str:
        try:
            parse_many(value)
        except ValueError as exc:
            raise ValueError(
                f"Invalid rate limit configuration: {value}"
            ) from exc

        return value


settings = Settings()