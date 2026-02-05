import httpx
from fastapi import Request, Response
from shared.request_id import REQUEST_ID_HEADER


from fastapi import FastAPI
from sqlalchemy import create_engine, text

from app.config import settings
from shared.request_id import RequestIdMiddleware
from shared.logging import setup_logging, AccessLogMiddleware

setup_logging(settings.service_name)

USERS_BASE_URL = "http://users:8000"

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

@app.api_route("/users/{path:path}", methods=["GET","POST","PATCH","PUT","DELETE"])
async def proxy_users(path: str, request: Request):
    rid = request.headers.get(REQUEST_ID_HEADER)  # already set by middleware
    headers = dict(request.headers)
    headers[REQUEST_ID_HEADER] = rid

    body = await request.body()
    url = f"{USERS_BASE_URL}/users/{path}"

    async with httpx.AsyncClient(timeout=10.0) as client:
        r = await client.request(
            request.method,
            url,
            headers=headers,
            params=dict(request.query_params),
            content=body,
        )

    # Ensure request id comes back to client
    resp_headers = dict(r.headers)
    resp_headers[REQUEST_ID_HEADER] = rid
    return Response(content=r.content, status_code=r.status_code, headers=resp_headers)