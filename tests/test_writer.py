from unittest.mock import AsyncMock, patch

import pytest

from coldsignal.signal.schemas import Signal
from coldsignal.writer.filter import check


def test_filter_catches_banned_phrases():
    result = check("I hope this email finds you well and we can touch base soon.")
    assert len(result) > 0


def test_filter_passes_clean_email():
    result = check(
        "Saw you're scaling your engineering team. "
        "We help companies like yours hire faster. "
        "Worth a quick chat?"
    )
    assert result == []


def test_filter_is_case_insensitive():
    result = check("Hope This Finds You Well — let's touch base!")
    assert len(result) > 0


@pytest.mark.asyncio
async def test_composer_returns_subject_and_body():
    from coldsignal.writer import composer

    mock_response = (
        "Subject: Quick thought on your hiring push\n\n"
        "Saw you're looking for senior engineers right now. "
        "We help teams cut interview-to-offer time by 40%. "
        "Worth a 15-min call?"
    )

    signal = Signal(
        fact="They are hiring 5 senior engineers",
        source_quote="Join our engineering team",
        confidence=0.9,
        recency_hint="recent",
    )

    with patch("coldsignal.writer.composer.llm_router.complete", new_callable=AsyncMock, return_value=mock_response):
        result = await composer.compose(signal, "Acme Corp")

    assert result["subject"] == "Quick thought on your hiring push"
    assert "senior engineers" in result["body"]
    assert result["violations"] == []


@pytest.mark.asyncio
async def test_composer_retries_on_banned_phrase():
    from coldsignal.writer import composer

    bad_response = "Subject: Touching base\n\nHope this finds you well. Just touching base. Let's synergize!"
    clean_response = "Subject: Your hiring push\n\nSaw you're hiring engineers. We help teams ramp new hires faster. Worth a chat?"

    responses = [bad_response, clean_response]
    call_count = {"n": 0}

    async def mock_complete(messages, temperature=0.3):
        response = responses[min(call_count["n"], len(responses) - 1)]
        call_count["n"] += 1
        return response

    signal = Signal(fact="Hiring engineers", source_quote="Join our team", confidence=0.9, recency_hint="recent")

    with patch("coldsignal.writer.composer.llm_router.complete", side_effect=mock_complete):
        result = await composer.compose(signal, "Acme", max_retries=2)

    assert result["violations"] == []
    assert "hiring engineers" in result["body"].lower()
