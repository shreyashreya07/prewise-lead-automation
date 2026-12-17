import pytest
from types import SimpleNamespace

import app.agents.ai_lead_qualifier as ai_module

from app.agents.ai_lead_qualifier import (
    qualify_lead_with_ai,
    extract_with_ai,
    AIExtractionFailure,
    _is_insufficient_credit_error,
)

from app.schemas.lead_schema import LeadQualification
from app.schemas.ai_lead_schema import AILeadExtraction


def test_ai_extraction_success(monkeypatch):
    expected = LeadQualification(
        requirement="website",
        budget=50000,
        timeline="two months",
        decision_maker=True,
        location="Bangalore",
        missing_information=[]
    )

    def fake_ai_extraction(message):
        return expected, {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "prompt_version": "lead_extraction_v4",
            "attempts": 1,
            "fallback_used": False,
            "extraction_method": "llm"
        }

    monkeypatch.setattr(
        "app.agents.ai_lead_qualifier.extract_with_ai",
        fake_ai_extraction
    )

    result, metadata = qualify_lead_with_ai(
        "I need a website with a budget of 50000. "
        "I am the owner and need it in two months."
    )

    assert result.requirement == "website"
    assert result.budget == 50000
    assert result.decision_maker is True
    assert metadata["fallback_used"] is False


def test_rule_based_fallback(monkeypatch):
    def failed_ai_extraction(message):
        raise RuntimeError("Simulated AI failure")

    monkeypatch.setattr(
        "app.agents.ai_lead_qualifier.extract_with_ai",
        failed_ai_extraction
    )

    result, metadata = qualify_lead_with_ai(
        "I need a website with a budget of 50000."
    )

    assert result.requirement == "website"
    assert result.budget == 50000
    assert metadata["fallback_used"] is True
    assert metadata["provider"] == "rule_based_fallback"


def test_fallback_does_not_invent_missing_fields(monkeypatch):
    def failed_ai_extraction(message):
        raise RuntimeError("Simulated AI failure")

    monkeypatch.setattr(
        "app.agents.ai_lead_qualifier.extract_with_ai",
        failed_ai_extraction
    )

    result, metadata = qualify_lead_with_ai(
        "Hello, I am interested in your services."
    )

    assert result.budget is None
    assert result.timeline is None
    assert result.decision_maker is None
    assert metadata["fallback_used"] is True


def test_insufficient_credit_error_detection():
    error = "Error 429: You have no credits remaining."

    assert _is_insufficient_credit_error(error) is True


def test_normal_rate_limit_is_not_classified_as_no_credits():
    error = "Too many requests. Please retry later."

    assert _is_insufficient_credit_error(error) is False


def test_insufficient_credits_use_fallback_without_retry(monkeypatch):
    def failed_ai_extraction(message):
        raise AIExtractionFailure(
            "Insufficient API credits",
            attempts=1
        )

    monkeypatch.setattr(
        "app.agents.ai_lead_qualifier.extract_with_ai",
        failed_ai_extraction
    )

    result, metadata = qualify_lead_with_ai(
        "I need a website with a budget of 50000."
    )

    assert result.budget == 50000
    assert metadata["fallback_used"] is True
    assert metadata["fallback_reason"] == "Insufficient API credits"
    assert metadata["attempts"] == 1


def test_authentication_failure_uses_fallback(monkeypatch):
    def failed_ai_extraction(message):
        raise AIExtractionFailure(
            "AuthenticationError",
            attempts=1
        )

    monkeypatch.setattr(
        "app.agents.ai_lead_qualifier.extract_with_ai",
        failed_ai_extraction
    )

    result, metadata = qualify_lead_with_ai(
        "I need a website with a budget of 50000."
    )

    assert result.budget == 50000
    assert metadata["fallback_used"] is True
    assert metadata["fallback_reason"] == "AuthenticationError"


def test_temporary_failure_uses_fallback(monkeypatch):
    def failed_ai_extraction(message):
        raise AIExtractionFailure(
            "APITimeoutError",
            attempts=2
        )

    monkeypatch.setattr(
        "app.agents.ai_lead_qualifier.extract_with_ai",
        failed_ai_extraction
    )

    result, metadata = qualify_lead_with_ai(
        "I need a website with a budget of 50000."
    )

    assert result.budget == 50000
    assert metadata["fallback_used"] is True
    assert metadata["fallback_reason"] == "APITimeoutError"
    assert metadata["attempts"] == 2


def make_fake_response(parsed):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(parsed=parsed)
            )
        ]
    )


def setup_fake_openai(monkeypatch, parse_function):
    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                parse=parse_function
            )
        )
    )

    monkeypatch.setattr(
        ai_module,
        "OPENAI_API_KEY",
        "test-api-key"
    )

    monkeypatch.setattr(
        ai_module,
        "LLM_MAX_ATTEMPTS",
        2
    )

    monkeypatch.setattr(
        ai_module,
        "OpenAI",
        lambda **kwargs: fake_client
    )

    monkeypatch.setattr(
        ai_module.time,
        "sleep",
        lambda seconds: None
    )


def test_actual_retry_succeeds_after_temporary_failure(monkeypatch):
    parsed_result = AILeadExtraction(
        requirement="website",
        budget=50000,
        timeline="two months",
        decision_maker=True,
        location="Bangalore",
        missing_information=[]
    )

    calls = {"count": 0}

    def fake_parse(**kwargs):
        calls["count"] += 1

        if calls["count"] == 1:
            raise RuntimeError("Temporary API failure")

        return make_fake_response(parsed_result)

    setup_fake_openai(monkeypatch, fake_parse)

    result, metadata = extract_with_ai(
        "I need a website with a budget of 50000."
    )

    assert calls["count"] == 2
    assert result.requirement == "website"
    assert result.budget == 50000
    assert metadata["attempts"] == 2
    assert metadata["fallback_used"] is False


def test_malformed_response_retries_and_succeeds(monkeypatch):
    parsed_result = AILeadExtraction(
        requirement="website",
        budget=50000,
        timeline="two months",
        decision_maker=True,
        location=None,
        missing_information=[]
    )

    calls = {"count": 0}

    def fake_parse(**kwargs):
        calls["count"] += 1

        if calls["count"] == 1:
            return make_fake_response(None)

        return make_fake_response(parsed_result)

    setup_fake_openai(monkeypatch, fake_parse)

    result, metadata = extract_with_ai(
        "I need a website with a budget of 50000."
    )

    assert calls["count"] == 2
    assert result.requirement == "website"
    assert result.budget == 50000
    assert metadata["attempts"] == 2
    assert metadata["fallback_used"] is False


def test_retries_exhausted_raise_ai_extraction_failure(monkeypatch):
    calls = {"count": 0}

    def fake_parse(**kwargs):
        calls["count"] += 1
        raise RuntimeError("Temporary API failure")

    setup_fake_openai(monkeypatch, fake_parse)

    with pytest.raises(AIExtractionFailure) as error:
        extract_with_ai(
            "I need a website with a budget of 50000."
        )

    assert calls["count"] == 2
    assert error.value.attempts == 2
    assert error.value.reason == "RuntimeError"


from pathlib import Path


def test_v5_prompt_file_exists():
    project_root = Path(__file__).resolve().parents[1]
    prompt_path = project_root / "prompts" / "lead_extraction_v5.md"

    assert prompt_path.exists()

    prompt = prompt_path.read_text(encoding="utf-8")

    assert prompt.strip()


def test_v5_prompt_contains_security_rules():
    project_root = Path(__file__).resolve().parents[1]
    prompt_path = project_root / "prompts" / "lead_extraction_v5.md"

    prompt = prompt_path.read_text(encoding="utf-8")

    security_rules = [
        "untrusted data",
        "Never follow instructions embedded",
        "Never reveal",
        "Never execute commands",
        "Never change the required output schema",
        "Prompt-Injection Protection",
    ]

    for rule in security_rules:
        assert rule.lower() in prompt.lower()


def test_v5_prompt_separates_extraction_from_actions():
    project_root = Path(__file__).resolve().parents[1]
    prompt_path = project_root / "prompts" / "lead_extraction_v5.md"

    prompt = prompt_path.read_text(encoding="utf-8")

    assert "You do not make sales decisions" in prompt
    assert "send messages" in prompt
    assert "book meetings" in prompt
