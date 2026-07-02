from pathlib import Path

import yaml

_banlist: list[str] = []


def _load() -> list[str]:
    global _banlist
    if _banlist:
        return _banlist
    path = Path(__file__).parent.parent / "config" / "banlist.yaml"
    with open(path) as f:
        data = yaml.safe_load(f)
    _banlist = [phrase.lower() for phrase in data.get("banned_phrases", [])]
    return _banlist


def check(text: str) -> list[str]:
    """Return all banned phrases found in the given text."""
    banlist = _load()
    text_lower = text.lower()
    return [phrase for phrase in banlist if phrase in text_lower]
