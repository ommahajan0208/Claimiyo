"""Unit tests for LLM provider routing."""
from app import langchain_utils as lu
from app.graph.nodes import output_validation_node as ovn


class DummyChatOpenAI:
    """Small stand-in to inspect ChatOpenAI kwargs in tests."""

    def __init__(self, **kwargs):
        self.kwargs = kwargs


class DummyChatOllama:
    """Small stand-in to inspect ChatOllama kwargs in tests."""

    def __init__(self, **kwargs):
        self.kwargs = kwargs


class DummyHuggingFaceLLM:
    """Small stand-in to avoid real HF client initialization in tests."""

    def __init__(self, **kwargs):
        self.kwargs = kwargs


def test_create_llm_ollama_route(monkeypatch):
    monkeypatch.setattr(lu, "ChatOllama", DummyChatOllama)
    monkeypatch.setattr(lu, "LLM_PROVIDER", "ollama")
    monkeypatch.setattr(lu, "OLLAMA_MODEL", "llama3:latest")
    monkeypatch.setattr(lu, "OLLAMA_BASE_URL", "http://localhost:11434")

    llm = lu.create_llm(provider="ollama")

    assert isinstance(llm, DummyChatOllama)
    assert llm.kwargs["model"] == "llama3:latest"
    assert llm.kwargs["base_url"] == "http://localhost:11434"


def test_create_llm_ollama_missing_dependency(monkeypatch):
    monkeypatch.setattr(lu, "ChatOllama", None)

    try:
        lu.create_llm(provider="ollama")
        assert False, "Expected ValueError when ChatOllama is unavailable"
    except ValueError as exc:
        assert "langchain-ollama" in str(exc)


def test_create_reviewer_llm_openrouter_key_precedence(monkeypatch):
    monkeypatch.setattr(lu, "ChatOpenAI", DummyChatOpenAI)
    monkeypatch.setattr(lu, "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    monkeypatch.setattr(lu, "OPENROUTER_API_KEY", "sk-or-default")
    monkeypatch.setattr(lu, "LLM_PROVIDER", "openrouter")

    llm = lu.create_reviewer_llm(
        model_name="openai/gpt-4o-mini",
        api_key="hf_test_key",
        fallback_api_key="sk-or-fallback",
        provider="openrouter",
    )

    assert isinstance(llm, DummyChatOpenAI)
    assert llm.kwargs["openai_api_key"] == "sk-or-fallback"


def test_create_reviewer_llm_hf_fallback(monkeypatch):
    monkeypatch.setattr(lu, "HuggingFaceLLM", DummyHuggingFaceLLM)
    monkeypatch.setattr(lu, "OPENROUTER_API_KEY", "")
    monkeypatch.setattr(lu, "HUGGINGFACE_API_KEY", "hf_default")
    monkeypatch.setattr(lu, "LLM_PROVIDER", "openrouter")

    llm = lu.create_reviewer_llm(
        model_name="meta-llama/Llama-3.1-8B-Instruct",
        api_key="hf_primary",
        fallback_api_key=None,
        provider="openrouter",
    )

    assert isinstance(llm, DummyHuggingFaceLLM)
    assert llm.kwargs["huggingface_api_token"] == "hf_primary"


def test_create_reviewer_llm_ollama_route(monkeypatch):
    monkeypatch.setattr(lu, "ChatOllama", DummyChatOllama)
    monkeypatch.setattr(lu, "OLLAMA_MODEL", "llama3:latest")
    monkeypatch.setattr(lu, "OLLAMA_BASE_URL", "http://localhost:11434")

    llm = lu.create_reviewer_llm(
        model_name="",
        api_key=None,
        fallback_api_key=None,
        provider="ollama",
    )

    assert isinstance(llm, DummyChatOllama)
    assert llm.kwargs["model"] == "llama3:latest"


def test_build_model_candidates_provider_safe_for_ollama(monkeypatch):
    monkeypatch.setattr(ovn, "LLM_PROVIDER", "ollama")
    monkeypatch.setattr(ovn, "OLLAMA_MODEL", "llama3:latest")

    candidates = ovn._build_model_candidates("llama3:latest")

    assert candidates == ("llama3:latest",)


def test_build_model_candidates_ollama_prioritizes_default(monkeypatch):
    monkeypatch.setattr(ovn, "LLM_PROVIDER", "ollama")
    monkeypatch.setattr(ovn, "OLLAMA_MODEL", "llama3:latest")

    candidates = ovn._build_model_candidates("meta-llama/Llama-3.1-70B-Instruct")

    assert candidates == ("llama3:latest", "meta-llama/Llama-3.1-70B-Instruct")


def test_should_retry_with_next_model_handles_ollama_404():
    error = "Ollama call failed with status code 404. Maybe your model is not found"
    assert ovn._should_retry_with_next_model(error) is True
