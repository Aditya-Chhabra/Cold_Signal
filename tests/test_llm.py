import diskcache
import pytest

from coldsignal.llm import cache as llm_cache


@pytest.mark.asyncio
async def test_cache_stores_and_retrieves(tmp_path, monkeypatch):
    monkeypatch.setattr(llm_cache, "_cache", diskcache.Cache(tmp_path / "llm"))

    messages = [{"role": "user", "content": "hello"}]
    llm_cache.set("test-model", messages, "hello from cache")

    result = llm_cache.get("test-model", messages)
    assert result == "hello from cache"


@pytest.mark.asyncio
async def test_cache_miss_returns_none(tmp_path, monkeypatch):
    monkeypatch.setattr(llm_cache, "_cache", diskcache.Cache(tmp_path / "llm"))

    messages = [{"role": "user", "content": "unseen message"}]
    result = llm_cache.get("test-model", messages)
    assert result is None


@pytest.mark.asyncio
async def test_cache_disabled_always_returns_none(tmp_path, monkeypatch):
    monkeypatch.setattr(llm_cache, "_cache", diskcache.Cache(tmp_path / "llm"))

    from coldsignal.config import settings as settings_module

    monkeypatch.setattr(settings_module.settings, "cache_enabled", False)

    messages = [{"role": "user", "content": "hello"}]
    llm_cache.set("test-model", messages, "should not be stored")
    result = llm_cache.get("test-model", messages)
    assert result is None


@pytest.mark.asyncio
async def test_router_raises_when_no_providers_configured(monkeypatch):
    from coldsignal.llm import router

    monkeypatch.setattr(router, "_get_active_providers", lambda: [])

    with pytest.raises(RuntimeError, match="No LLM providers configured"):
        await router.complete([{"role": "user", "content": "hello"}])
