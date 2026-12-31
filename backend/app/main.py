from fastapi import FastAPI
from sqlalchemy import text

from app.database import engine
from app.routers.assets import router as assets_router
from app.routers.findings import router as findings_router
from app.routers.imports import router as imports_router
from app.routers.reconciliation import router as reconciliation_router


app = FastAPI(
    title="Lastro",
    description="Investigação e reconciliação de ativos",
    version="0.1.0",
)

app.include_router(assets_router)
app.include_router(imports_router)
app.include_router(reconciliation_router)
app.include_router(findings_router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/database")
def database_health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    return {"status": "ok", "database": "connected"}