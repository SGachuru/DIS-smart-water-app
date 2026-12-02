import json
from datetime import datetime, timezone

import pytest

from app.mqtt.consumer import parse_telemetry


def test_parses_documented_telemetry_topic_and_payload():
    payload = {
        "meter_id": "DIS-000123",
        "ts": "2026-12-02T06:00:00Z",
        "register_m3": 1532.418,
        "intervals": [{"start": "2026-12-02T05:00:00Z", "volume_l": 42}],
        "flags": {"reverse_flow": False, "tamper": False},
    }

    meter_id, register_m3, recorded_at = parse_telemetry(
        "dis/meters/DIS-000123/telemetry",
        json.dumps(payload).encode(),
    )

    assert meter_id == "DIS-000123"
    assert register_m3 == 1532.418
    assert recorded_at == datetime(2026, 12, 2, 6, 0, tzinfo=timezone.utc).replace(tzinfo=None)


def test_rejects_payload_meter_that_does_not_match_topic():
    payload = {"meter_id": "DIS-OTHER", "ts": "2026-12-02T06:00:00Z", "register_m3": 1}

    with pytest.raises(ValueError, match="does not match"):
        parse_telemetry("dis/meters/DIS-000123/telemetry", json.dumps(payload).encode())
