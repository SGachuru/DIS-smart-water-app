import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import SessionLocal, create_tables
from app.mqtt.consumer import start_consumer
from app.routers import admin_auth, accounts, bills, customer_portal, customers, meters, payments, readings, tariffs
from app.services.admin_auth import require_admin
from app.services.seed import seed_demo_data

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    create_tables()
    with SessionLocal() as db:
        seed_demo_data(db)
    mqtt_client = start_consumer()
    yield
    if mqtt_client is not None:
        mqtt_client.loop_stop()
        mqtt_client.disconnect()


app = FastAPI(title="DIS Smart Water API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for api_router in (
    customers.router,
    accounts.router,
    meters.router,
    readings.router,
    tariffs.router,
    bills.router,
    payments.router,
):
    app.include_router(api_router, prefix="/api/v1", dependencies=[Depends(require_admin)])
    app.include_router(api_router, prefix="/api", include_in_schema=False, dependencies=[Depends(require_admin)])

app.include_router(admin_auth.router, prefix="/api/v1")
app.include_router(admin_auth.router, prefix="/api", include_in_schema=False)
app.include_router(customer_portal.router, prefix="/api/v1")
app.include_router(customer_portal.router, prefix="/api", include_in_schema=False)


@app.get("/health", tags=["system"])
def health_check():
    return {"status": "ok"}
