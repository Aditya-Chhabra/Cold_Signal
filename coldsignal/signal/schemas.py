from typing import Optional

from pydantic import BaseModel


class Signal(BaseModel):
    fact: str           # One specific verifiable fact about the company
    source_quote: str   # Exact quote from scraped content that backs this fact
    confidence: float   # 0.0–1.0, how confident the LLM is in this signal
    recency_hint: str   # How recent this seems: "recent", "unknown", "2024", etc.


class SignalResult(BaseModel):
    url: str
    signal: Optional[Signal] = None
    error: Optional[str] = None
