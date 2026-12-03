from app.ai.messaging.guardrails import check_message, validate_talking_points
from app.schemas.analysis import TalkingPoint

FACTS = [{"fact": "Raised seed", "snippet": "raised a ₹5 crore seed round in 2024", "source_ref": "src-1"}]


def test_unsupported_number_rejected():
    ok, problems = check_message("Congrats on your 10x growth!", FACTS, ["src-1"])
    assert not ok and any("10x" in p for p in problems)


def test_supported_number_passes():
    ok, _ = check_message("Congrats on the seed round in 2024!", FACTS, ["src-1"])
    assert ok


def test_talking_point_needs_verbatim_evidence():
    good = TalkingPoint(text="t", evidence_snippet="₹5 crore seed round", source_ref="src-1")
    bad = TalkingPoint(text="t", evidence_snippet="Series A", source_ref="src-1")
    assert validate_talking_points([good, bad], FACTS) == [good]
