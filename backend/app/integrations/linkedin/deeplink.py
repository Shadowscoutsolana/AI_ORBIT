from app.services.dedupe import normalize_linkedin_slug


def profile_url(linkedin_url: str | None) -> str | None:
    slug = normalize_linkedin_slug(linkedin_url)
    return f"https://www.linkedin.com/in/{slug}/" if slug else None
