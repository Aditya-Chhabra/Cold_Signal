import httpx
from coldsignal.config.providers import ProviderConfig


class LLMProvider:
    """
    Single provider that calls any OpenAI-compatible /chat/completions endpoint.
    Works with Groq, Gemini, Cerebras, OpenRouter, Ollama, and LM Studio.
    """

    def __init__(self, config: ProviderConfig):
        self.config = config

    async def complete(self, messages: list[dict], temperature: float = 0.3) -> str:
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.config.model,
            "messages": messages,
            "temperature": temperature,
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.config.base_url}/chat/completions",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
