"""Celery tasks for async AI analysis.

Task: run_ai_analysis
  - Invokes the LangGraph agent
  - Stores progress updates and final result in Redis
  - Marks task FAILED with human-readable reason on error

Requirements: 4.1, 4.2, 4.6
"""

from __future__ import annotations

import asyncio
import json
import os

import redis as sync_redis

from app.worker.celery_app import celery_app

_redis_client: sync_redis.Redis | None = None


def _get_redis() -> sync_redis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = sync_redis.from_url(
            os.environ.get("REDIS_URL", "redis://localhost:6379/0")
        )
    return _redis_client


def _store_progress(task_id: str, state: str, data: dict) -> None:
    r = _get_redis()
    payload = json.dumps({"task_id": task_id, "state": state, **data})
    r.setex(f"ai:task:{task_id}:progress", 3600, payload)


@celery_app.task(bind=True, name="app.worker.tasks.run_ai_analysis")
def run_ai_analysis(self, query: str) -> dict:
    """Run the LangGraph AI agent for a natural-language query.

    Progress updates are written to Redis under key
    ``ai:task:{task_id}:progress`` with TTL of 1 hour.

    Args:
        query: Natural-language question to send to the agent.

    Returns:
        Dict with 'answer' and 'tool_calls'.
    """
    task_id = self.request.id

    _store_progress(task_id, "STARTED", {"message": "Analysis started"})
    self.update_state(state="STARTED", meta={"message": "Analysis started"})

    try:
        _store_progress(task_id, "RUNNING", {"message": "Running AI agent"})
        self.update_state(state="RUNNING", meta={"message": "Running AI agent"})

        # Run the async agent in a new event loop (Celery workers are sync).
        from app.agent.graph import run_query
        result = asyncio.run(run_query(query))

        _store_progress(task_id, "SUCCESS", {"result": result})
        return result

    except Exception as exc:
        human_reason = f"AI analysis failed: {type(exc).__name__}: {exc}"
        _store_progress(task_id, "FAILED", {"error": human_reason})
        self.update_state(state="FAILURE", meta={"error": human_reason})
        raise Exception(human_reason) from exc
