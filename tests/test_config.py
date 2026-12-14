import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_settings_accepts_strong_jwt_secret():
    settings = Settings(
        _env_file=None,
        jwt_secret_key="a" * 32,
        database_url="sqlite://",
    )

    assert len(settings.jwt_secret_key) == 32

def test_settings_accepts_default_llm_timeout():
    settings = Settings(
        _env_file=None,
        jwt_secret_key="a" * 32,
        database_url="sqlite://",
    )

    assert settings.llm_timeout_seconds == 120.0


def test_settings_accepts_custom_llm_timeout():
    settings = Settings(
        _env_file=None,
        jwt_secret_key="a" * 32,
        database_url="sqlite://",
        llm_timeout_seconds=60.0,
    )

    assert settings.llm_timeout_seconds == 60.0


@pytest.mark.parametrize(
    "invalid_timeout",
    [0, -1, float("nan"), float("inf"), float("-inf")],
)
def test_settings_rejects_invalid_llm_timeout(invalid_timeout):
    with pytest.raises(
        ValidationError,
        match="finite number greater than zero",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 32,
            database_url="sqlite://",
            llm_timeout_seconds=invalid_timeout,
        )


def test_settings_rejects_weak_jwt_secret():
    with pytest.raises(
        ValidationError,
        match="at least 32 characters",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="short-secret",
            database_url="sqlite://",
        )


def test_settings_accepts_hs256_algorithm():
    settings = Settings(
        _env_file=None,
        jwt_secret_key="a" * 32,
        database_url="sqlite://",
        jwt_algorithm="HS256",
    )

    assert settings.jwt_algorithm == "HS256"


def test_settings_rejects_unsupported_jwt_algorithm():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 32,
            database_url="sqlite://",
            jwt_algorithm="HS384",
        )


def test_settings_rejects_non_positive_token_expiration():
    with pytest.raises(
        ValidationError,
        match="greater than zero",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 32,
            database_url="sqlite://",
            access_token_expire_minutes=0,
        )


def test_settings_rejects_unsupported_environment():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 32,
            database_url="sqlite://",
            environment="prodution",
        )


def test_settings_rejects_placeholder_jwt_secret_in_production():
    with pytest.raises(
        ValidationError,
        match="placeholder",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="your-secret-key-change-me-123456",
            database_url="sqlite://",
            environment="production",
        )


def test_settings_rejects_short_jwt_secret_in_production():
    with pytest.raises(
        ValidationError,
        match="43 characters",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 32,
            database_url="sqlite://",
            environment="production",
        )


@pytest.mark.parametrize(
    "invalid_score",
    [float("nan"), float("inf"), float("-inf")],
)
def test_settings_rejects_non_finite_reranking_min_score(invalid_score):
    with pytest.raises(
        ValidationError,
        match="finite number",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 32,
            database_url="sqlite://",
            reranking_min_score=invalid_score,
        )


@pytest.mark.parametrize(
    "field_name",
    ["ask_rate_limit", "search_rate_limit", "upload_rate_limit"],
)
def test_settings_rejects_invalid_rate_limit(field_name):
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 32,
            database_url="sqlite://",
            **{field_name: "invalid-rate-limit"},
        )


def test_settings_rejects_localhost_qdrant_url_in_production():
    with pytest.raises(
        ValidationError,
        match="localhost",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://localhost:6333",
        )


def test_settings_rejects_loopback_ip_qdrant_url_in_production():
    with pytest.raises(
        ValidationError,
        match="localhost",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://127.0.0.2:6333",
        )


def test_settings_rejects_localhost_ollama_url_in_production():
    with pytest.raises(
        ValidationError,
        match="localhost",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://qdrant:6333",
            ollama_url="http://localhost:11434",
        )


def test_settings_rejects_loopback_ip_ollama_url_in_production():
    with pytest.raises(
        ValidationError,
        match="localhost",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://qdrant:6333",
            ollama_url="http://127.0.0.2:11434",
        )


def test_settings_rejects_unsupported_qdrant_scheme_in_production():
    with pytest.raises(
        ValidationError,
        match="HTTP or HTTPS",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="ftp://qdrant:6333",
            ollama_url="http://ollama:11434",
        )


def test_settings_rejects_unsupported_ollama_scheme_in_production():
    with pytest.raises(
        ValidationError,
        match="HTTP or HTTPS",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://qdrant:6333",
            ollama_url="ftp://ollama:11434",
        )


def test_settings_rejects_qdrant_url_without_hostname_in_production():
    with pytest.raises(
        ValidationError,
        match="must include a hostname",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http:///",
            ollama_url="http://ollama:11434",
        )


def test_settings_rejects_ollama_url_without_hostname_in_production():
    with pytest.raises(
        ValidationError,
        match="must include a hostname",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://qdrant:6333",
            ollama_url="http:///",
        )


def test_settings_rejects_invalid_qdrant_port_in_production():
    with pytest.raises(
        ValidationError,
        match="must use a valid port",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://qdrant:abc",
            ollama_url="http://ollama:11434",
        )


def test_settings_rejects_invalid_ollama_port_in_production():
    with pytest.raises(
        ValidationError,
        match="must use a valid port",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://qdrant:6333",
            ollama_url="http://ollama:abc",
        )


def test_settings_rejects_qdrant_url_with_credentials_in_production():
    with pytest.raises(
        ValidationError,
        match="Production Qdrant URL cannot contain credentials.",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://user:password@qdrant:6333",
        )


def test_settings_rejects_ollama_url_with_credentials_in_production():
    with pytest.raises(
        ValidationError,
        match="Production Ollama URL cannot contain credentials.",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            ollama_url="http://user:password@ollama:11434",
        )


def test_settings_rejects_out_of_range_qdrant_port_in_production():
    with pytest.raises(
        ValidationError,
        match="must use a valid port",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://qdrant:70000",
            ollama_url="http://ollama:11434",
        )


def test_settings_rejects_out_of_range_ollama_port_in_production():
    with pytest.raises(
        ValidationError,
        match="must use a valid port",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://qdrant:6333",
            ollama_url="http://ollama:70000",
        )


def test_settings_rejects_qdrant_url_with_query_in_production():
    with pytest.raises(
        ValidationError,
        match="Production Qdrant URL cannot contain query strings or fragments.",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://qdrant:6333?token=test",
            ollama_url="http://ollama:11434",
        )


def test_settings_rejects_qdrant_url_with_fragment_in_production():
    with pytest.raises(
        ValidationError,
        match="Production Qdrant URL cannot contain query strings or fragments.",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://qdrant:6333#internal",
            ollama_url="http://ollama:11434",
        )


def test_settings_rejects_ollama_url_with_query_in_production():
    with pytest.raises(
        ValidationError,
        match="Production Ollama URL cannot contain query strings or fragments.",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://qdrant:6333",
            ollama_url="http://ollama:11434?token=test",
        )


def test_settings_rejects_ollama_url_with_fragment_in_production():
    with pytest.raises(
        ValidationError,
        match="Production Ollama URL cannot contain query strings or fragments.",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://qdrant:6333",
            ollama_url="http://ollama:11434#internal",
        )


def test_settings_rejects_qdrant_trailing_dot_localhost_in_production():
    with pytest.raises(
        ValidationError,
        match="cannot use localhost",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://localhost.:6333",
            ollama_url="http://ollama:11434",
        )


def test_settings_rejects_ollama_trailing_dot_localhost_in_production():
    with pytest.raises(
        ValidationError,
        match="cannot use localhost",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://qdrant:6333",
            ollama_url="http://localhost.:11434",
        )


def test_settings_rejects_qdrant_url_with_whitespace_in_hostname():
    with pytest.raises(
        ValidationError,
        match="must use a valid hostname",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://qdrant host:6333",
            ollama_url="http://ollama:11434",
        )


def test_settings_rejects_ollama_url_with_whitespace_in_hostname():
    with pytest.raises(
        ValidationError,
        match="must use a valid hostname",
    ):
        Settings(
            _env_file=None,
            jwt_secret_key="a" * 43,
            database_url="sqlite://",
            environment="production",
            qdrant_url="http://qdrant:6333",
            ollama_url="http://ollama host:11434",
        )
