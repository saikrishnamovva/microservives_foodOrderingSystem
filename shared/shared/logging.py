import json
import logging
import os
import time
from datetime import datetime, timezone
from typing import Callable
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

def setup_logging(service_name: str) -> None:
    level = os.getenv("LOG_LEVEL", "INFO").upper()
    root = logging.getLogger()
    root.setLevel(level)

    handler = logging.StreamHandler()
    handler.setLevel(level)

    class JsonFormatter(logging.Formatter):
        def format(self, record: logging.LogRecord) -> str:
            payload = {
                "ts": datetime.now(timezone.utc).isoformat(),
                "level": record.levelname,
                "service": getattr(record, "service", service_name),
                "msg": record.getMessage(),
            }
            # optional extras
            for key in ("request_id", "method", "path", "status", "duration_ms"):
                if hasattr(record, key):
                    payload[key] = getattr(record, key)
            return json.dumps(payload, ensure_ascii=False)

    handler.setFormatter(JsonFormatter())
    root.handlers = [handler]

class AccessLogMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, service_name: str):
        super().__init__(app)
        self.service_name = service_name
        self.log = logging.getLogger("access")

    async def dispatch(self, request: Request, call_next: Callable):
        start = time.perf_counter()
        response: Response | None = None
        try:
            response = await call_next(request)
            return response
        finally:
            duration_ms = int((time.perf_counter() - start) * 1000)
            rid = getattr(request.state, "request_id", None)

            extra = {
                "service": self.service_name,
                "request_id": rid,
                "method": request.method,
                "path": request.url.path,
                "status": getattr(response, "status_code", 500),
                "duration_ms": duration_ms,
            }
            self.log.info("request", extra=extra)
