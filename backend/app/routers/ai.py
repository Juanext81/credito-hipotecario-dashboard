"""AI analysis router.

Endpoints:
  POST /v1/ai/analyze                        — submit async analysis task
  GET  /v1/ai/analyze/{task_id}/status       — stream progress via SSE
  POST /v1/ai/query                          — synchronous natural-language query

Requirements: 4.1, 4.2, 4.5, 4.6
"""

from __future__ import annotations

import asyncio
import json
import os
from typing import AsyncGenerator

import redis.asyncio as aioredis
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.worker.tasks import run_ai_analysis

router = APIRouter(prefix="/v1/ai", tags=["ai"])


class AnalyzeRequest(BaseModel):
    query: str


class AnalyzeResponse(BaseModel):
    task_id: str
    status: str = "queued"


class QueryRequest(BaseModel):
    query: str


class QueryResponse(BaseModel):
    answer: str
    tool_calls: list[dict] = []


def _get_redis():
    return aioredis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379/0"))


@router.post("/analyze", response_model=AnalyzeResponse)
async def submit_analysis(body: AnalyzeRequest, request: Request):
    """Submit an async AI analysis task; returns the task_id immediately."""
    user = getattr(request.state, "user", None)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    task = run_ai_analysis.delay(body.query)
    return AnalyzeResponse(task_id=task.id)


@router.get("/analyze/{task_id}/status")
async def stream_status(task_id: str, request: Request):
    """Stream task progress updates via Server-Sent Events."""

    async def event_generator() -> AsyncGenerator[str, None]:
        r = _get_redis()
        previous_state = None
        try:
            for _ in range(120):  # poll up to 120 × 0.5 s = 60 s
                if await request.is_disconnected():
                    break

                raw = await r.get(f"ai:task:{task_id}:progress")
                if raw:
                    data = json.loads(raw)
                    state = data.get("state")
                    if state != previous_state:
                        previous_state = state
                        yield f"data: {json.dumps(data)}\n\n"
                    if state in ("SUCCESS", "FAILED"):
                        break

                await asyncio.sleep(0.5)
        finally:
            await r.aclose()

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/query", response_model=QueryResponse)
async def sync_query(body: QueryRequest, request: Request):
    """Run a synchronous natural-language query through the AI agent."""
    user = getattr(request.state, "user", None)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    from app.agent.graph import run_query
    try:
        result = await run_query(body.query)
        return QueryResponse(answer=result["answer"], tool_calls=result.get("tool_calls", []))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI query failed: {exc}") from exc
