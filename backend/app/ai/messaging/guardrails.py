"""Factuality guardrails (owner: M4). Reject claims not backed by stored verified facts."""
import re

from app.schemas.analysis import TalkingPoint

_NUM = re.compile(r"(?:₹|\$|rs\.?\s?)?\d[\d,.]*\s?(?:%|x|cr|crore|lakh|k|m|mn|bn|million|billion)?", re.IGNORECASE)


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower()).strip()


def validate_talking_points(points: list[TalkingPoint], facts: list[dict]) -> list[TalkingPoint]:
    corpus = {f.get("source_ref"): _norm(f.get("snippet", "")) for f in facts}
    return [p for p in points if p.source_ref in corpus and _norm(p.evidence_snippet) in corpus[p.source_ref]]


def check_message(body: str, facts: list[dict], cited_refs: list[str]) -> tuple[bool, list[str]]:
    """Return (passed, problems). Every number in the message must appear in a cited fact snippet."""
    problems: list[str] = []
    known_refs = {f.get("source_ref") for f in facts}
    for ref in cited_refs:
        if ref not in known_refs:
            problems.append(f"unknown source_ref: {ref}")
    cited_text = " ".join(_norm(f.get("snippet", "")) for f in facts if f.get("source_ref") in cited_refs)
    for m in _NUM.finditer(body):
        token = m.group(0).strip()
        if any(ch.isdigit() for ch in token) and _norm(token) not in cited_text:
            problems.append(f"unsupported figure: {token}")
    return (not problems, problems)
