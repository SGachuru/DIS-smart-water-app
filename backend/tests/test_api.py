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

                versioned_meters = await client.get("/api/v1/meters")
                assert versioned_meters.status_code == 200
                assert versioned_meters.json() == meters.json()

                reading = await client.post(
                    "/api/v1/readings/manual",
                    json={"meter_id": meter["id"], "register_m3": 102, "source": "test"},
                )
                assert reading.status_code == 201

                bill = await client.post("/api/v1/bills/generate", json={"account_id": meter["account_id"]})
                assert bill.status_code == 201
                assert bill.json()["usage_m3"] == 2
                assert bill.json()["amount"] == 8

                payment_payload = {
                    "bill_id": bill.json()["id"],
                    "amount": 3,
                    "channel": "cash",
                    "reference": "CASH-API-1",
                    "idempotency_key": "payment-api-1",
                }
                payment = await client.post("/api/v1/payments", json=payment_payload)
                assert payment.status_code == 201
                assert payment.json()["status"] == "received"

                retry = await client.post("/api/v1/payments", json=payment_payload)
                assert retry.status_code == 201
                assert retry.json()["id"] == payment.json()["id"]

                balance = await client.get(f"/api/v1/accounts/{meter['account_id']}/balance")
                assert balance.json()["balance"] == 5

                final_payment = await client.post(
                    "/api/v1/payments",
                    json={
                        "bill_id": bill.json()["id"],
                        "amount": 5,
                        "channel": "cash",
                        "reference": "CASH-API-2",
                        "idempotency_key": "payment-api-2",
                    },
                )
                assert final_payment.status_code == 201

                bills = await client.get("/api/v1/bills")
                assert bills.json()[0]["status"] == "paid"
                balance = await client.get(f"/api/v1/accounts/{meter['account_id']}/balance")
                assert balance.json()["balance"] == 0

                tariff = await client.post(
                    "/api/v1/tariffs",
                    json={
                        "name": "Block test",
                        "rate_per_m3": 0,
                        "fixed_charge": 2,
                        "blocks": [
                            {"up_to_m3": 6, "rate_per_m3": 1},
                            {"up_to_m3": 20, "rate_per_m3": 2},
                            {"up_to_m3": None, "rate_per_m3": 3},
                        ],
                    },
                )
                assert tariff.status_code == 201
                assert len(tariff.json()["blocks"]) == 3

    try:
        asyncio.run(exercise_api())
    finally:
        engine.dispose()
        _test_directory.cleanup()
