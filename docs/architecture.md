# Mirror Haven — System Architecture & Security Design

| Project | Author | Production Domain | AWS Region |
| :--- | :--- | :--- | :--- |
| Mirror Haven — Smart IoT Vanity Mirror | Roman Korolovych (`SD3B`, `D00280847`) | [https://mirrorhaven.tech](https://mirrorhaven.tech) | `eu-north-1` (Stockholm) |

---

## 1. System Architecture & Data Flow

High-resolution diagram: [system_architecture.png](./system_architecture.png)

![Mirror Haven System Architecture & Data Flow](./system_architecture.png)

### How the Pieces Connect

`mirrorhaven.tech` resolves to a single **AWS EC2** instance with **two independent entry points**:

- **IoT Door (`:8883` MQTTS):** The Raspberry Pi connects directly to the **Mosquitto** container over TLS 1.3. Host Nginx never touches MQTT traffic.
- **Internal Backplane (`:1883` Docker Bridge):** **Mosquitto** and **FastAPI** talk directly over a private Docker network (blocked externally). FastAPI reads/writes **SQLite** on a Docker volume.
- **Web Door (`:443` HTTPS):** Browsers and the Mirror Kiosk connect to **Host Nginx** (Let's Encrypt TLS), which reverse-proxies over loopback to **FastAPI** (`127.0.0.1:8000`).

### Runtime Behaviour

**Edge Automation (`hardware/pi_client.py`)**
- Runs persistently via `systemd --user` (`mirror-haven-pi.service`, `Linger=yes`) with an outbound-only TLS link to `:8883`.
- On PIR motion (`GPIO 23`), publishes `sensors/pir/status`, dismisses any active alarm (`reason: "pir_dismissed"`), and in `auto` mode switches on the LED (`GPIO 25`) and ON servo (`GPIO 12`).
- After `30s` idle (`LED_AUTO_TIMEOUT`), turns off the LED and fires the OFF servo (`GPIO 13`).
- Sends a retained `30s` heartbeat plus an MQTT **Last Will & Testament (LWT)** (`{"value": 0}`) on `sensors/pi/status`.

**Cloud Ingestion & Analytics (`main.py`, `backend/`)**
- Subscribes to `sensors/+/status`, updates live in-memory state, and stores `Reading` rows in SQLite (`sqlite_data:/app/data/readings.db`) via SQLAlchemy 2.0.
- Recomputes four live metrics (`backend/analytics.py`): total motion events, active session duration (`<= 60s` gaps), alarm-to-PIR reaction latency, and last-seen UTC timestamp.
- `backend/weather.py` caches Open-Meteo forecasts for `10 min` behind an `asyncio.Lock` and serves the last valid forecast (`stale: true`) on upstream errors.

**Web Control Hub (`/`) & Mirror Kiosk (`/mirror`)**
- Both require a signed session cookie (`mirror_haven_session`) and poll `GET /keep_alive` every `1s`.
- `/` reloads `GET /api/readings?limit=20` when hardware state changes and dispatches commands via `POST /actuators/{device}/{action}`.
- `/mirror` refreshes `GET /api/weather` every `10 min` and dims after `60s` without motion (paused while alarming) for OLED burn-in protection.

---

## 2. MQTT Topics & Access Control

Mosquitto enforces `allow_anonymous false` and strict directional isolation in [mosquitto/config/acl](../mosquitto/config/acl):

- **`mirror_pi`** — `write sensors/#`, `read actuators/#`
- **`fastapi_server`** — `read sensors/#`, `write actuators/#`

| Direction | Topic | Delivery | Example JSON Payload |
| :--- | :--- | :--- | :--- |
| Pi → Cloud | `sensors/pi/status` | QoS 1, **retained** | `{"value": 1, "uptime": 360}` *(LWT & shutdown send `0`)* |
| Pi → Cloud | `sensors/pir/status` | QoS 1 | `{"value": 1, "timestamp": "2026-12-07T07:30:12Z"}` |
| Pi → Cloud | `sensors/led/status` | QoS 1 | `{"value": 1, "mode": "auto"}` |
| Pi → Cloud | `sensors/switch/status` | QoS 1 | `{"value": 1, "servo": "servo_on"}` |
| Pi → Cloud | `sensors/buzzer/status` | QoS 1 | `{"value": 0, "reason": "pir_dismissed"}` |
| Cloud → Pi | `actuators/led/command` | QoS 0 | `{"action": "on" \| "off" \| "auto"}` |
| Cloud → Pi | `actuators/switch/command` | QoS 0 | `{"action": "on" \| "off"}` |
| Cloud → Pi | `actuators/buzzer/command` | QoS 0 | `{"action": "alarm" \| "on" \| "off"}` |

### Example Live Traffic Sequence

```text
sensors/pi/status          {"value": 1, "uptime": 0}
actuators/buzzer/command   {"action": "alarm"}
sensors/buzzer/status      {"value": 1, "reason": "alarm"}
sensors/pir/status         {"value": 1, "timestamp": "2026-12-07T07:30:12.481920Z"}
sensors/buzzer/status      {"value": 0, "reason": "pir_dismissed"}
sensors/led/status         {"value": 1, "mode": "auto"}
sensors/switch/status      {"value": 1, "servo": "servo_on"}
```

---

## 3. Network Ports & Security Architecture

### Port Exposure Map

| Port | Service | Exposure | Protection |
| :---: | :--- | :--- | :--- |
| **`443`** | Host Nginx | Public (EC2 SG) | HTTPS (TLS 1.2/1.3, Let's Encrypt via Snap Certbot) |
| **`80`** | Host Nginx | Public (EC2 SG) | Permanent `301` redirect to HTTPS + ACME challenges |
| **`8883`** | Mosquitto (Docker) | Public (EC2 SG) | MQTTS (TLS 1.3 `AES-256-GCM`, custom CA + ACL) |
| **`22`** | OpenSSH | Restricted (EC2 SG) | Admin `/32` IP allowlist, key-based auth only |
| **`8000`** | FastAPI (Docker) | Loopback (`127.0.0.1`) | Host Nginx proxy only; blocked externally |
| **`1883`** | Mosquitto (Docker) | Docker bridge only | `fastapi_app` container only; not published to host |
| *None* | Raspberry Pi | Outbound only | Zero inbound ports; initiates TLS connection to `:8883` |

### Defense-in-Depth Summary

| Layer | Data in Transit & Access Control | Data at Rest |
| :--- | :--- | :--- |
| **Edge Pi (`romanpi.local`)** | Key-based SSH (`roman`, sudo password required); outbound MQTTS (`:8883`) pinned to `ca.crt`. | Broker password in `chmod 600 ~/mirror-haven/.env` (untracked in Git). |
| **MQTT Broker (Mosquitto 2)** | TLS 1.3 on `:8883` with SAN cert (`mirrorhaven.tech`, `www.mirrorhaven.tech`); `:1883` private to Docker; `allow_anonymous false` + ACL. | `passwd` (PBKDF2-SHA512) and `server.key` owned by UID `1883` (`chmod 600`, git-ignored). |
| **AWS EC2 Host** | `eu-north-1` Security Group allows only `22` (`/32`), `80`, `443`, `8883`; IMDSv2 enforced (`HttpTokens=required`). | Encrypted `20 GiB gp3` EBS root volume; production `.env` set to `chmod 600`. |
| **Web & API (Nginx + FastAPI)** | Let's Encrypt HTTPS (`:443`) → loopback `127.0.0.1:8000`. All routes require HMAC-SHA256 `HttpOnly` + `Secure` + `SameSite=lax` cookie (`401` on unauthenticated API calls). | Zero hardcoded fallback secrets (`backend/auth.py` fails fast if env vars are unset). |
| **Database (SQLite)** | Local container access only via parameterized SQLAlchemy 2.0 ORM queries (no network DB port). | User passwords hashed with salted **Bcrypt** (`pwdlib[bcrypt]`); persisted in Docker volume `sqlite_data` on encrypted EBS. |

---

## 4. Hardware Wiring & Safety Design

Vector source: [fritzing_wiring.svg](./fritzing_wiring.svg) | High-resolution PNG: [fritzing_wiring.png](./fritzing_wiring.png)

![Mirror Haven Updated Fritzing Wiring Diagram](./fritzing_wiring.png)

### GPIO Pinout (Raspberry Pi 3B+ Rev 1.3 — Direct-to-GPIO, No Breadboard)

| Subsystem | `gpiozero` Device | BCM Pin | Physical Pin | Power & Ground Wiring |
| :--- | :--- | :---: | :---: | :--- |
| **PIR Motion Sensor** | `MotionSensor(23)` | `GPIO 23` | Pin 16 | `H` trigger jumper pin (`3.3V` bypass) → Pi Pin 1 (`3.3V`, yellow cap on `Center+L`, regular `VCC` left empty), `GND` → Pi Pin 14 |
| **3-Pin Active-Low Buzzer** | `Buzzer(24, active_high=False, initial_value=False)` | `GPIO 24` | Pin 18 | `VCC` → **`3.3V`** (Pi Pin 17, prevents PNP latch-on), `GND` → Pi Pin 20; boot-quiet via `gpio=24=op,dh` in `/boot/firmware/config.txt` |
| **Vanity Indicator LED** | `LED(25)` | `GPIO 25` | Pin 22 | Anode (`+`, long leg) → GPIO 25, Cathode (`-`, short leg) → inline `220 Ω` resistor (insulated) → Pi Pin 25 (`GND`) |
| **Servo 1 (Switch ON)** | `AngularServo(12, initial_angle=None)` | `GPIO 12` | Pin 32 | Red (`5V`) → Pi Pin 2 (dedicated `5V`), Brown (`GND`) → Pi Pin 30 |
| **Servo 2 (Switch OFF)** | `AngularServo(13, initial_angle=None)` | `GPIO 13` | Pin 33 | Red (`5V`) → Pi Pin 4 (dedicated `5V`), Brown (`GND`) → Pi Pin 34 |

### Hardware Safety Invariants

- **Direct 1-to-1 Header Wiring (Zero Breadboard / Zero Splitters):** Powering the HC-SR501 PIR through its `H`-pin `3.3V` bypass (Pin 1) frees both `5V` header pins (**Pins 2 & 4**) exclusively for Servo 1 and Servo 2, while every subsystem returns to its own dedicated Pi `GND` pin (`14, 20, 25, 30, 34`; verified `throttled=0x0` under servo actuation).
- **Active-Low Buzzer Level & Boot Safety:** Powering the 3-pin active-low buzzer from `3.3V` (Pin 17) ensures a `3.3V` GPIO HIGH cleanly turns off its PNP driver transistor without latching on, and `gpio=24=op,dh` in `/boot/firmware/config.txt` drives `GPIO 24` HIGH at bootloader time to prevent boot buzzing.
- **Servo Mutual-Exclusion Interlock & Anti-Burnout (`hardware/hardware.py`):** Both servos initialize detached (`initial_angle=None`) and share a `threading.Lock()` so only one can actuate at a time. Each press detaches the opposing servo, drives to `15°` (hold `0.45s`), retracts to `SERVO_REST_ANGLE` (default `6°`, wait `0.35s`), and calls `.detach()` on both servos inside `finally:` to prevent PWM jitter and coil burnout.
