import argparse
import json
import random
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


def main() -> None:
    parser = argparse.ArgumentParser(description="Publish simulated smart water meter readings over MQTT.")
    parser.add_argument("--broker", default="localhost", help="MQTT broker host")
    parser.add_argument("--port", type=int, default=1883, help="MQTT broker port")
    parser.add_argument("--meter", default="WM-1001", help="Meter serial number")
    parser.add_argument("--interval", type=float, default=10, help="Seconds between readings")
    parser.add_argument("--once", action="store_true", help="Publish one reading and exit")
    args = parser.parse_args()
    if args.interval <= 0:
        parser.error("--interval must be greater than zero")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect(args.broker, args.port, keepalive=60)
    client.loop_start()
    reading_m3 = 101.0
    try:
        while True:
            payload = {
                "reading_m3": round(reading_m3, 2),
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            }
            topic = f"water/meters/{args.meter}/readings"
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
