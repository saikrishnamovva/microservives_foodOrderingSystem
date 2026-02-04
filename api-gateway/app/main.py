import httpx
from fastapi import Request, Response
from shared.request_id import REQUEST_ID_HEADER

USERS_BASE_URL = "http://users:8000"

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
