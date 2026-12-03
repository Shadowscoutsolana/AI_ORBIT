# Belvo AI Orbit

AI-powered founder discovery and LinkedIn outreach platform (internal R&D, Belvo Ventures Group).
Initial market: startup founders across India.

**V1 outcome:** a team member can import/add a founder → review an evidence-grounded AI prospect summary →
generate a personalized LinkedIn message → approve it → dispatch via a fast human-assisted (or authorized) send → activity is logged.

## Repository layout

| Path | Owner (plan §2) | Purpose |
|---|---|---|
| `docs/` | M1 Project Lead | Product definition, decision log, data-source inventory, dedup rules, LinkedIn feasibility, API contracts |
| `backend/app/api`, `models`, `schemas`, `services`, `db`, `core` | M2 Backend Lead | Core API, data store, auth/RBAC, campaigns, dispatch queue, audit, dedup & suppression enforcement |
| `backend/app/ai/analysis` | M3 AI Engineer A | Prospect analysis, relevance scoring, evaluation |
| `backend/app/ai/messaging`, `ai/replies` | M4 AI Engineer B | Message drafts/variants, factuality guardrails, follow-ups, reply classification |
| `frontend/` | M5 Frontend | Dashboard, founder view, campaign UI, Review & Dispatch queue, inbox shell |
| `backend/app/integrations`, `data/` | M6 Data & Integrations | Permitted sources, CSV import, entity resolution, LinkedIn feasibility |
| `evals/` | M3 + M4 | Gold-standard evaluation set of Indian founder profiles |

## Quick start

```bash
cp .env.example .env
docker compose up -d db

# backend
cd backend
python -m venv .venv && source .venv/Scripts/activate   # Windows Git Bash
pip install -e ".[dev]"
alembic upgrade head            # once migrations exist
uvicorn app.main:app --reload   # http://localhost:8000/docs
pytest

# frontend
cd ../frontend
npm install
npm run dev                     # http://localhost:5173
```

## Non-negotiable guardrails (plan §6)
- Every AI factual claim cites a stored source snippet, or it is rejected before review.
- Opt-out / suppression checked before every draft, dispatch, and follow-up.
- Every outreach action has a human approval state and an audit record.
- No automated LinkedIn sending unless official permission is confirmed — v1 baseline is human-assisted dispatch.
- Global kill switch halts all dispatch.

## Phases
1 Scope & Feasibility → 2 Thin E2E Prototype → 3 Core Platform → 4 Discovery & AI Quality →
5 Campaigns & Messaging → 6 Inbox & Follow-ups → 7 Quality, Pilot & Release. See `docs/roadmap.md`.
