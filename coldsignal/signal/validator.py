from coldsignal.signal.schemas import Signal


def validate(signal: Signal, markdown: str) -> tuple[bool, str]:
    """
    Check that the signal's source_quote actually appears in the scraped markdown.
    Returns (is_valid, reason).
    """
    if not signal.source_quote:
        return False, "No source quote provided"

    md_lower = markdown.lower()
    quote_lower = signal.source_quote.lower()

    # Check first 60 chars of the quote appear in content
    fragment = quote_lower[:60]
    if fragment in md_lower:
        return True, "Source quote found in content"

    # Looser check: first 3 words of the quote appear together
    words = quote_lower.split()
    if len(words) >= 3 and " ".join(words[:3]) in md_lower:
        return True, "Partial quote found in content"

    if signal.confidence < 0.5:
        return False, "Low confidence signal"

    return False, "Source quote not found in scraped content"
