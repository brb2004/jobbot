from fastapi import FastAPI

from app.api.companies_routes import router as companies_router
from app.api.people_routes import router

app = FastAPI(title="SkillFit contacts", docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(router)
app.include_router(companies_router)


@app.get("/health")
async def health() -> dict:
    return {"ok": True}
