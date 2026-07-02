from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # LLM selection
    llm_provider: str = "groq"
    llm_failover_order: str = "groq,gemini,cerebras,openrouter"

    # Load balancing: when true, sorts providers by most remaining daily budget first
    llm_load_balance: bool = False

    # Per-task model overrides — LiteLLM model name format (provider/model-name)
    # signal task → bigger model for accuracy
    # email task  → faster model for speed
    llm_signal_model: str = "groq/llama-3.3-70b-versatile"
    llm_email_model: str = "groq/llama-3.1-8b-instant"

    # LiteLLM Proxy — all cloud providers route through this
    litellm_proxy_url: str = "http://localhost:4000"
    litellm_master_key: str = "sk-coldsignal"

    # Groq
    groq_api_key: str = ""
    groq_model: str = "groq/llama-3.3-70b-versatile"

    # Gemini
    gemini_api_key: str = ""
    gemini_model: str = "gemini/gemini-2.0-flash"

    # Cerebras
    cerebras_api_key: str = ""
    cerebras_model: str = "cerebras/llama3.3-70b"

    # OpenRouter
    openrouter_api_key: str = ""
    openrouter_model: str = "openrouter/meta-llama/llama-3.3-70b-instruct:free"

    # Ollama (local — calls directly, not through proxy)
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "ollama/llama3.2"

    # LM Studio (local — calls directly, not through proxy)
    lmstudio_base_url: str = "http://localhost:1234/v1"
    lmstudio_model: str = "openai/local-model"

    # Privacy: only use providers that don't train on data
    privacy_mode: bool = False

    # Cache
    cache_enabled: bool = True
    cache_ttl_hours: int = 168

    # Scraper
    scrape_timeout_seconds: int = 30
    scrape_pages: str = "homepage,pricing,careers"

    # Sender identity — used to personalise the outbound email
    sender_name: str = "Alex"
    sender_role: str = "Founder"
    sender_offer: str = "We help B2B companies generate more pipeline with AI-powered outreach"

    # Redis (optional)
    redis_url: str = ""

    def get_failover_order(self) -> list[str]:
        return [p.strip() for p in self.llm_failover_order.split(",") if p.strip()]

    def get_scrape_pages(self) -> list[str]:
        return [p.strip() for p in self.scrape_pages.split(",") if p.strip()]

    def get_task_model(self, task: str) -> str:
        """Return the model name override for a given task, or empty string for default."""
        if task == "signal":
            return self.llm_signal_model
        if task == "email":
            return self.llm_email_model
        return ""


settings = Settings()
