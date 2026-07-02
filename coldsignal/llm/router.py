import logging
import time
from dataclasses import replace

import httpx

from coldsignal.config.providers import ProviderConfig, get_all_providers
from coldsignal.config.settings import settings
from coldsignal.llm import cache as llm_cache
from coldsignal.llm.providers.base import LLMProvider
from coldsignal.llm.tracker import RateLimitTracker

logger = logging.getLogger(__name__)

_LOCAL_PROVIDERS = {"ollama", "lmstudio"}

# Module-level singletons — persist for the process lifetime.
# Rate limit counts reset naturally as the sliding window expires.
_rate_tracker = RateLimitTracker()

# Status codes that mean "this provider is temporarily unavailable, try the next one"
_FAILOVER_STATUSES = {404, 429, 500, 502, 503}


def _get_active_providers(task: str = "default") -> list[ProviderConfig]:
    """
    Build the ordered list of providers to try for this request.

    Steps:
    1. Start from LLM_FAILOVER_ORDER in .env
    2. Drop providers with no API key
    3. Drop privacy-unsafe providers if PRIVACY_MODE=true
    4. Drop providers that have exhausted their rate limit budget
    5. If LLM_LOAD_BALANCE=true, sort by most remaining daily budget first
    6. Apply task-specific model override to the top provider
    """
    all_providers = get_all_providers()
    failover_order = settings.get_failover_order()

    if settings.privacy_mode:
        failover_order = [
            p for p in failover_order
            if all_providers.get(p) and all_providers[p].privacy_safe
        ]

    active = [
        all_providers[name]
        for name in failover_order
        if name in all_providers
        and (all_providers[name].api_key or name in _LOCAL_PROVIDERS)
        and _rate_tracker.can_use(all_providers[name].name, all_providers[name].rpm_limit, all_providers[name].rpd_limit)
    ]

    if settings.llm_load_balance and active:
        active.sort(
            key=lambda p: _rate_tracker.remaining_rpd(p.name, p.rpd_limit),
            reverse=True,
        )

    # Apply task model override to the top provider only.
    # Fallback providers keep their default models so they don't fail
    # on a model name they don't support.
    task_model = settings.get_task_model(task)
    if task_model and active:
        active[0] = replace(active[0], model=task_model)

    return active


async def complete(messages: list[dict], task: str = "default", temperature: float = 0.3) -> str:
    """
    Send messages to the best available LLM provider.

    - task: "signal" uses the big model, "email" uses the fast model, "default" uses
      each provider's configured model.
    - Checks disk cache before any network call.
    - Retries the next provider on rate limits or server errors.
    """
    active = _get_active_providers(task)

    if not active:
        raise RuntimeError(
            "No LLM providers available. Either no API keys are set in .env, "
            "all providers have exhausted their rate limit budget, "
            "or privacy mode filtered all options. "
            "Set at least one of: GROQ_API_KEY, GEMINI_API_KEY, CEREBRAS_API_KEY, "
            "OPENROUTER_API_KEY, or LLM_PROVIDER=ollama."
        )

    # Check cache for all active providers before any live request
    for config in active:
        cached = llm_cache.get(config.model, messages)
        if cached:
            logger.info("cache_hit provider=%s task=%s", config.name, task)
            return cached

    last_error: Exception | None = None
    for config in active:
        t0 = time.monotonic()
        try:
            provider = LLMProvider(config)
            response = await provider.complete(messages, temperature)
            latency_ms = (time.monotonic() - t0) * 1000

            _rate_tracker.record(config.name)
            llm_cache.set(config.model, messages, response)

            logger.info(
                "llm_success provider=%s task=%s model=%s latency_ms=%.0f rpd_remaining=%d",
                config.name,
                task,
                config.model,
                latency_ms,
                _rate_tracker.remaining_rpd(config.name, config.rpd_limit),
            )
            return response

        except httpx.HTTPStatusError as e:
            if e.response.status_code in _FAILOVER_STATUSES:
                if e.response.status_code == 429:
                    _rate_tracker.record(config.name)
                logger.warning(
                    "llm_failover provider=%s status=%d trying_next=True",
                    config.name,
                    e.response.status_code,
                )
                last_error = e
                continue
            raise

        except Exception as e:
            logger.warning("llm_failover provider=%s error=%s", config.name, e)
            last_error = e
            continue

    raise RuntimeError(f"All LLM providers failed. Last error: {last_error}")
