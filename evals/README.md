# AI Evaluation Set — owners: M3 (analysis), M4 (messages)

Representative, approved Indian startup founder profiles with hand-verified facts.

Track per prompt version: factual accuracy, hallucination rate (unsupported claims), guardrail rejection rate,
errors, token usage. Results go in `results/<prompt_version>.json`.

- `gold_set.jsonl` — one record per founder: `{founder, company, facts[], expected_talking_points[], notes}`
- `run_eval.py` — TODO: runs analyzer + generator over the gold set and scores outputs
