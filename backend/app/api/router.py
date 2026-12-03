from fastapi import APIRouter

from app.api.routes import activities, analysis, auth, campaigns, companies, dashboard, dispatch, founders, messages

api_router = APIRouter(prefix="/api/v1")
for r in (auth, founders, companies, analysis, messages, campaigns, dispatch, activities, dashboard):
    api_router.include_router(r.router)
