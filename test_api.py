import asyncio
import os
import tempfile
from pathlib import Path

import httpx

_test_directory = tempfile.TemporaryDirectory(prefix="dis-smart-water-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(_test_directory.name) / 'api.db').as_posix()}"
os.environ.pop("MQTT_HOST", None)

from app.database import engine
from app.main import app, lifespan


def test_seeded_api_can_record_reading_and_generate_bill():
    async def exercise_api():
        async with lifespan(app):
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                meters = await client.get("/api/meters")
                assert meters.status_code == 200
                meter = meters.json()[0]

                reading = await client.post(
                    "/api/readings",
                    json={"meter_id": meter["id"], "reading_m3": 102, "source": "test"},
                )
                assert reading.status_code == 201

                bill = await client.post("/api/bills/generate", json={"account_id": meter["account_id"]})
                assert bill.status_code == 201
                assert bill.json()["usage_m3"] == 2
                assert bill.json()["amount"] == 8

    try:
        asyncio.run(exercise_api())
    finally:
        engine.dispose()
        _test_directory.cleanup()
