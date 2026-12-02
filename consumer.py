import json
import logging
import os
from datetime import datetime

import paho.mqtt.client as mqtt
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.database import SessionLocal
from app.models import Meter
from app.services.mdm import record_reading
from app.services.time_utils import to_utc_naive, utc_now

logger = logging.getLogger(__name__)


def start_consumer() -> mqtt.Client | None:
    host = os.getenv("MQTT_HOST")
    if not host:
        return None

    port = int(os.getenv("MQTT_PORT", "1883"))
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

    def on_connect(mqtt_client, _userdata, _flags, reason_code, _properties):
        if reason_code != 0:
            logger.error("MQTT connection failed with result code %s", reason_code)
            return
        mqtt_client.subscribe("water/meters/+/readings")
        logger.info("Connected to MQTT broker at %s:%s", host, port)

    def on_message(_client, _userdata, message):
        try:
            serial_number = message.topic.split("/")[2]
            payload = json.loads(message.payload.decode("utf-8"))
            reading_m3 = float(payload["reading_m3"])
            recorded_at = datetime.fromisoformat(payload["recorded_at"]) if payload.get("recorded_at") else utc_now()
            recorded_at = to_utc_naive(recorded_at)
        except (ValueError, KeyError, IndexError, UnicodeDecodeError) as error:
            logger.warning("Ignoring invalid MQTT reading on topic %s: %s", message.topic, error)
            return

        with SessionLocal() as db:
            meter = db.scalar(select(Meter).where(Meter.serial_number == serial_number))
            if meter is None or meter.status != "active":
                logger.warning("Ignoring reading for unknown or inactive meter %s", serial_number)
                return
            try:
                record_reading(db, meter, reading_m3, recorded_at, "mqtt")
            except HTTPException as error:
                db.rollback()
                logger.warning("Rejected MQTT reading for meter %s: %s", serial_number, error.detail)
            except SQLAlchemyError:
                db.rollback()
                logger.exception("Database error while storing MQTT reading for meter %s", serial_number)

    client.on_connect = on_connect
    client.on_message = on_message
    client.connect_async(host, port, keepalive=60)
    client.loop_start()
    return client
