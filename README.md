# DIS Smart Water

A starter smart-water metering and billing system with a FastAPI backend, React dashboard, MQTT meter simulator, and Docker Compose setup.

## Features

- Customer, account, meter, tariff, reading, and bill APIs
- Meter-reading ingestion over REST or MQTT
- Usage-based bill generation with a fixed tariff charge
- Demo data created automatically on API startup
- React dashboard for viewing records and generating bills

## Run with Docker Compose

Install Docker Compose, then run from this directory:

```sh
docker compose up --build
```

- Dashboard: <http://localhost:5173>
- API documentation: <http://localhost:8000/docs>
- MQTT broker: `localhost:1883`

The demo API uses a local SQLite database persisted in the `water-data` Docker volume. The included Mosquitto configuration allows anonymous connections for local development only; do not expose it to an untrusted network.

## Run without Docker

### Backend

```sh
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API is available at <http://localhost:8000>. Without `MQTT_HOST` set, the API only listens for readings submitted through REST.

### Frontend

Install Node.js 22.12 or newer, then in another terminal:

```sh
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` requests to `http://localhost:8000`.

### Meter simulator

Install `simulator/requirements.txt`, then publish a reading to the local broker:

```sh
python simulator/publish_readings.py --broker localhost --once
```

The seeded demo meter is `WM-1001`. Run the simulator repeatedly to create readings, then generate a bill from the dashboard or `POST /api/bills/generate`.

## API overview

Interactive documentation is available at `/docs`.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET`, `POST` | `/api/customers` | List or create customers |
| `GET`, `POST` | `/api/accounts` | List or create customer accounts |
| `GET`, `POST` | `/api/meters` | List or register meters |
| `GET`, `POST` | `/api/readings` | List or record meter readings |
| `GET`, `POST` | `/api/tariffs` | List or create tariffs |
| `GET` | `/api/bills` | List generated bills |
| `POST` | `/api/bills/generate` | Generate a bill for an account |

MQTT readings are accepted on `water/meters/{serial_number}/readings` with JSON containing `reading_m3` and an optional ISO-8601 `recorded_at`.

## Billing behavior

For the first bill, the service uses the earliest reading as the starting meter value and the latest reading as the ending value. Later bills start from the previous bill's ending value. A bill requires at least two readings for the first billing period and an active tariff.

This repository is a development starter, not a production-ready billing system. Before production use, add authentication and authorization, secure MQTT access, migrations, monitoring, backups, and jurisdiction-specific billing rules.
