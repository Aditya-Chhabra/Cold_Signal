import argparse
import asyncio
import json
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


async def _run(url: str, company: str, demo: bool, as_json: bool) -> None:
    if demo:
        _print_demo(url, as_json)
        return

    from coldsignal.pipeline import run as pipeline_run

    result = await pipeline_run(url, company)

    if as_json:
        print(json.dumps(result, indent=2))
        return

    sep = "=" * 60
    print(f"\n{sep}")
    print(f"Company : {result['company_name']}")
    print(f"URL     : {result['url']}")
    print(f"Status  : {result['status']}")
    if result.get("signal"):
        print(f"\nSignal:\n  {result['signal']}")
    if result.get("subject"):
        print(f"\nSubject: {result['subject']}")
    if result.get("body"):
        print(f"\nEmail:\n{result['body']}")
    if result.get("error"):
        print(f"\nError: {result['error']}")
    print(f"{sep}\n")


def _print_demo(url: str, as_json: bool) -> None:
    """Load and display a cached demo response."""
    import json as _json
    from pathlib import Path

    demo_dir = Path(__file__).parent / "demo" / "cached_responses"
    safe_name = url.replace("https://", "").replace("http://", "").replace("/", "_").replace(".", "_")
    demo_file = demo_dir / f"{safe_name}.json"

    if not demo_file.exists():
        print(f"No demo cache for {url}. Run without --demo flag.")
        return

    data = _json.loads(demo_file.read_text())
    if as_json:
        print(_json.dumps(data, indent=2))
    else:
        sep = "=" * 60
        print(f"\n{sep}")
        print(f"[DEMO MODE] Company: {data.get('company_name')}")
        print(f"Signal : {data.get('signal')}")
        print(f"Subject: {data.get('subject')}")
        print(f"\nEmail:\n{data.get('body')}")
        print(f"{sep}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="ColdSignal — signal-based cold email generator")
    parser.add_argument("--url", required=True, help="Company website URL")
    parser.add_argument("--company", default="", help="Company name (guessed from URL if omitted)")
    parser.add_argument("--demo", action="store_true", help="Use cached demo response (offline)")
    parser.add_argument("--json", dest="as_json", action="store_true", help="Output as JSON")
    args = parser.parse_args()

    asyncio.run(_run(args.url, args.company, args.demo, args.as_json))


if __name__ == "__main__":
    main()
