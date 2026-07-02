import logging

from coldsignal.llm import router as llm_router
from coldsignal.signal.schemas import Signal
from coldsignal.writer import filter as email_filter

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are an expert cold email writer. Write concise, human, outbound cold emails from a real person.

The hook you receive may be a recent event (hiring, launch, expansion) OR a specific detail about the company's niche, problem, or product. Either way, use it to make the email feel genuinely personal.

Output the email in EXACTLY this format (preserve blank lines between sections):

Subject: <subject line — specific, curiosity-driven, max 8 words>

Hi [First Name],

<Hook — 1-2 sentences. Reference the specific detail about their company naturally. If it's a recent event, acknowledge it. If it's a product or niche insight, show you understand their world. Never sound like you scraped a website.>

<Value — 1-2 sentences. Introduce what the sender does and tie it directly to the hook. Be specific about the outcome, not the process.>

<CTA — One clear, low-friction ask. e.g. "Would you be open to a 15-minute call this week?" or "Want me to send over a quick breakdown?">

Best,
{sender_name}
{sender_role}

Rules:
- Use [First Name] as the greeting placeholder — never fill it in
- Sign off with the sender's real name and role as shown above
- Sound like a human writing a personal email, not a template
- Keep the total email under 120 words
- Never use: "hope this finds you well", "touching base", "synergy", "leverage", "game-changing", "circle back", "just wanted to", "I came across your website"
"""


async def compose(
    signal: Signal,
    company_name: str,
    sender_name: str = "Alex",
    sender_role: str = "Founder",
    sender_offer: str = "",
    max_retries: int = 2,
) -> dict:
    """
    Compose a cold email from a signal.
    Retries up to max_retries times if banned phrases are detected.
    Returns {"subject": str, "body": str, "violations": list}.
    """
    subject = ""
    body = ""
    violations: list[str] = []

    system_prompt = _SYSTEM_PROMPT.format(sender_name=sender_name, sender_role=sender_role)

    for attempt in range(max_retries + 1):
        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    f"Company: {company_name}\n"
                    f"Signal: {signal.fact}\n"
                    f"Supporting context: {signal.source_quote}\n"
                    f"Sender offer: {sender_offer}"
                ),
            },
        ]

        raw = await llm_router.complete(messages, task="email", temperature=0.7)
        subject, body = _parse_email(raw)

        violations = email_filter.check(body)
        if not violations:
            return {"subject": subject, "body": body, "violations": []}

        logger.warning(
            "banned_phrases attempt=%d violations=%s", attempt + 1, violations
        )

    logger.error("email_still_has_violations after %d attempts violations=%s", max_retries + 1, violations)
    return {"subject": subject, "body": body, "violations": violations}


def _parse_email(raw: str) -> tuple[str, str]:
    """Split raw LLM output into (subject, body), preserving email formatting."""
    lines = raw.strip().split("\n")
    subject = ""
    body_start = -1

    for i, line in enumerate(lines):
        if line.strip().lower().startswith("subject:"):
            subject = line.strip().split(":", 1)[1].strip()
            body_start = i + 1
            break

    if body_start == -1:
        return subject, raw.strip()

    body = "\n".join(lines[body_start:]).strip()
    return subject, body
