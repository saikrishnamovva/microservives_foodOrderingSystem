from fastapi import FastAPI
from sqlalchemy import create_engine, text

from app.config import settings
from shared.request_id import RequestIdMiddleware
from shared.logging import setup_logging, AccessLogMiddleware

from starlette.responses import Response


SERVICE_BASE = {
  "users": "http://users:8000",
  "menu": "http://menu:8000",
  "orders": "http://orders:8000",
  "payments": "http://payments:8000",
  "notifications": "http://notifications:8000",
}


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

import httpx
from fastapi import HTTPException
from starlette.requests import Request
from starlette.responses import Response

from shared.request_id import REQUEST_ID_HEADER  # reuse shared constant

HOP_BY_HOP = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
    "host",
    "content-length",
}

def build_forward_headers(request: Request) -> dict[str, str]:
    # start by forwarding incoming headers
    headers: dict[str, str] = {}
    for k, v in request.headers.items():
        lk = k.lower()
        if lk in HOP_BY_HOP:
            continue
        headers[k] = v

    # enforce request id from middleware
    rid = getattr(request.state, "request_id", None)
    if rid:
        headers[REQUEST_ID_HEADER] = rid

    return headers

@app.api_route("/SERVICE_BASE[service]/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def proxy_users(service: str, path: str, request: Request):
    if service not in SERVICE_BASE:
        raise HTTPException(status_code=404, detail="Unknown service")

    url = f"{SERVICE_BASE[service]}/{path}"
    headers = build_forward_headers(request)
    body = await request.body()

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            r = await client.request(
                method=request.method,
                url=url,
                params=request.query_params,
                content=body if body else None,
                headers=headers,
            )
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail={"error": {"code": "BAD_GATEWAY", "message": f"users unreachable: {e!s}"}})

    # preserve content-type (don’t misuse media_type)
    resp_headers = {}
    ct = r.headers.get("content-type")
    if ct:
        resp_headers["content-type"] = ct

    # NOTE: RequestIdMiddleware should still attach x-request-id, but we keep it safe anyway
    rid = getattr(request.state, "request_id", None)
    if rid:
        resp_headers[REQUEST_ID_HEADER] = rid

    return Response(content=r.content, status_code=r.status_code, headers=resp_headers)
