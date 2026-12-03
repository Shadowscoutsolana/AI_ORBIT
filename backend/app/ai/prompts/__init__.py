"""Versioned prompts. Any change requires peer review (plan §7) and a version bump."""
from pathlib import Path

_DIR = Path(__file__).parent


def load(name: str, version: str) -> str:
    return (_DIR / f"{name}_{version}.md").read_text(encoding="utf-8")
