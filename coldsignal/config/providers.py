from dataclasses import dataclass
from coldsignal.config.settings import settings


@dataclass
class ProviderConfig:
    name: str
    base_url: str
    api_key: str
    model: str
    privacy_safe: bool  # True = provider does not train on user data
    rpm_limit: int      # free-tier requests per minute
    rpd_limit: int      # free-tier requests per day


def get_all_providers() -> dict[str, "ProviderConfig"]:
    """
    Returns all configured provider definitions.

    Cloud providers (groq, gemini, cerebras, openrouter) route through the
    LiteLLM proxy at settings.litellm_proxy_url using the master key.

    Local providers (ollama, lmstudio) call their own endpoints directly.
    """
    proxy_url = f"{settings.litellm_proxy_url}/v1"
    proxy_key = settings.litellm_master_key

    return {
        "groq": ProviderConfig(
            name="groq",
            base_url=proxy_url,
            api_key=proxy_key,
            model=settings.groq_model,
            privacy_safe=True,
            rpm_limit=30,
            rpd_limit=1000,
        ),
        "gemini": ProviderConfig(
            name="gemini",
            base_url=proxy_url,
            api_key=proxy_key,
            model=settings.gemini_model,
            privacy_safe=False,
            rpm_limit=15,
            rpd_limit=1500,
        ),
        "cerebras": ProviderConfig(
            name="cerebras",
            base_url=proxy_url,
            api_key=proxy_key,
            model=settings.cerebras_model,
            privacy_safe=True,
            rpm_limit=30,
            rpd_limit=14400,
        ),
        "openrouter": ProviderConfig(
            name="openrouter",
            base_url=proxy_url,
            api_key=proxy_key,
            model=settings.openrouter_model,
            privacy_safe=False,
            rpm_limit=20,
            rpd_limit=50,
        ),
        # Local providers — call directly, no proxy needed
        "ollama": ProviderConfig(
            name="ollama",
            base_url=f"{settings.ollama_base_url}/v1",
            api_key="ollama",
            model=settings.ollama_model,
            privacy_safe=True,
            rpm_limit=9999,
            rpd_limit=999999,
        ),
        "lmstudio": ProviderConfig(
            name="lmstudio",
            base_url=settings.lmstudio_base_url,
            api_key="lm-studio",
            model=settings.lmstudio_model,
            privacy_safe=True,
            rpm_limit=9999,
            rpd_limit=999999,
        ),
    }
