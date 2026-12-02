import json
import logging
import math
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


def parse_telemetry(topic: str, message_payload: bytes) -> tuple[str, float, datetime]:
    topic_parts = topic.split("/")
    if len(topic_parts) != 4:
        raise ValueError("Unsupported MQTT topic")

    canonical_topic = topic_parts[0:2] == ["dis", "meters"] and topic_parts[3] == "telemetry"
    legacy_topic = topic_parts[0:2] == ["water", "meters"] and topic_parts[3] == "readings"
    if not (canonical_topic or legacy_topic):
        raise ValueError("Unsupported MQTT topic")

    serial_number = topic_parts[2]
    payload = json.loads(message_payload.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Telemetry payload must be a JSON object")

    if canonical_topic:
        if payload["meter_id"] != serial_number:
            raise ValueError("Payload meter_id does not match MQTT topic")
        reading_m3 = float(payload["register_m3"])
        recorded_at = datetime.fromisoformat(payload["ts"])
    else:
        reading_m3 = float(payload["reading_m3"])
        recorded_at = datetime.fromisoformat(payload["recorded_at"]) if payload.get("recorded_at") else utc_now()

    if not math.isfinite(reading_m3):
        raise ValueError("Register value must be finite")
    return serial_number, reading_m3, to_utc_naive(recorded_at)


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
        mqtt_client.subscribe([
            ("dis/meters/+/telemetry", 1),
            ("water/meters/+/readings", 1),
        ])
        logger.info("Connected to MQTT broker at %s:%s", host, port)

    def on_message(_client, _userdata, message):
        try:
            serial_number, reading_m3, recorded_at = parse_telemetry(message.topic, message.payload)
        except (ValueError, TypeError, KeyError, IndexError, UnicodeDecodeError) as error:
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
