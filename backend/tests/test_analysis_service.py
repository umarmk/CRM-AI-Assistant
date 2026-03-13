from __future__ import annotations

from backend.core.config import Settings
from backend.services.analysis import HeuristicAnalysisProvider, OpenAIAnalysisProvider


def test_openai_request_options_for_gpt5_ignore_temperature_and_keep_reasoning() -> None:
    settings = Settings(
        app_env="test",
        openai_api_key="test-key",
        openai_model="gpt-5-mini-2025-08-07",
        openai_timeout_seconds=12,
        openai_extraction_temperature=0.4,
        openai_extraction_reasoning_effort="medium",
    )
    provider = OpenAIAnalysisProvider(settings, fallback=HeuristicAnalysisProvider())

    options = provider._build_request_options(
        max_output_tokens=settings.openai_extraction_max_output_tokens,
        temperature=settings.openai_extraction_temperature,
        reasoning_effort=settings.openai_extraction_reasoning_effort,
    )

    assert options["max_completion_tokens"] == settings.openai_extraction_max_output_tokens
    assert options["timeout"] == 12
    assert options["reasoning_effort"] == "medium"
    assert "temperature" not in options


def test_openai_request_options_for_non_gpt5_allow_temperature() -> None:
    settings = Settings(
        app_env="test",
        openai_api_key="test-key",
        openai_model="gpt-4.1-mini",
        openai_timeout_seconds=18,
        openai_artifact_temperature=0.2,
        openai_artifact_reasoning_effort="low",
    )
    provider = OpenAIAnalysisProvider(settings, fallback=HeuristicAnalysisProvider())

    options = provider._build_request_options(
        max_output_tokens=settings.openai_artifact_max_output_tokens,
        temperature=settings.openai_artifact_temperature,
        reasoning_effort=settings.openai_artifact_reasoning_effort,
    )

    assert options["max_completion_tokens"] == settings.openai_artifact_max_output_tokens
    assert options["timeout"] == 18
    assert options["temperature"] == 0.2
    assert "reasoning_effort" not in options
