<div align="center">

# Mirror Haven

**Smart IoT Vanity & Automated Morning Routine Mirror**

Full-stack Raspberry Pi 3B+ edge hardware, TLS-encrypted Eclipse Mosquitto pub-sub messaging, FastAPI + SQLAlchemy 2.0 cloud hub, and live AWS EC2 deployment behind Nginx HTTPS.

<p>
  <a href="https://mirrorhaven.tech"><img src="https://img.shields.io/badge/Live-mirrorhaven.tech-111827?style=flat-square&labelColor=0f172a" alt="Live Production"></a>
  <img src="https://img.shields.io/badge/Python-3.13%2B-1e293b?style=flat-square&labelColor=0f172a" alt="Python 3.13+">
  <img src="https://img.shields.io/badge/FastAPI-0.141%2B-1e293b?style=flat-square&labelColor=0f172a" alt="FastAPI">
  <img src="https://img.shields.io/badge/MQTT-TLS%201.3%20%3A8883-1e293b?style=flat-square&labelColor=0f172a" alt="MQTTS TLS 1.3">
  <img src="https://img.shields.io/badge/SQLAlchemy-2.0-1e293b?style=flat-square&labelColor=0f172a" alt="SQLAlchemy 2.0">
  <img src="https://img.shields.io/badge/AWS%20EC2-eu--north--1-1e293b?style=flat-square&labelColor=0f172a" alt="AWS EC2 eu-north-1">
</p>

<p>
  <a href="#overview">Overview</a> &middot;
  <a href="#system-architecture">Architecture</a> &middot;
  <a href="#hardware--wiring">Hardware</a> &middot;
  <a href="#mqtt-topic--acl-contract">MQTT Contract</a> &middot;
  <a href="#security-architecture">Security</a> &middot;
  <a href="#api--web-routes">API</a> &middot;
  <a href="#quick-start">Quick Start</a> &middot;
  <a href="#assessment-alignment">Assessment</a>
</p>

</div>

---

| Field | Details |
| :--- | :--- |
| **Module** | Software Development IoT — Individual CA (2026/2027) |
| **Author** | Roman Korolovych (`SD3B`, Dundalk Institute of Technology) |
| **Student ID** | `D00280847` |
| **Lecturer** | John Loane |
| **Repository** | [github.com/Roman0Korol/iot_ica_roman_korol](https://github.com/Roman0Korol/iot_ica_roman_korol) |
| **Production URL** | [https://mirrorhaven.tech](https://mirrorhaven.tech) |
| **Screencast Walkthrough** | Included in Moodle submission archive (`Mirror_Haven_Screencast_Roman_Korolovych.mp4`) |
| **Documentation** | [System Architecture & Security](docs/architecture.md) &middot; [Architecture Diagram](docs/system_architecture.png) &middot; [Wiring Diagram](docs/fritzing_wiring.png) &middot; [AI Usage Log](AI_Chat_Log.md) |

---

## Overview

**Mirror Haven** mounts behind a two-way vanity mirror and connects physical edge hardware on a **Raspberry Pi 3B+** to a containerized cloud hub running on **AWS EC2 (`eu-north-1`)**.

When a user steps in front of the mirror, the PIR motion sensor triggers the vanity ring light and actuates a coordinated dual-servo rocker switch automatically, dismisses any active wake-up alarm on approach, and streams telemetry over **MQTTS (TLS 1.3)** to the cloud hub for real-time routine analytics and remote browser control.

### Core Capabilities

- **Edge Presence Automation** — PIR sensing (`GPIO 23`) drives auto vanity lighting (`GPIO 25`), fires mutually interlocked ON/OFF rocker servos (`GPIO 12` & `GPIO 13`), applies a `30s` inactivity cooldown, and auto-dismisses active wake-up alarms (`pir_dismissed`).
- **Dual Web Interfaces** — Authenticated **Control Hub** (`/`) for live hardware controls, telemetry logs, and routine metrics, paired with a monochrome OLED **Smart Mirror Kiosk** (`/mirror`) displaying live time, server-cached Open-Meteo weather, and sensor status.
- **Real-Time Stream Analytics** — Processes incoming MQTT sensor events in SQLite via SQLAlchemy 2.0 to compute total motion counts, active presence session durations, and alarm-to-dismissal reaction latency.
- **Defense-in-Depth Security** — Salted Bcrypt authentication, HMAC-SHA256 `HttpOnly` + `Secure` cookies, Let's Encrypt HTTPS (`443`), custom-CA MQTTS (`8883`), directional Mosquitto ACLs, encrypted EBS storage, and zero hardcoded credentials.

---

## System Architecture

Full data flow, network boundaries, and threat surface tables are detailed in [docs/architecture.md](docs/architecture.md).

```mermaid
flowchart LR
    subgraph EDGE["Edge Layer — Raspberry Pi (romanpi.local)"]
        PIR["PIR Motion Sensor\nGPIO 23 (Pin 16)"]
        LED["Vanity LED\nGPIO 25 (Pin 22)"]
        BUZ["Active-Low Buzzer\nGPIO 24 (Pin 18, 3.3V)"]
        SRV["Dual Rocker Servos\nGPIO 12 ON / GPIO 13 OFF\n(Dedicated 5V Pins 2 & 4)"]
        CLIENT["hardware/pi_client.py\npaho-mqtt v2 + gpiozero"]

        PIR --> CLIENT
        CLIENT --> LED
        CLIENT --> BUZ
        CLIENT --> SRV
    end

    subgraph CLOUD["AWS EC2 Ubuntu 24.04 (eu-north-1) — Encrypted EBS + IMDSv2"]
        NGINX["Host Nginx + Snap Certbot\nHTTPS :443 (Let's Encrypt)\nHTTP :80 -> 301 Redirect"]

        subgraph DOCKER["Docker Compose"]
            MOSQ["Eclipse Mosquitto 2\nTLS :8883 | Internal :1883\nallow_anonymous false + ACL"]
            APP["FastAPI + FastMQTT + Jinja2\nBound to 127.0.0.1:8000 only"]
            DB[("SQLite (SQLAlchemy 2.0)\nVolume: sqlite_data")]
        end

        NGINX -->|"127.0.0.1:8000"| APP
        APP <-->|"Internal Bridge :1883"| MOSQ
        APP <--> DB
    end

    CLIENT <-->|"MQTTS :8883 (TLSv1.3 + ca.crt)"| MOSQ
    USER["Browser / Mirror Kiosk (/ & /mirror)"] -->|"HTTPS :443"| NGINX
    APP -.->|"Cached 10m HTTPS"| METEO["Open-Meteo API"]
```

1. **Edge to Cloud** — `hardware/pi_client.py` runs as a persistent `systemd --user` service (`mirror-haven-pi.service` with `Linger=yes`) and publishes sensor telemetry and a retained MQTT Last Will & Testament (`sensors/pi/status`) to `mirrorhaven.tech:8883`.
2. **Cloud Ingestion** — `mirror_haven_fastapi` subscribes to `sensors/+/status` over the internal Docker bridge (`mosquitto:1883`), persists `Reading` records to SQLite (`sqlite_data`), and recomputes routine analytics on demand.
3. **Browser & Actuator Control** — Clients poll `GET /keep_alive` every `1s` over HTTPS (`443`) and issue authenticated `POST /actuators/{device}/{action}` requests, which FastAPI publishes to `actuators/{device}/command`.

---

## Hardware & Wiring

Vector source: [docs/fritzing_wiring.svg](docs/fritzing_wiring.svg) &middot; High-resolution export: [docs/fritzing_wiring.png](docs/fritzing_wiring.png)

<p align="center">
  <img src="docs/fritzing_wiring.png" alt="Mirror Haven Raspberry Pi Direct-to-GPIO Wiring Diagram (No Breadboard)" width="100%">
</p>

### GPIO Pinout (Raspberry Pi 3B+ Rev 1.3 — Direct-to-GPIO, No Breadboard)

| Subsystem | `gpiozero` Device | BCM Pin | Physical Pin | Power & Safety Notes |
| :--- | :--- | :---: | :---: | :--- |
| **PIR Motion Sensor** | `MotionSensor(23)` | `GPIO 23` | Pin 16 | `H` trigger jumper (`3.3V` bypass) -> Pi Pin 1 (`3.3V`, yellow cap on `Center+L`, `VCC` empty), `GND` -> Pi Pin 14 |
| **Wake-Up Alarm** | `Buzzer(24, active_high=False, initial_value=False)` | `GPIO 24` | Pin 18 | `VCC` -> Pi Pin 17 (**`3.3V`**, prevents PNP latch-on), `GND` -> Pi Pin 20; boot-quiet via `gpio=24=op,dh` |
| **Vanity Ring Light** | `LED(25)` | `GPIO 25` | Pin 22 | Anode (`+`) -> `GPIO 25`, Cathode (`-`) -> inline `220 Ohm` resistor -> Pi Pin 25 (`GND`); coupled to switch servos |
| **Switch ON Actuator** | `AngularServo(12, initial_angle=None)` | `GPIO 12` | Pin 32 | Red (`5V`) -> Pi Pin 2 (dedicated `5V`), Brown (`GND`) -> Pi Pin 30 |
| **Switch OFF Actuator** | `AngularServo(13, initial_angle=None)` | `GPIO 13` | Pin 33 | Red (`5V`) -> Pi Pin 4 (dedicated `5V`), Brown (`GND`) -> Pi Pin 34 |

### Hardware Safety Invariants

- **Direct 1-to-1 Header Wiring (Zero Breadboard / Zero Splitters)** — Powering the HC-SR501 PIR from its `H`-pin `3.3V` bypass (Pin 1) frees both `5V` header pins (**Pins 2 & 4**) exclusively for Servo 1 and Servo 2, while all 5 subsystems return to dedicated Pi `GND` pins (`14, 20, 25, 30, 34`; verified `throttled=0x0` under servo actuation).
- **Mutual-Exclusion Interlock & PWM Detach** — In [hardware/hardware.py](hardware/hardware.py), `SmartMirrorHardware` guards servo strokes with a `threading.Lock()`, initializes both servos detached (`initial_angle=None`), drives to `15 deg` (hold `0.45s`), retracts to `SERVO_REST_ANGLE` (default `6 deg`, wait `0.35s`), and calls `.detach()` inside `finally:` to prevent stalling, jitter, or coil burnout.

---

## MQTT Topic & ACL Contract

Mosquitto enforces `allow_anonymous false` and strict directional ACLs defined in [mosquitto/config/acl](mosquitto/config/acl): `mirror_pi` may only publish to `sensors/#` and subscribe to `actuators/#`; `fastapi_server` has the exact inverse.

| Direction | Topic | ACL (`mirror_pi` / `fastapi_server`) | Payload Example |
| :--- | :--- | :---: | :--- |
| Pi -> AWS | `sensors/pi/status` | `write` / `read` | `{"value": 1, "uptime": 360}` _(retained; LWT publishes `0`)_ |
| Pi -> AWS | `sensors/pir/status` | `write` / `read` | `{"value": 1, "timestamp": "2026-12-04T23:30:00Z"}` |
| Pi -> AWS | `sensors/led/status` | `write` / `read` | `{"value": 1, "mode": "auto"}` |
| Pi -> AWS | `sensors/switch/status` | `write` / `read` | `{"value": 1, "servo": "servo_on"}` |
| Pi -> AWS | `sensors/buzzer/status` | `write` / `read` | `{"value": 0, "reason": "pir_dismissed"}` |
| AWS -> Pi | `actuators/led/command` | `read` / `write` | `{"action": "on" \| "off" \| "auto"}` |
| AWS -> Pi | `actuators/switch/command` | `read` / `write` | `{"action": "on" \| "off"}` |
| AWS -> Pi | `actuators/buzzer/command` | `read` / `write` | `{"action": "on" \| "off" \| "alarm"}` |

---

## Security Architecture

| Layer | Data in Transit & Access Control | Data at Rest |
| :--- | :--- | :--- |
| **Edge Device (`romanpi.local`)** | Key-based SSH as non-root user `roman`; outbound-only MQTTS connection (no inbound Pi ports). | Broker password locked in `chmod 600 .env`; broker verified with pinned `ca.crt`. |
| **MQTT Broker (`:8883` / `:1883`)** | External traffic over **TLSv1.3 (`TLS_AES_256_GCM_SHA384`)** on `:8883` with custom CA + SAN cert. `:1883` isolated to internal Docker bridge. | PBKDF2-SHA512 `passwd` and `server.key` owned by UID `1883` (`chmod 600`), git-ignored. |
| **Cloud Host (`AWS EC2`)** | Security Group allows only `22` (admin `/32`), `80`, `443`, and `8883`. Ports `8000` & `1883` closed externally. IMDSv2 required. | Encrypted `20 GiB gp3` EBS root volume; production `.env` `chmod 600`; `.pem` key outside repo. |
| **Web & API (`Nginx` + `FastAPI`)** | Host Nginx terminates Let's Encrypt HTTPS (`443`) and proxies only to `127.0.0.1:8000`. HMAC-SHA256 `HttpOnly` + `Secure` + `SameSite=lax` cookies (`401` on unauthenticated API calls). | Zero hardcoded fallback secrets (`backend/auth.py` fails fast if `SECRET_KEY` or `ADMIN_PASSWORD` are unset). |
| **Database (`SQLite`)** | Local container access only via parameterized SQLAlchemy 2.0 ORM queries (no exposed DB port). | User passwords hashed with salted **Bcrypt** (`pwdlib[bcrypt]`); persisted in Docker volume `sqlite_data`. |

---

## API & Web Routes

Interactive OpenAPI documentation is available at `/docs`. All dashboard, kiosk, polling, actuator, and `/api/*` endpoints require an authenticated session cookie.

| Method | Path | Auth | Description |
| :--- | :--- | :---: | :--- |
| `GET`, `POST` | `/login` | Public | Render login view and issue signed `HttpOnly` session cookie |
| `GET` | `/logout` | Public | Clear session cookie and redirect to `/login` |
| `GET` | `/` | Required | Render Control Hub dashboard |
| `GET` | `/mirror` | Required | Render monochrome OLED Smart Mirror Kiosk |
| `GET` | `/keep_alive` | Required | Live heartbeat returning Pi online state, hardware states, and analytics |
| `POST` | `/actuators/{device}/{action}` | Required | Publish command to `led` (`on`/`off`/`auto`), `switch` (`on`/`off`), or `buzzer` (`on`/`off`/`alarm`) |
| `GET`, `POST` | `/api/users` | Required | List users (`UserResponse`) or register a new user (`UserCreate`) |
| `GET`, `POST` | `/api/readings` | Required | Query recent telemetry readings or insert a reading |
| `DELETE` | `/api/readings/{reading_id}` | Required | Delete a stored telemetry reading (`204 No Content`) |
| `GET` | `/api/analytics` | Required | Compute real-time routine analytics (`RoutineAnalytics`) |
| `GET` | `/api/weather` | Required | Return server-cached Open-Meteo forecast (`10m` TTL with stale fallback) |

---

## Quick Start

### Prerequisites

- Python `3.13+` and [`uv`](https://docs.astral.sh/uv/)
- Docker & Docker Compose (for the full FastAPI + Mosquitto stack)
- Raspberry Pi 3B+ with `gpiozero` / `rpi-lgpio` (optional — Windows/macOS verification uses `gpiozero`'s `MockFactory`)

### 1. Local Development (FastAPI + SQLite)

```bash
# Clone and enter the repository
git clone https://github.com/Roman0Korol/iot_ica_roman_korol.git
cd iot_ica_roman_korol

# Create your local environment file and populate required secrets
cp .env.example .env

# Install dependencies and start the development server
uv sync
uv run python -m uvicorn main:app --reload --port 8000
```

> [!NOTE]
> If no local Mosquitto broker is running, FastAPI starts in standalone HTTP mode so `/login`, `/`, `/mirror`, `/docs`, and SQLite (`./data/readings.db`) work immediately.

### 2. Cloud Stack (Docker Compose)

```bash
# Ensure .env, mosquitto/config/passwd, and mosquitto/certs/ are provisioned
docker compose up -d --build
```

`docker-compose.yml` binds `fastapi_app` strictly to `127.0.0.1:8000` (behind host Nginx + Snap Certbot on `443`) and exposes only TLS port `8883` on `mosquitto`.

### 3. Raspberry Pi Edge Client

```bash
# On the Raspberry Pi (with .env, certs/ca.crt, and rpi-lgpio installed in the Pi venv)
uv run python hardware/pi_client.py
```

> [!NOTE]
> `rpi-lgpio` is Raspberry Pi-only and intentionally omitted from `pyproject.toml` so `uv sync` works cleanly on Windows/x86_64 Docker hosts; install it directly on the Pi (or via `python3-lgpio` / `--system-site-packages`).

<details>
<summary><strong>Environment Variables Reference (<code>.env.example</code>)</strong></summary>

| Variable | Scope | Description |
| :--- | :--- | :--- |
| `SECRET_KEY` | Cloud | 64-char hex signing key for HMAC-SHA256 session cookies (required) |
| `ADMIN_USERNAME` | Cloud | Initial seeded dashboard username |
| `ADMIN_EMAIL` | Cloud | Initial seeded admin email |
| `ADMIN_PASSWORD` | Cloud | Initial seeded admin password, stored as Bcrypt hash (required) |
| `SQLALCHEMY_DATABASE_URL` | Cloud | SQLite path (default `sqlite:///./data/readings.db`) |
| `MQTT_HOST` / `MQTT_PORT` | Cloud | Internal Mosquitto hostname (`mosquitto`) and bridge port (`1883`) |
| `MQTT_USERNAME` / `MQTT_PASSWORD` | Cloud | Broker credentials for `fastapi_server` |
| `WEATHER_LAT` / `WEATHER_LON` / `WEATHER_CITY` | Cloud | Coordinates and city label for Open-Meteo `/mirror` forecast |
| `PI_MQTT_HOST` / `PI_MQTT_PORT` | Edge | Public broker domain (`mirrorhaven.tech`) and TLS port (`8883`) |
| `PI_MQTT_USERNAME` / `PI_MQTT_PASSWORD` | Edge | Broker credentials for `mirror_pi` |
| `PI_MQTT_TLS_CA` | Edge | Path to broker CA certificate (`./certs/ca.crt`) |

</details>

---

## Project Structure

```text
iot_ica_roman_korol/
├── backend/
│   ├── analytics.py          # Real-time routine & alarm latency analytics (MLO3)
│   ├── auth.py               # Bcrypt hashing (pwdlib) & HMAC-SHA256 session cookies
│   ├── database.py           # SQLAlchemy 2.0 engine and get_db() dependency
│   ├── models.py             # User and Reading ORM models
│   ├── schemas.py            # Pydantic v2 request/response models
│   └── weather.py            # Open-Meteo 10-minute cached weather client
├── docs/
│   ├── architecture.md       # Full architecture, data flow & security specification
│   ├── system_architecture.png # High-resolution cloud, MQTT & edge system diagram
│   ├── fritzing_wiring.png   # High-resolution direct-to-GPIO wiring diagram (no breadboard)
│   └── fritzing_wiring.svg   # Vector wiring diagram source
├── frontend/
│   ├── static/
│   │   ├── css/              # Graphite Dark Hub (main.css) & OLED Mirror (mirror.css)
│   │   └── js/               # Polling & hardware controls (main.js, mirror.js)
│   └── templates/            # Jinja2 templates (layout, login, index, mirror, error)
├── hardware/
│   ├── hardware.py           # SmartMirrorHardware (gpiozero + servo interlock)
│   └── pi_client.py          # Raspberry Pi MQTTS (:8883) & edge automation loop
├── mosquitto/
│   └── config/
│       ├── mosquitto.conf    # TLS :8883 + internal :1883, allow_anonymous false
│       └── acl               # Least-privilege topic ACLs (mirror_pi / fastapi_server)
├── ai_chat_transcripts/      # Redacted full session transcripts linked from AI_Chat_Log.md
├── AI_Chat_Log.md            # Chronological Generative AI usage declaration & index
├── Dockerfile                # Python 3.14-slim + uv production container
├── docker-compose.yml        # FastAPI + Eclipse Mosquitto orchestration
├── main.py                   # FastAPI + FastMQTT application entrypoint
├── pyproject.toml            # Python 3.13+ dependencies managed via uv
└── .env.example              # Safe environment configuration template
```

---

## Assessment Alignment

<details open>
<summary><strong>Module Learning Outcomes & Marking Criteria</strong></summary>

| Criterion / Outcome | Specification Requirement | Mirror Haven Implementation |
| :--- | :--- | :--- |
| **MLO1: Remote Monitoring** | Hardware + software for remote environment monitoring | PIR presence, LED, servo switch, and Pi heartbeat streamed over MQTTS to AWS |
| **MLO2: Prototyping & UI** | Hardware prototype and monitoring user interface | Raspberry Pi 3B+ direct-to-GPIO prototype + Control Hub (`/`) and OLED Mirror Kiosk (`/mirror`) |
| **MLO3: Real-Time Streams** | Process live data streams to extract insight | `sensors/+/status` ingestion, auto vanity/alarm rules, and live routine latency analytics |
| **MLO4: Secure IoT Server** | Cloud IoT server with secure authentication | FastAPI + SQLAlchemy 2.0 with salted Bcrypt, HMAC `HttpOnly`/`Secure` cookies, `401` guards |
| **Pub-Sub Service (10%)** | Self-hosted Mosquitto broker with auth & ACLs | Containerized Eclipse Mosquitto 2 with `allow_anonymous false`, `passwd`, and directional ACLs |
| **Cloud Deployment (10%)** | AWS deployment with Docker Compose & custom domain | AWS EC2 (`eu-north-1`), Docker Compose, host Nginx + Let's Encrypt HTTPS at `mirrorhaven.tech` |
| **Security (15%)** | Data in transit and at rest hardening | TLS 1.3 HTTPS & MQTTS (`8883`), encrypted EBS, `chmod 600` `.env`/keys, closed internal ports |
| **Architecture & Wiring (10%)** | System architecture & updated wiring diagram | [docs/architecture.md](docs/architecture.md) and [docs/fritzing_wiring.png](docs/fritzing_wiring.png) |
| **Version Control & AI Log** | Clean Chris Beams Git history & AI acknowledgment | Imperative commit history, zero committed secrets, [AI_Chat_Log.md](AI_Chat_Log.md) + transcripts |

</details>
