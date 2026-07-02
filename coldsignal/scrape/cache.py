from pathlib import Path

import diskcache

from coldsignal.config.settings import settings

_cache_dir = Path.home() / ".cache" / "coldsignal" / "scrape"
_cache = diskcache.Cache(_cache_dir)


def get(url: str) -> str | None:
    if not settings.cache_enabled:
        return None
    return _cache.get(url)


def set(url: str, markdown: str) -> None:
    if not settings.cache_enabled:
        return
    ttl = settings.cache_ttl_hours * 3600
    _cache.set(url, markdown, expire=ttl)
