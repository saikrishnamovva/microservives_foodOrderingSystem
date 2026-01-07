import os
from fastapi import FastAPI
from sqlalchemy import create_engine, text

SERVICE_NAME = os.getenv("SERVICE_NAME", "service")
DATABASE_URL = os.getenv("DATABASE_URL", "")
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "")

app = FastAPI(title=SERVICE_NAME)

@app.get("/health")
def health():
    # Liveness: process is running
    return {"status": "alive", "service": SERVICE_NAME}

@app.get("/ready")
def ready():
    # Readiness: dependencies reachable
    checks = {"db": None, "rabbitmq": None}

    # DB check (all services have a DB on Day 2)
    try:
        engine = create_engine(DATABASE_URL, pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        checks["db"] = "ok"
    except Exception as e:
        checks["db"] = f"fail: {type(e).__name__}"

    # RabbitMQ check only for services that actually need it later
    # (We’ll keep it simple today: just report configured/not configured)
    checks["rabbitmq"] = "configured" if RABBITMQ_URL else "not_configured"

    is_ready = (checks["db"] == "ok")
    return {"status": "ready" if is_ready else "not_ready", "service": SERVICE_NAME, "checks": checks}
