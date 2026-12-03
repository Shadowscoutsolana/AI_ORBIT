# Canonical Entity Resolution & Dedup Rules — owners: M1, M6 (enforced by M2)

## Founder
- `dedupe_key` = `li:<normalized linkedin slug>` when a LinkedIn URL exists
- else `nm:<normalized name>|<company canonical_domain>`
- Duplicate canonical LinkedIn slug → **blocked** (409)

## Company
- `canonical_domain` = lowercased host, strip `www.`, scheme, path

## Co-founder collision
- Another founder at the same company already in an active campaign / contacted within N days → **flag** (warning), policy decides block vs warn.

Implementation: `backend/app/services/dedupe.py`
