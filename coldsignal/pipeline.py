import logging
from urllib.parse import urlparse

from coldsignal.config.settings import settings
from coldsignal.scrape import crawler
from coldsignal.signal import extractor
from coldsignal.signal import validator as signal_validator
from coldsignal.writer import composer

logger = logging.getLogger(__name__)


def _guess_company_name(url: str) -> str:
    domain = urlparse(url).netloc.replace("www.", "")
    return domain.split(".")[0].capitalize()


async def run(url: str, company_name: str = "") -> dict:
    """
    Full pipeline: URL → scrape → signal → email.

    Returns a dict with keys:
        url, company_name, signal, subject, body, status, error
    """
    result = {
        "url": url,
        "company_name": company_name or _guess_company_name(url),
        "signal": None,
        "subject": None,
        "body": None,
        "status": "pending",
        "error": None,
    }

    # Step 1 — Scrape
    result["status"] = "scraping"
    try:
        markdown = await crawler.scrape(url)
    except Exception as e:
        logger.error("pipeline scrape_failed url=%s error=%s", url, e)
        result["status"] = "failed"
        result["error"] = f"Scrape failed: {e}"
        return result

    # Step 2 — Extract signal
    result["status"] = "extracting_signal"
    try:
        signal_result = await extractor.extract(url, markdown)
    except Exception as e:
        logger.error("pipeline signal_failed url=%s error=%s", url, e)
        result["status"] = "failed"
        result["error"] = f"Signal extraction failed: {e}"
        return result

    if signal_result.signal is None:
        result["status"] = "no_signal"
        result["error"] = signal_result.error or "No signal found in content"
        return result

    signal = signal_result.signal

    # Validate signal is grounded in scraped content
    is_valid, reason = signal_validator.validate(signal, markdown)
    if not is_valid:
        logger.warning("pipeline signal_not_grounded url=%s reason=%s", url, reason)

    result["signal"] = signal.fact

    # Step 3 — Write email
    result["status"] = "writing"
    try:
        email = await composer.compose(
            signal,
            result["company_name"],
            sender_name=settings.sender_name,
            sender_role=settings.sender_role,
            sender_offer=settings.sender_offer,
        )
        result["subject"] = email["subject"]
        result["body"] = email["body"]
        result["status"] = "done"
    except Exception as e:
        logger.error("pipeline write_failed url=%s error=%s", url, e)
        result["status"] = "failed"
        result["error"] = f"Email writing failed: {e}"

    return result
