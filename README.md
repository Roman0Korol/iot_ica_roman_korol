# 🪞 Mirror Haven — Smart IoT Vanity & Routine Mirror

**Module:** Software Development IoT (Individual CA — 2026/2027)  
**Author:** Roman Korolovych (`SD3B`, Dundalk Institute of Technology)  
**Student ID:** D00280847 
**Lecturer:** John Loane  
**GitHub Repository:** [https://github.com/Roman0Korol/iot_ica_roman_korol](https://github.com/Roman0Korol/iot_ica_roman_korol)  
**AWS Production URL:** [https://mirrorhaven.tech](https://mirrorhaven.tech) 
**Screencast Walkthrough:** 

---

## 🎯 Alignment with I-CA Learning Outcomes & Marking Scheme

| CA Criterion / Outcome | Specification Requirement | Mirror Haven Implementation |
| :--- | :--- | :--- |
| **MLO1: Remote Monitoring** | Combination of hardware and software for remote monitoring | PIR presence sensor + vanity state streaming live status to AWS via MQTT |
| **MLO2: Prototyping & UI** | Hardware prototype and user interface to monitor environment | Raspberry Pi 3B+ edge sensors/actuators + dual Bootstrap 5 (`/`) & Mirror Kiosk (`/mirror`) UI |
| **MLO3: Real-Time Streams** | Process real-time data streams to extract information | Streaming telemetry on `sensors/+/status`, automated vanity rules, routine session tracking |
| **MLO4: Secure IoT Server** | Design and deploy IoT server with secure user login | FastAPI + SQLAlchemy 2.0 with bcrypt hashing, `HttpOnly` cookies, protected routes |
| **Mosquitto Pub-Sub (10%)** | Self-hosted Mosquitto MQTT broker with auth & ACLs | Eclipse Mosquitto on Docker with `allow_anonymous false`, password file, and isolated ACLs |
| **Cloud Deployment (10%)** | Hosted on AWS with Docker Compose and custom domain | Docker Compose (`fastapi_app`, `mosquitto`) behind host Nginx + Certbot HTTPS |
| **Security at Rest/Transit (15%)** | 4-layer security protecting devices, MQTT, DB, and web | TLS 1.3 HTTPS, MQTTS (8883), untracked `.env`, locked SQLite Docker volume |
| **Version Control (10%)** | Professional Git usage adhering to Chris Beams standards | Clean imperative commit history, zero secrets committed, full repo structure |

---

## 📖 Project Overview

**Mirror Haven** is a full-stack IoT Smart Mirror and Automated Morning Routine system built around a **Raspberry Pi 3B+** edge controller and a cloud-hosted **FastAPI + Eclipse Mosquitto + SQLAlchemy 2.0** platform deployed on **AWS** via **Docker Compose** and **Nginx HTTPS**.

Designed to mount behind a two-way vanity mirror, **Mirror Haven** senses when a user steps in front of the glass, illuminates the vanity lighting automatically, tracks daily mirror routine metrics in real time, sounds scheduled morning wake-up alarms that silence when the user walks up to the mirror, and uses a **coordinated pair of servo motors** to physically actuate a mechanical ON/OFF switch.

---

##  Hardware Architecture (Raspberry Pi 3B+ Rev 1.3)

All edge hardware is managed asynchronously using `gpiozero` (`rpi-lgpio` backend) and `paho-mqtt`:

| Subsystem | `gpiozero` Device | BCM Pin | Physical Pin | Role in Mirror Haven |
| :--- | :--- | :---: | :---: | :--- |
| **Presence Sensor** | `MotionSensor(23)` | `GPIO 23` | Pin 16 | Detects user presence at the mirror; triggers auto vanity lighting, silences wake-up alarms, and streams telemetry to AWS. |
| **Wake-Up Alarm** | `Buzzer(24, active_high=False)` | `GPIO 24` | Pin 18 | 3-pin active-low audible alarm (`3.3V` VCC) for scheduled wake-up routines and manual dashboard alerts. |
| **Vanity Ring Light** | `LED(25)` | `GPIO 25` | Pin 22 | Mirror illumination supporting edge `auto` mode (with 30s inactivity cooldown) and cloud manual override (`on`/`off`). |
| **Switch ON Actuator** | `AngularServo(12)` | `GPIO 12` | Pin 32 | Presses the **ON** side of the physical rocker switch, then retracts to `0°` and detaches PWM (`detach()`). |
| **Switch OFF Actuator** | `AngularServo(13)` | `GPIO 13` | Pin 33 | Presses the **OFF** side of the physical rocker switch with mutual-exclusion interlock against Servo 1. |

---

##  System & Cloud Architecture

Detailed architecture, data flow, hardware wiring, and security-at-rest/in-transit tables are documented in [docs/architecture.md](docs/architecture.md).

```mermaid
flowchart LR
    subgraph Pi["Raspberry Pi (romanpi.local)"]
        PIR["PIR Sensor (GPIO 23)"]
        LED["Vanity LED (GPIO 25)"]
        BUZ["Active-Low Buzzer (GPIO 24, 3.3V)"]
        SRV["Dual Servos (GPIO 12 & 13, 5V Row 26)"]
        DAEMON["hardware/pi_client.py\npaho-mqtt v2 + gpiozero"]
        PIR --> DAEMON
        DAEMON --> LED
        DAEMON --> BUZ
        DAEMON --> SRV
    end

    subgraph AWS["AWS EC2 Ubuntu 24.04 (eu-north-1) — Encrypted EBS + IMDSv2"]
        NGINX["Host Nginx + Certbot\nHTTPS :443 (Let's Encrypt)"]
        subgraph DOCKER["Docker Compose"]
            MOSQ["Eclipse Mosquitto 2\nTLS :8883 | Internal :1883\nallow_anonymous false + ACL"]
            FASTAPI["FastAPI + FastMQTT + Jinja2\n127.0.0.1:8000 only"]
            DB[("SQLite + SQLAlchemy 2.0\nDocker Volume: sqlite_data")]
        end
        NGINX -->|"127.0.0.1:8000"| FASTAPI
        FASTAPI <-->|"Internal :1883"| MOSQ
        FASTAPI <--> DB
    end

    DAEMON <-->|"MQTTS :8883 (TLSv1.3 + ca.crt)"| MOSQ
    USER["User Browser / Mirror Kiosk (/ & /mirror)"] -->|"HTTPS :443"| NGINX
```

---

##  MQTT Topic Contract

| Direction | Topic Pattern | Example Payload | Description |
| :--- | :--- | :--- | :--- |
| **Pi $\rightarrow$ AWS** | `sensors/pir/status` | `{"value": 1, "timestamp": "..."}` | PIR motion state (`1` = detected, `0` = clear) |
| **Pi $\rightarrow$ AWS** | `sensors/led/status` | `{"value": 1, "mode": "auto"}` | Vanity LED state and control mode |
| **Pi $\rightarrow$ AWS** | `sensors/switch/status` | `{"value": 1, "servo": "servo_on"}` | Rocker switch state after dual-servo actuation |
| **Pi $\rightarrow$ AWS** | `sensors/buzzer/status` | `{"value": 0, "reason": "pir_dismissed"}` | Active-low buzzer alarm status |
| **Pi $\rightarrow$ AWS** | `sensors/pi/status` | `{"value": 1, "uptime": 120}` | Pi online heartbeat + MQTT Last Will & Testament (`retain=True`) |
| **AWS $\rightarrow$ Pi** | `actuators/led/command` | `{"action": "on" \| "off" \| "auto"}` | Set vanity light state or mode |
| **AWS $\rightarrow$ Pi** | `actuators/switch/command` | `{"action": "on" \| "off"}` | Trigger Servo 1 (`on`) or Servo 2 (`off`) stroke |
| **AWS $\rightarrow$ Pi** | `actuators/buzzer/command` | `{"action": "on" \| "off" \| "alarm"}` | Trigger or silence the wake-up buzzer |

---

## 🔒 Security Model (At Rest & In Transit)

1. **Web Authentication**: Salted Bcrypt password hashing (`pwdlib`) + HMAC-SHA256 signed `HttpOnly` / `Secure` / `SameSite=lax` session cookies protecting `/`, `/mirror`, `/keep_alive`, `/actuators/*`, and `/api/*`. Fail-fast `.env` validation (zero hardcoded fallback secrets).
2. **MQTT Broker Hardening**: `allow_anonymous false`, PBKDF2-SHA512 hashed `passwd` (`chown 1883:1883`, `chmod 600`), and directional `acl` isolating `mirror_pi` and `fastapi_server`.
3. **Encryption in Transit**: HTTPS (TLS 1.2/1.3) via host Nginx + Let's Encrypt Certbot (`mirrorhaven.tech`) and MQTTS (TLSv1.3 on port `8883`) verified by `ca.crt`.
4. **Secret Isolation & Data at Rest**: All credentials live in untracked `chmod 600 .env` files; SQLite persists in an isolated Docker volume (`sqlite_data`) on an encrypted `20 GiB gp3` EC2 EBS volume with IMDSv2 enforced.

---

## 🚀 Running the Project Locally

### 1. Configure Local Environment (`.env`)
Make sure your local `.env` configuration file exists in the root folder:

```powershell
# Copy template to .env if you haven't already
Copy-Item .env.example .env
```

> [!NOTE] Environment & Database
> - Set `SECRET_KEY`, `ADMIN_USERNAME`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD` in `.env` .
> - SQLite database is automatically created at `./data/readings.db` on first run.

---

### 2. Install Dependencies & Start the Server

From the `iot_ica_roman_korol` folder:

```powershell
# Sync project dependencies
uv sync

# Launch the FastAPI web server with hot-reload
uv run python -m uvicorn main:app --reload --port 8000
```

> [!TIP] Standalone HTTP Mode
> If the local Mosquitto broker is not currently running, the server gracefully runs in **HTTP-only mode**, so you can develop and test the web dashboard, login, and database routes immediately.

---

### 3. Open in Browser

- 🔐 **Sign In**: [http://127.0.0.1:8000/login](http://127.0.0.1:8000/login)
- 🎛️ **Control Dashboard**: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- 🪞 **Smart Mirror Kiosk Overlay**: [http://127.0.0.1:8000/mirror](http://127.0.0.1:8000/mirror)
- 📚 **Interactive API Docs (Swagger)**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

*(Live production deployment runs on AWS EC2 `eu-north-1` at [https://mirrorhaven.tech](https://mirrorhaven.tech); see [docs/architecture.md](docs/architecture.md) for the full cloud & security layout.)*

---

## 📂 Repository Structure

```text
iot_ica_roman_korol/
├── backend/                 # FastAPI Backend, Database & Cloud Modules
│   ├── database.py          # SQLAlchemy 2.0 engine and get_db() dependency
│   ├── models.py            # SQLAlchemy 2.0 User and Reading ORM models
│   ├── schemas.py           # Pydantic v2 validation schemas
│   ├── auth.py              # Bcrypt password hashing & HMAC session auth
│   ├── analytics.py         # Real-time routine stream processing (MLO3)
│   └── weather.py           # Open-Meteo cached weather client
├── mosquitto/               # Self-hosted Eclipse Mosquitto config & ACLs
├── frontend/                # Web UI (Jinja2 Templates & Static Assets)
│   ├── static/              # Graphite Dark Hub + OLED Mirror CSS & JS
│   └── templates/           # Jinja2 HTML views (Dashboard, Mirror Kiosk, Login)
├── hardware/                # Raspberry Pi Edge Controller
│   ├── hardware.py          # SmartMirrorHardware (gpiozero + servo interlock)
│   └── pi_client.py         # MQTTS (:8883) + GPIO edge client
├── docs/                    # Architecture doc & updated Fritzing sketch
│   └── architecture.md      # System architecture, data flow & security model
├── main.py                  # FastAPI + FastMQTT cloud application entrypoint
├── docker-compose.yml       # Orchestrates FastAPI and Mosquitto
├── Dockerfile               # Python 3.14 + uv container image
├── pyproject.toml           # uv project dependencies
└── .env.example             # Safe template for required environment variables
```
