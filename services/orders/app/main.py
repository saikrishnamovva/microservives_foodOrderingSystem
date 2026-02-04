from fastapi import FastAPI
from sqlalchemy import create_engine, text

from app.config import settings
from shared.request_id import RequestIdMiddleware
from shared.logging import setup_logging, AccessLogMiddleware

setup_logging(settings.service_name)

app = FastAPI(title=settings.service_name)
app.add_middleware(RequestIdMiddleware)
app.add_middleware(AccessLogMiddleware, service_name=settings.service_name)

@app.get("/health")
def health():
    return {"status": "alive", "service": settings.service_name}

@app.get("/ready")
def ready():
    checks = {"db": None, "rabbitmq": None}
    try:
        engine = create_engine(settings.database_url, pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        checks["db"] = "ok"
    except Exception as e:
        checks["db"] = f"fail: {type(e).__name__}"

    checks["rabbitmq"] = "configured" if settings.rabbitmq_url else "not_configured"
    is_ready = (checks["db"] == "ok")

    return {"status": "ready" if is_ready else "not_ready", "service": settings.service_name, "checks": checks}
