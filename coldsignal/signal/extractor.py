import json
import logging
import re
from typing import Optional

from coldsignal.llm import router as llm_router
from coldsignal.signal.schemas import Signal, SignalResult

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are a business intelligence analyst finding cold outreach hooks from company websites.

Given scraped website content, extract ONE specific hook that makes a cold email feel personal and relevant.

Priority order — use the BEST one you find:
1. Recent event (hiring spike, product launch, new pricing, funding, expansion, waitlist launch)
2. Specific niche or target customer they serve (e.g. "serves independent VGT operators across the US")
3. A concrete problem they solve (e.g. "stops cabinet break-ins that cost operators $10k+ per incident")
4. A specific differentiator or feature (e.g. "only alarm with iButton operator authentication")
5. Their current growth stage (pre-launch, waitlist, just launched, scaling)

Rules:
1. The hook MUST come directly from the scraped content — do not invent facts
2. Be specific — name the niche, the number, the feature, the customer type
3. Avoid generic platitudes: "innovative", "growing", "passionate team", "customer-centric"
4. Always return a hook — never return null unless the page has zero meaningful content

Return ONLY valid JSON with no markdown or explanation:
{
  "fact": "one specific hook grounded in the page content",
  "source_quote": "exact or near-exact quote from the content supporting this",
  "confidence": 0.9,
  "recency_hint": "recent | evergreen"
}

Only return exactly null if the page is a login wall, error page, or has no readable content at all."""


async def extract(url: str, markdown: str) -> SignalResult:
    """Extract one verifiable signal from scraped markdown. Returns SignalResult."""
    messages = [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": f"Website content for {url}:\n\n{markdown[:8000]}"},
    ]

    try:
        raw = await llm_router.complete(messages, task="signal", temperature=0.1)
        raw = raw.strip()

        if not raw or raw.lower() == "null":
            return SignalResult(url=url)

        # Strip markdown code fences if the model wraps the JSON
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw.strip())

        data = json.loads(raw)
        if data is None:
            return SignalResult(url=url)

        return SignalResult(url=url, signal=Signal(**data))

    except json.JSONDecodeError as e:
        logger.warning("signal_json_error url=%s error=%s", url, e)
        return SignalResult(url=url, error=f"JSON parse error: {e}")
    except Exception as e:
        logger.error("signal_extract_failed url=%s error=%s", url, e)
        return SignalResult(url=url, error=str(e))
