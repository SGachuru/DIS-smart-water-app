# DIS Smart Water

An early development MVP for the DIS Smart Water Solutions platform. It implements a small foundation-to-postpaid-billing workflow; it is not the complete platform described in the draft platform document.

## Implemented MVP

- Basic customer, account, meter, tariff, reading, bill, payment and ledger records
- MQTT telemetry ingestion with monotonic-register validation, duplicate handling and valid late/out-of-order reading support
- Flat or progressive-block tariffs with a fixed charge
- Postpaid bill generation and manual/cash payment recording with idempotent retries
- Responsive operator dashboard, authenticated customer portal and a Docker meter simulator

The simulator publishes an increasing `WM-1001` register value every 10 seconds. It reads the current register from the API on startup so container restarts do not reset the simulated meter.

## Run with Docker Compose

Configure the operator login first. From the repository root, copy `.env.example` to `.env` and replace the placeholder password with a private password of at least 12 characters:

```powershell
Copy-Item .env.example .env
```

Then install and start Docker Desktop and run from the repository root:

```sh
docker compose up --build -d
docker compose ps
```

Compose starts Mosquitto, the FastAPI backend, the dashboard and the meter simulator. It waits for the API health check before starting the dashboard and simulator. Use `docker compose logs -f` to view service logs; stop the stack with `docker compose down`.

- Landing page: <http://localhost:5173/>
- Admin dashboard: <http://localhost:5173/admin>
- Customer portal: <http://localhost:5173/portal>
- API documentation: <http://localhost:8000/docs>
- MQTT broker: `localhost:1883`

SQLite data is persisted in the `water-data` Docker volume and Mosquitto data in `mosquitto-data`. Anonymous MQTT access is enabled for local development only; do not expose the broker to an untrusted network.

The admin and customer portals use separate URLs, sign-in forms, and bearer sessions. Admin credentials are configured with `ADMIN_USERNAME` and `ADMIN_PASSWORD` in the ignored local `.env` file. The default username is `admin`; choose a strong password of at least 12 characters and do not commit `.env`. For isolated local demos only, a shorter password can be enabled by setting `ALLOW_WEAK_DEMO_PASSWORDS=true` while `APP_ENV=development`; never enable this for a network-accessible deployment. Compose binds the web/API/MQTT ports to localhost.

## Customer portal access

The customer portal at `/portal` provides account balances, bills, recent meter readings and recorded payments. Customer access is tied to an existing customer record and is activated with a one-time code. From the repository root, issue a code for a customer whose email is already in the operator dashboard:

```sh
docker compose exec backend python -m app.cli invite-customer --email demo@example.com
```

Share the printed code privately with that customer. Codes expire after seven days by default and can only be used once; the customer chooses a password of at least 12 characters during activation. Use `--expires-in-days` to set a shorter or longer validity (1–30 days). Passwords are stored as salted PBKDF2 hashes and customer sessions expire after 12 hours. The portal does not support password recovery, email verification, or online payments yet.

## REST API

The versioned API base path is `/api/v1`; unversioned `/api` routes remain available as a compatibility alias. Interactive OpenAPI documentation is available at `/docs`.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/v1/admin-auth/login` | Sign in as the configured operator |
| `POST` | `/api/v1/admin-auth/logout` | Revoke the current admin session |
| `POST` | `/api/v1/customer-portal/setup` | Activate a customer account with a one-time code |
| `POST` | `/api/v1/customer-portal/login` | Sign in and receive a bearer session token |
| `GET` | `/api/v1/customer-portal/overview` | View only the signed-in customer's accounts and billing data |
| `POST` | `/api/v1/customer-portal/logout` | Revoke the current customer session |
| `GET`, `POST` | `/api/v1/customers` | List or create customers |
| `GET`, `POST` | `/api/v1/accounts` | List or create accounts |
| `GET` | `/api/v1/accounts/{id}/balance` | Calculate outstanding balance |
| `GET`, `POST` | `/api/v1/meters` | List or register meters |
| `GET` | `/api/v1/meters/{id}/readings?from=&to=` | List readings for a meter |
| `GET` | `/api/v1/readings` | List recent readings |
| `POST` | `/api/v1/readings/manual` | Record a manual reading |
| `GET`, `POST` | `/api/v1/tariffs` | List or create flat/block tariffs |
| `GET` | `/api/v1/bills` | List bills |
| `POST` | `/api/v1/bills/generate` | Generate a postpaid bill |
| `GET`, `POST` | `/api/v1/payments` | List or record manual/cash payments |

List endpoints accept `limit` and `offset`. Reading requests accept both `register_m3`/`ts` and the earlier `reading_m3`/`recorded_at` field names; responses retain the earlier names for compatibility.

## MQTT telemetry

The canonical topic is `dis/meters/{meter_id}/telemetry`. For the current MVP, `meter_id` is the meter serial number. Example:

```json
{
  "meter_id": "WM-1001",
  "ts": "2026-12-02T06:00:00Z",
  "register_m3": 1532.418
}
```

The ingestion service validates that the payload meter matches the topic and stores the register reading. It supports the older `water/meters/{serial_number}/readings` topic as a compatibility path. The current MVP does not store interval arrays or process device flags and does not provide per-device authentication.

To run the simulator outside Compose, install `simulator/requirements.txt` and publish one reading:

```sh
python simulator/publish_readings.py --broker localhost --once
```

## Tariffs and billing

Flat tariffs use `rate_per_m3` plus `fixed_charge`. Progressive tariffs accept ordered `blocks` with an `up_to_m3` boundary and rate; the final block has `up_to_m3: null` to represent an unlimited upper range. Charges are calculated progressively by block. The current postpaid bill workflow uses the first reading as the opening register, then bills the difference to the latest reading (or the latest reading after the previous bill).

Payments currently support manual/cash recording only. Each payment needs a unique receipt `reference` and `idempotency_key`; partial payments remain due until the bill is fully covered.

## Scope and known gaps

The attached platform document is the target design and roadmap, not a declaration that all of its modules are implemented. This codebase currently demonstrates parts of rollout phases 1–2. Still planned or incomplete are meter asset/health metadata, interval-data storage, estimation and reset workflows, tariff effective-date versioning and levies/taxes, pre-bill exception review, external payment adapters/webhooks and reconciliation, admin RBAC and audit controls, customer profile changes and password recovery, email verification, alerts, collections, prepaid, DMA/NRW analytics, work orders/field app, production PostgreSQL/TimescaleDB, TLS, backups and observability.

This is a local development starter, not production-ready or compliant with the document’s security and availability targets. Admin APIs and customer portal APIs now require separate bearer sessions, but the admin account is a single environment-configured operator rather than full RBAC. MQTT allows anonymous local connections, email verification is not implemented, and SQLite is used for the demo. Do not expose this app to the public internet until TLS, durable backups, monitoring and deployment-specific regulatory controls are in place.
