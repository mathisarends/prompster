from pathlib import Path

import pytest
from pydantic import ValidationError
from structlog.testing import capture_logs

from backend.features.llm.domain import LLMProvider
from backend.features.llm.infrastructure.registry_loader import (
    load_llm_registry,
)

_ALL_PROVIDERS = frozenset(LLMProvider)
_CODEX_ONLY = frozenset({LLMProvider.CODEX})

_CONFIG = """
version: 2
default: fast
models:
  provider-fast:
    input_token_limit: 100000
    temperature: true
    reasoning_effort:
      supported: [low, medium, high]
      default: medium
  provider-smart:
    input_token_limit: 200000
    temperature: false
    reasoning_effort:
      supported: []
offerings:
  - id: smart
    model: provider-smart
    provider: openai
    label: Smart
    profile: Intelligent
    enabled: false
  - id: fast-codex
    model: provider-fast
    provider: codex
    label: Fast (Codex)
    profile: Schnell
  - id: fast
    model: provider-fast
    provider: openai
    label: Fast
    profile: Schnell
""".strip()


def _write_config(path: Path, config: str = _CONFIG) -> Path:
    path.write_text(config, encoding="utf-8")
    return path


class TestLLMConfiguration:
    def test_lists_enabled_offerings_in_file_order(self, tmp_path: Path) -> None:
        registry = load_llm_registry(
            _write_config(tmp_path / "models.yml"),
            providers_with_credentials=_ALL_PROVIDERS,
        )

        assert [model.id for model in registry.available_models] == [
            "fast-codex",
            "fast",
        ]
        assert registry.default_model.id == "fast"

    def test_offerings_of_one_model_share_its_facts(self, tmp_path: Path) -> None:
        registry = load_llm_registry(
            _write_config(tmp_path / "models.yml"),
            providers_with_credentials=_ALL_PROVIDERS,
        )

        openai, codex = registry.get("fast"), registry.get("fast-codex")

        assert (openai.provider, codex.provider) == (
            LLMProvider.OPENAI,
            LLMProvider.CODEX,
        )
        assert openai.provider_model == codex.provider_model == "provider-fast"
        assert openai.input_token_limit == codex.input_token_limit == 100_000
        assert openai.capabilities == codex.capabilities
        assert openai.capabilities.temperature is True
        assert openai.defaults.reasoning_effort == "medium"

    def test_rejects_a_disabled_default(self, tmp_path: Path) -> None:
        path = _write_config(
            tmp_path / "models.yml", _CONFIG.replace("default: fast", "default: smart")
        )

        with pytest.raises(ValidationError, match="must be enabled"):
            load_llm_registry(path, providers_with_credentials=_ALL_PROVIDERS)

    def test_rejects_an_offering_of_an_unknown_model(self, tmp_path: Path) -> None:
        path = _write_config(
            tmp_path / "models.yml",
            _CONFIG.replace("model: provider-smart", "model: provider-missing"),
        )

        with pytest.raises(ValidationError, match="unknown model 'provider-missing'"):
            load_llm_registry(path, providers_with_credentials=_ALL_PROVIDERS)

    def test_rejects_a_model_without_an_input_token_limit(self, tmp_path: Path) -> None:
        path = _write_config(
            tmp_path / "models.yml",
            _CONFIG.replace("    input_token_limit: 100000\n", ""),
        )

        with pytest.raises(ValidationError, match="input_token_limit"):
            load_llm_registry(path, providers_with_credentials=_ALL_PROVIDERS)

    def test_rejects_an_unsupported_default_reasoning_effort(
        self, tmp_path: Path
    ) -> None:
        path = _write_config(
            tmp_path / "models.yml",
            _CONFIG.replace("supported: [low, medium, high]", "supported: [low]"),
        )

        with pytest.raises(ValidationError, match="is not supported"):
            load_llm_registry(path, providers_with_credentials=_ALL_PROVIDERS)

    def test_rejects_a_misspelled_key(self, tmp_path: Path) -> None:
        path = _write_config(
            tmp_path / "models.yml", _CONFIG.replace("enabled: false", "enabeld: false")
        )

        with pytest.raises(ValidationError, match="enabeld"):
            load_llm_registry(path, providers_with_credentials=_ALL_PROVIDERS)

    def test_rejects_an_unknown_model_id(self, tmp_path: Path) -> None:
        registry = load_llm_registry(
            _write_config(tmp_path / "models.yml"),
            providers_with_credentials=_ALL_PROVIDERS,
        )

        with pytest.raises(ValueError, match="Unsupported LLM model"):
            registry.get("missing")


class TestProviderCredentials:
    def test_hides_models_of_a_provider_without_credentials(
        self, tmp_path: Path
    ) -> None:
        path = _write_config(
            tmp_path / "models.yml",
            _CONFIG.replace("default: fast", "default: fast-codex"),
        )

        with capture_logs() as logs:
            registry = load_llm_registry(path, providers_with_credentials=_CODEX_ONLY)

        assert [model.id for model in registry.available_models] == ["fast-codex"]
        with pytest.raises(ValueError, match="Unsupported LLM model"):
            registry.get("fast")
        assert [log["models"] for log in logs] == [["fast"]]

    def test_rejects_a_default_whose_provider_has_no_credentials(
        self, tmp_path: Path
    ) -> None:
        path = _write_config(tmp_path / "models.yml")

        with pytest.raises(ValueError, match="'fast' needs provider 'openai'"):
            load_llm_registry(path, providers_with_credentials=_CODEX_ONLY)
