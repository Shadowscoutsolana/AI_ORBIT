"""CSV / manual import with validation + entity resolution (owner: M6)."""
import csv
import io

from sqlalchemy.orm import Session

from app.models import Company, Founder
from app.schemas.founder import ImportResult
from app.services.dedupe import build_dedupe_key, canonical_domain, find_duplicate
from sqlalchemy import select

REQUIRED_COLUMNS = {"name", "company_name"}


def import_csv(db: Session, content: bytes, source_reference: str) -> ImportResult:
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
    if missing:
        return ImportResult(created=0, duplicates_blocked=[], co_founder_flags=[], errors=[f"Missing columns: {sorted(missing)}"])

    created, dups, flags, errors = 0, [], [], []
    for i, row in enumerate(reader, start=2):
        name = (row.get("name") or "").strip()
        if not name:
            errors.append(f"row {i}: empty name")
            continue
        domain = canonical_domain(row.get("company_website"))
        company = db.scalar(select(Company).where(Company.canonical_domain == domain)) if domain else None
        if company is None:
            company = Company(name=row["company_name"].strip(), canonical_domain=domain, website=row.get("company_website"),
                              sector=row.get("sector"), stage=row.get("stage"), location=row.get("location"), source="csv")
            db.add(company)
            db.flush()
        elif db.scalar(select(Founder.id).where(Founder.company_id == company.id)):
            flags.append(f"row {i}: {name} shares company {company.name} with an existing founder")

        key = build_dedupe_key(name, row.get("linkedin_url"), domain)
        if find_duplicate(db, key):
            dups.append(f"row {i}: {key}")
            continue
        db.add(Founder(name=name, role=row.get("role"), linkedin_url=row.get("linkedin_url"), company_id=company.id,
                       location=row.get("location"), source="csv", source_reference=source_reference, dedupe_key=key))
        created += 1
    db.commit()
    return ImportResult(created=created, duplicates_blocked=dups, co_founder_flags=flags, errors=errors)
