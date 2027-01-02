"""The dashboard's cron job list is encoded off the event loop."""

import threading

import httpx
import pytest
from fastapi import FastAPI

import hermes_cli.web_routers.cron as _rt_cron


@pytest.mark.asyncio
async def test_cron_list_is_encoded_off_the_event_loop(monkeypatch):
    read_on = []

    class Job(dict):
        def items(self):  # every JSON encoder reads a dict subclass through items()
            read_on.append(threading.get_ident())
            return super().items()

    jobs = [Job(id="a", name="Grüße", next_run_at=None, repeat={"times": 2, "completed": 0})]
    monkeypatch.setattr(_rt_cron, "_list_cron_jobs_sync", lambda profile, include_errors: jobs)
    app = FastAPI()
    app.include_router(_rt_cron.router)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        listed = await client.get("/api/cron/jobs")
        unchanged = await client.get("/api/cron/jobs", headers={"If-None-Match": listed.headers.get("etag", "")})

    assert listed.json() == [dict(job) for job in jobs]
    assert read_on and threading.get_ident() not in read_on
    assert unchanged.status_code == 304
