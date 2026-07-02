from unittest.mock import AsyncMock, patch

import pytest

from coldsignal.signal.schemas import Signal
from coldsignal.signal.validator import validate


@pytest.mark.asyncio
async def test_extract_returns_signal_on_valid_json():
    from coldsignal.signal import extractor

    mock_json = (
        '{"fact": "They are hiring 5 engineers", '
        '"source_quote": "Join our engineering team", '
        '"confidence": 0.9, "recency_hint": "recent"}'
    )

    with patch("coldsignal.signal.extractor.llm_router.complete", new_callable=AsyncMock, return_value=mock_json):
        result = await extractor.extract("https://example.com", "Join our engineering team, 5 openings")

    assert result.signal is not None
    assert result.signal.fact == "They are hiring 5 engineers"
    assert result.signal.confidence == 0.9


@pytest.mark.asyncio
async def test_extract_returns_none_when_llm_says_null():
    from coldsignal.signal import extractor

    with patch("coldsignal.signal.extractor.llm_router.complete", new_callable=AsyncMock, return_value="null"):
        result = await extractor.extract("https://example.com", "Welcome to our company website")

    assert result.signal is None
    assert result.error is None


@pytest.mark.asyncio
async def test_extract_handles_json_wrapped_in_code_fence():
    from coldsignal.signal import extractor

    mock_response = (
        "```json\n"
        '{"fact": "Launched Pro tier", "source_quote": "introducing Pro", "confidence": 0.8, "recency_hint": "recent"}\n'
        "```"
    )

    with patch("coldsignal.signal.extractor.llm_router.complete", new_callable=AsyncMock, return_value=mock_response):
        result = await extractor.extract("https://example.com", "We are introducing Pro pricing")

    assert result.signal is not None
    assert result.signal.fact == "Launched Pro tier"


def test_validator_passes_when_quote_is_in_content():
    signal = Signal(fact="Hiring engineers", source_quote="Join our engineering team today", confidence=0.9, recency_hint="recent")
    is_valid, _ = validate(signal, "Come and join our engineering team today!")
    assert is_valid


def test_validator_fails_when_quote_not_in_content():
    signal = Signal(fact="Launched a product", source_quote="Completely fabricated quote xyz", confidence=0.9, recency_hint="recent")
    is_valid, _ = validate(signal, "Welcome to our homepage")
    assert not is_valid


def test_validator_fails_on_low_confidence():
    signal = Signal(fact="Some fact", source_quote="Totally missing from markdown", confidence=0.3, recency_hint="unknown")
    is_valid, _ = validate(signal, "Unrelated content")
    assert not is_valid
