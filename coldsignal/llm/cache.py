import hashlib
import json
from pathlib import Path

import diskcache

from coldsignal.config.settings import settings

_cache_dir = Path.home() / ".cache" / "coldsignal" / "llm"
_cache = diskcache.Cache(_cache_dir)


def _key(model: str, messages: list[dict]) -> str:
    raw = json.dumps({"model": model, "messages": messages}, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


def get(model: str, messages: list[dict]) -> str | None:
    if not settings.cache_enabled:
        return None
    return _cache.get(_key(model, messages))


def set(model: str, messages: list[dict], response: str) -> None:
    if not settings.cache_enabled:
        return
    ttl = settings.cache_ttl_hours * 3600
    _cache.set(_key(model, messages), response, expire=ttl)
