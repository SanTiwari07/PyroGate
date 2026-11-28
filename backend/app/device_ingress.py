"""Loopback relay for the two device-facing HTTPS tunnel routes."""

import os
from http.client import HTTPConnection, HTTPException
from threading import BoundedSemaphore

from fastapi import FastAPI, Request, Response
from starlette.concurrency import run_in_threadpool

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False)
slots = BoundedSemaphore(4)
MAX_BODY = 1024


def forward(method: str, path: str, token: str, data: bytes | None):
    if not slots.acquire(blocking=False):
        return Response(status_code=429)
    conn = HTTPConnection("127.0.0.1", os.getenv("PYROGATE_API_PORT", "8000"), timeout=2)
    try:
        conn.request(method, path, data, {"X-Device-Token": token, "Content-Type": "application/json"})
        upstream = conn.getresponse()
        body = upstream.read(4097)
        if len(body) <= 4096:
            return Response(body, upstream.status, media_type="application/json",
                            headers={"Cache-Control": "no-store"})
    except (OSError, HTTPException, ValueError):
        pass
    finally:
        conn.close()
        slots.release()
    return Response(status_code=503)


@app.get("/api/v1/device/command")
@app.post("/api/v1/device/telemetry")
async def relay(request: Request):
    token = request.headers.get("X-Device-Token", "")
    query = request.url.query
    if not 32 <= len(token) <= 128:
        return Response(status_code=401)
    if len(query) > 256:
        return Response(status_code=414)
    data = None
    path = request.url.path
    if request.method == "POST":
        data = bytearray()
        async for chunk in request.stream():
            if len(data) + len(chunk) > MAX_BODY:
                return Response(status_code=413)
            data.extend(chunk)
        data = bytes(data)
    elif query:
        path += "?" + query
    return await run_in_threadpool(forward, request.method, path, token, data)
