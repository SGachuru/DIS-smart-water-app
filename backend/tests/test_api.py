import asyncio
import os
import tempfile
from pathlib import Path

import httpx

_test_directory = tempfile.TemporaryDirectory(prefix="dis-smart-water-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(_test_directory.name) / 'api.db').as_posix()}"
os.environ["APP_ENV"] = "development"
os.environ["ALLOW_WEAK_DEMO_PASSWORDS"] = "true"
os.environ["ADMIN_USERNAME"] = "John Doe"
os.environ["ADMIN_PASSWORD"] = "123456789"
os.environ.pop("MQTT_HOST", None)

from app.database import SessionLocal, engine
from app.main import app, lifespan
from app.services.customer_auth import issue_customer_invite


def test_seeded_api_can_record_reading_and_generate_bill():
    async def exercise_api():
        async with lifespan(app):
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                unauthenticated_admin_api = await client.get("/api/v1/meters")
                assert unauthenticated_admin_api.status_code == 401
                unauthenticated_legacy_api = await client.get("/api/meters")
                assert unauthenticated_legacy_api.status_code == 401

                invalid_admin_login = await client.post(
                    "/api/v1/admin-auth/login",
                    json={"username": "John Doe", "password": "wrong-password"},
                )
                assert invalid_admin_login.status_code == 401
                admin_login = await client.post(
                    "/api/v1/admin-auth/login",
                    json={"username": "John Doe", "password": "123456789"},
                )
                assert admin_login.status_code == 200
                admin_token = admin_login.json()["access_token"]
                client.headers.update({"Authorization": f"Bearer {admin_token}"})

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

                outsider = await client.post(
                    "/api/v1/customers",
                    json={"full_name": "Other Customer", "email": "other@example.com"},
                )
                assert outsider.status_code == 201
                outsider_account = await client.post(
                    "/api/v1/accounts",
                    json={"account_number": "AC-2002", "customer_id": outsider.json()["id"]},
                )
                assert outsider_account.status_code == 201

                with SessionLocal() as db:
                    activation_code = issue_customer_invite(db, "demo@example.com")

                unauthenticated = await client.get("/api/v1/customer-portal/overview")
                assert unauthenticated.status_code == 401

                activation = await client.post(
                    "/api/v1/customer-portal/setup",
                    json={"activation_code": activation_code, "password": "a-secure-demo-password"},
                )
                assert activation.status_code == 200
                customer_token = activation.json()["access_token"]
                cross_role_admin_access = await client.get(
                    "/api/v1/customers",
                    headers={"Authorization": f"Bearer {customer_token}"},
                )
                assert cross_role_admin_access.status_code == 401

                replay = await client.post(
                    "/api/v1/customer-portal/setup",
                    json={"activation_code": activation_code, "password": "another-secure-password"},
                )
                assert replay.status_code == 400

                wrong_password = await client.post(
                    "/api/v1/customer-portal/login",
                    json={"email": "demo@example.com", "password": "incorrect-password"},
                )
                assert wrong_password.status_code == 401

                overview = await client.get(
                    "/api/v1/customer-portal/overview",
                    headers={"Authorization": f"Bearer {customer_token}"},
                )
                assert overview.status_code == 200
                assert overview.json()["customer"]["email"] == "demo@example.com"
                assert [account["account_number"] for account in overview.json()["accounts"]] == ["AC-1001"]

                logout = await client.post(
                    "/api/v1/customer-portal/logout",
                    headers={"Authorization": f"Bearer {customer_token}"},
                )
                assert logout.status_code == 204
                expired_session = await client.get(
                    "/api/v1/customer-portal/overview",
                    headers={"Authorization": f"Bearer {customer_token}"},
                )
                assert expired_session.status_code == 401

                admin_logout = await client.post("/api/v1/admin-auth/logout")
                assert admin_logout.status_code == 204
                revoked_admin_access = await client.get("/api/v1/customers")
                assert revoked_admin_access.status_code == 401

    try:
        asyncio.run(exercise_api())
    finally:
        engine.dispose()
        _test_directory.cleanup()
