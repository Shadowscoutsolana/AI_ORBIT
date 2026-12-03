"""Relevance scoring rubric (owner: M3). TODO: deterministic pre-score (sector, stage, location) blended with LLM score."""


def blend(rule_score: float, llm_score: float, w_rule: float = 0.4) -> float:
    return round(w_rule * rule_score + (1 - w_rule) * llm_score, 3)
