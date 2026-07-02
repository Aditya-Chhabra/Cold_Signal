import logging
from urllib.parse import urljoin, urlparse

from coldsignal.config.settings import settings
from coldsignal.scrape import cache as scrape_cache

logger = logging.getLogger(__name__)

# Known subpage paths per page type, tried in order until one succeeds
_SUBPAGE_PATHS = {
    "pricing": ["/pricing", "/plans"],
    "careers": ["/careers", "/jobs"],
    "about": ["/about", "/about-us"],
}


def _base_url(url: str) -> str:
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}"


def _to_markdown(result) -> str:
    """Safely extract markdown string from a Crawl4AI result object."""
    md = result.markdown
    if isinstance(md, str):
        return md
    # Newer Crawl4AI returns a MarkdownGenerationResult object
    return getattr(md, "fit_markdown", None) or getattr(md, "raw_markdown", None) or str(md)


async def scrape(url: str) -> str:
    """
    Scrape a company URL and return combined markdown from all collected pages.
    Results are cached per URL so re-runs cost nothing.
    """
    cached = scrape_cache.get(url)
    if cached:
        logger.info("scrape_cache_hit url=%s", url)
        return cached

    try:
        from crawl4ai import AsyncWebCrawler
    except ImportError:
        raise ImportError(
            "crawl4ai not installed. Run: pip install crawl4ai && crawl4ai-setup"
        )

    pages_config = settings.get_scrape_pages()
    base = _base_url(url)

    # Build list of URLs to crawl: homepage first, then subpages
    urls_to_crawl = [url]
    for page_type in pages_config:
        if page_type == "homepage":
            continue
        for path in _SUBPAGE_PATHS.get(page_type, []):
            urls_to_crawl.append(urljoin(base, path))

    collected = []
    async with AsyncWebCrawler(verbose=False) as crawler:
        for page_url in urls_to_crawl:
            try:
                result = await crawler.arun(
                    url=page_url,
                    bypass_cache=True,
                    page_timeout=settings.scrape_timeout_seconds * 1000,
                )
                if result.success:
                    md = _to_markdown(result).strip()
                    if md:
                        collected.append(f"## Source: {page_url}\n\n{md}")
                        logger.info("scraped page_url=%s chars=%d", page_url, len(md))
            except Exception as e:
                logger.warning("scrape_page_failed url=%s error=%s", page_url, e)

    if not collected:
        raise ValueError(f"Could not scrape any content from {url}")

    combined = "\n\n---\n\n".join(collected)
    scrape_cache.set(url, combined)
    return combined
