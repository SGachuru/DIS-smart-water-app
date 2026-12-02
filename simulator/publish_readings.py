import argparse
import json
import random
import time
from datetime import datetime, timezone
from urllib.request import urlopen

import paho.mqtt.client as mqtt


def current_register(api_url: str, meter_serial: str) -> float:
    with urlopen(f"{api_url.rstrip('/')}/api/v1/meters?limit=500", timeout=5) as response:
        meters = json.load(response)
    meter = next((item for item in meters if item["serial_number"] == meter_serial), None)
    if meter is None:
        raise ValueError(f"Meter {meter_serial} was not found in the API")

    with urlopen(f"{api_url.rstrip('/')}/api/v1/meters/{meter['id']}/readings?limit=1", timeout=5) as response:
        readings = json.load(response)
    return float(readings[0]["reading_m3"]) if readings else 101.0


def main() -> None:
    parser = argparse.ArgumentParser(description="Publish simulated smart water meter readings over MQTT.")
    parser.add_argument("--broker", default="localhost", help="MQTT broker host")
    parser.add_argument("--port", type=int, default=1883, help="MQTT broker port")
    parser.add_argument("--meter", default="WM-1001", help="Meter serial number")
    parser.add_argument("--api-url", help="API base URL used to resume the current register value")
    parser.add_argument("--interval", type=float, default=10, help="Seconds between readings")
    parser.add_argument("--once", action="store_true", help="Publish one reading and exit")
    args = parser.parse_args()
    if args.interval <= 0:
        parser.error("--interval must be greater than zero")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect(args.broker, args.port, keepalive=60)
    client.loop_start()
    reading_m3 = current_register(args.api_url, args.meter) if args.api_url else 101.0
    try:
        while True:
            payload = {
                "meter_id": args.meter,
                "ts": datetime.now(timezone.utc).isoformat(),
                "register_m3": round(reading_m3, 2),
            }
            topic = f"dis/meters/{args.meter}/telemetry"
            result = client.publish(topic, json.dumps(payload), qos=1)
            result.wait_for_publish()
            print(f"Published {payload} to {topic}")
            if args.once:
                break
            reading_m3 += random.uniform(0.1, 0.8)
            time.sleep(args.interval)
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
