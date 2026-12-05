# Mirror Haven — System Architecture & Security Design

**Project:** Mirror Haven — Smart IoT Vanity & Routine Mirror  
**Author:** Roman Korolovych (`SD3B`, `D00280847`)  
**Production Domain:** [https://mirrorhaven.tech](https://mirrorhaven.tech)  
**AWS Region:** Europe (Stockholm) `eu-north-1`

---

## 1. End-to-End System Architecture & Data Flow

```mermaid
flowchart LR
    subgraph EDGE["Edge Layer — Raspberry Pi (romanpi.local)"]
        PIR["PIR Motion Sensor\nGPIO 23 (Pin 16)"]
        LED["Vanity LED\nGPIO 25 (Pin 22)"]
        BUZ["3-Pin Active-Low Buzzer\nGPIO 24 (Pin 18, 3.3V)"]
        SRV["Dual Rocker Servos\nGPIO 12 ON / GPIO 13 OFF\n(Isolated 5V Row 26)"]
        CLIENT["hardware/pi_client.py\npaho-mqtt v2 + gpiozero\n(mirror-haven-pi.service)\nchmod 600 .env + ca.crt"]

        PIR -->|"Motion edges"| CLIENT
        CLIENT -->|"Auto/Manual"| LED
        CLIENT -->|"Alarm / PIR dismiss"| BUZ
        CLIENT -->|"Interlocked stroke + detach()"| SRV
    end

    subgraph CLOUD["AWS EC2 Ubuntu 24.04 (eu-north-1) — Encrypted 20 GiB EBS gp3 + IMDSv2"]
        NGINX["Host Nginx 1.24 + Snap Certbot\nHTTPS :443 (Let's Encrypt TLS)\nHTTP :80 -> 301 Redirect"]

        subgraph DOCKER["Docker Compose (Private Bridge Network)"]
            MOSQ["Eclipse Mosquitto 2\nPublic TLS :8883 (mirror_pi)\nInternal :1883 (fastapi_server)\nallow_anonymous false + ACL"]
            APP["FastAPI + FastMQTT + Jinja2\nBound to 127.0.0.1:8000 only\nBcrypt + HMAC Cookies\nReal-Time Routine Analytics"]
            DB[("SQLite (SQLAlchemy 2.0)\nDocker Volume: sqlite_data\n/app/data/readings.db")]
        end

        NGINX -->|"Loopback HTTP\n127.0.0.1:8000\nX-Forwarded-Proto"| APP
        APP <-->|"Internal Docker Bridge :1883\nAuth: fastapi_server\nRead sensors/# | Write actuators/#"| MOSQ
        APP <-->|"ORM Read/Write"| DB
    end

    CLIENT <-->|"MQTTS :8883 (TLSv1.3 AES-256-GCM)\nAuth: mirror_pi + ca.crt\nWrite sensors/# | Read actuators/#"| MOSQ
    USER["User Browser / Mirror Kiosk\n(/, /mirror, /api/*)"] -->|"HTTPS :443 (TLS 1.2/1.3)\nHttpOnly + Secure + SameSite=lax Cookie"| NGINX
    APP -.->|"HTTPS :443\n10-min Cached Forecast"| METEO["Open-Meteo Weather API"]
```

### Data Flow Summary
1. **Sensing & Edge Automation (`Pi` → `AWS`)**:
   - When the PIR sensor (`GPIO 23`) detects presence, `hardware/pi_client.py` publishes `sensors/pir/status` over **MQTTS (`mirrorhaven.tech:8883`, TLSv1.3)**.
   - In `auto` mode, the Pi turns on the vanity LED (`GPIO 25`) and fires **Servo 1 (`GPIO 12`)** to physically press the ring-light rocker switch ON (then retracts to `0°` and calls `.detach()`). If a wake-up alarm is sounding on the active-low buzzer (`GPIO 24`), presence automatically silences it (`reason: "pir_dismissed"`).
   - After `30s` with no motion, the Pi turns the vanity LED off and fires **Servo 2 (`GPIO 13`)** to switch the ring light OFF.
   - A periodic `30s` heartbeat and an MQTT **Last Will & Testament (LWT)** on `sensors/pi/status` keep the dashboard's online/offline indicator accurate even if the Pi loses power or Wi-Fi.
2. **Cloud Ingestion, Processing & Storage (`Mosquitto` → `FastAPI` → `SQLite`)**:
   - `mirror_haven_fastapi` subscribes to `sensors/+/status` over the private internal Docker bridge (`mosquitto:1883`).
   - Incoming sensor events update in-memory live state, persist timestamped `Reading` rows via SQLAlchemy 2.0 into the `sqlite_data` Docker volume, and recompute real-time routine analytics (`total_motion_events`, `active_session_seconds`, `last_alarm_latency_seconds`, `last_seen_timestamp`).
3. **Web Control Hub & Smart Mirror Kiosk (`Browser` ↔ `Nginx` ↔ `FastAPI`)**:
   - Authenticated users access the Control Hub (`/`) and OLED Mirror Kiosk (`/mirror`) over **HTTPS (`443`)**.
   - Client JavaScript polls `GET /keep_alive` every `1s` (and refreshes `GET /api/readings?limit=20` on state change) while `/mirror` fetches server-cached Open-Meteo forecasts via `GET /api/weather`.
   - Clicking an actuator control sends `POST /actuators/{device}/{action}` (`led`, `switch`, or `buzzer`), which publishes to `actuators/{device}/command` over Mosquitto to the Pi.

---

## 2. Security Architecture (Data in Transit & Data at Rest)

Every layer of Mirror Haven follows least-privilege access and zero-default-credential hardening:

| Layer / Threat Surface | Data in Transit / Access Control | Data at Rest |
| :--- | :--- | :--- |
| **1. IoT Edge Device (`romanpi.local`)** | Key-based SSH authentication as non-root user `roman` (sudo requires password); outbound-only connection to `mirrorhaven.tech:8883` (no inbound ports opened on Pi). | Broker password stored strictly in `chmod 600 ~/mirror-haven/.env` (untracked in Git); CA certificate at `~/mirror-haven/certs/ca.crt` verifies broker authenticity. |
| **2. MQTT Communication Channel (`:8883` & `:1883`)** | External Pi traffic encrypted with **TLSv1.3 (`TLS_AES_256_GCM_SHA384`)** on port `8883` using custom CA + SAN cert (`mirrorhaven.tech`, `www.mirrorhaven.tech`). Internal FastAPI↔Mosquitto traffic isolated on private Docker bridge `:1883` (port `1883` closed on EC2 Security Group). `allow_anonymous false` enforced globally. | Mosquitto credentials stored as PBKDF2-SHA512 hashes in `mosquitto/config/passwd` (`chown 1883:1883`, `chmod 600`, git-ignored). Server private key `mosquitto/certs/server.key` (`chown 1883:1883`, `chmod 600`, git-ignored). Directional ACL (`mosquitto/config/acl`) restricts `mirror_pi` to `write sensors/#` + `read actuators/#` and `fastapi_server` to `read sensors/#` + `write actuators/#`. |
| **3. Cloud Server & Network (`AWS EC2 eu-north-1`)** | EC2 Security Group (`mirror-haven-sg`) opens **only** `22` (restricted to admin `/32` IP), `80` (ACME + `301` HTTPS redirect), `443` (HTTPS), and `8883` (MQTTS). Ports `8000` and `1883` are blocked externally. IMDSv2 enforced (`HttpTokens=required`). | Root `20 GiB gp3` EBS volume encrypted at rest (`Encrypted: true`). Production `.env` locked to `chmod 600` with EC2-generated `SECRET_KEY`, `MQTT_PASSWORD`, and `PI_MQTT_PASSWORD`. SSH `.pem` key stored outside repo with restricted NTFS ACL. |
| **4. Web Server & API (`Nginx` + `FastAPI`)** | Host Nginx terminates **HTTPS (TLS 1.2/1.3)** with a free **Let's Encrypt** certificate managed by Snap Certbot (auto-renewing) and proxies only over loopback `127.0.0.1:8000`. All pages and APIs (`/`, `/mirror`, `/keep_alive`, `/actuators/*`, `/api/*`) require a valid HMAC-SHA256 signed session cookie (`HttpOnly`, `Secure` over HTTPS, `SameSite=lax`); unauthenticated API requests return `401 Unauthorized`. | No hardcoded fallback `SECRET_KEY` or `ADMIN_PASSWORD` in source code (`backend/auth.py` fails fast if env vars are missing). All secrets excluded via `.gitignore` and `.git/info/exclude`. |
| **5. Database (`SQLite` + `SQLAlchemy 2.0`)** | Accessible only locally inside the `mirror_haven_fastapi` container via parameterized SQLAlchemy 2.0 ORM queries (no raw SQL string interpolation, no network DB port). | User passwords hashed with salted **Bcrypt** (`pwdlib[bcrypt]`). Database persisted in isolated Docker named volume `sqlite_data:/app/data/readings.db` (outside `frontend/static/`, never committed to Git) on the encrypted EC2 EBS volume. |

---

## 3. MQTT Topic & ACL Matrix

| Direction | Topic | ACL Rule (`mirror_pi` / `fastapi_server`) | Payload Example |
| :--- | :--- | :--- | :--- |
| Pi → AWS | `sensors/pi/status` | `write` / `read` | `{"value": 1, "uptime": 360}` *(retained; LWT sends `{"value": 0}`)* |
| Pi → AWS | `sensors/pir/status` | `write` / `read` | `{"value": 1, "timestamp": "2026-12-04T23:30:00Z"}` |
| Pi → AWS | `sensors/led/status` | `write` / `read` | `{"value": 1, "mode": "auto"}` |
| Pi → AWS | `sensors/switch/status` | `write` / `read` | `{"value": 1, "servo": "servo_on"}` |
| Pi → AWS | `sensors/buzzer/status` | `write` / `read` | `{"value": 0, "reason": "pir_dismissed"}` |
| AWS → Pi | `actuators/led/command` | `read` / `write` | `{"action": "on" \| "off" \| "auto"}` |
| AWS → Pi | `actuators/switch/command` | `read` / `write` | `{"action": "on" \| "off"}` |
| AWS → Pi | `actuators/buzzer/command` | `read` / `write` | `{"action": "on" \| "off" \| "alarm"}` |

---

## 4. Hardware Wiring & Fritzing-Style Diagram

Vector source: [fritzing_wiring.svg](./fritzing_wiring.svg) | High-resolution PNG: [fritzing_wiring.png](./fritzing_wiring.png)

![Mirror Haven Updated Fritzing Wiring Diagram](./fritzing_wiring.png)

### Verified Pinout Summary (BCM / Physical Header)

| Subsystem | `gpiozero` Device | BCM Pin | Physical Pin | Power & Ground Notes |
| :--- | :--- | :---: | :---: | :--- |
| **PIR Motion Sensor** | `MotionSensor(23)` | `GPIO 23` | Pin 16 | `VCC` → Pi Pin 2 (`5V`), `GND` → Breadboard `-` rail (Pi Pin 6) |
| **3-Pin Active-Low Buzzer** | `Buzzer(24, active_high=False, initial_value=False)` | `GPIO 24` | Pin 18 | `VCC` → **`3.3V` rail** (Pi Pin 1, prevents PNP latch-on), `GND` → `-` rail |
| **Vanity Indicator LED** | `LED(25)` | `GPIO 25` | Pin 22 | Anode → GPIO 25, Cathode → `220 Ω` resistor → `-` rail |
| **Servo 1 (Ring Light ON)** | `AngularServo(12, initial_angle=None)` | `GPIO 12` | Pin 32 | `5V` → Isolated Row 26 (`g26`, fed by Pi Pin 4 at `f26`), `GND` → Pi Pin 30 |
| **Servo 2 (Ring Light OFF)** | `AngularServo(13, initial_angle=None)` | `GPIO 13` | Pin 33 | `5V` → Isolated Row 26 (`h26`, fed by Pi Pin 4 at `f26`), `GND` → Pi Pin 34 |

### Servo Anti-Burnout & Interlock Design
- The 5V servo power bus sits on **isolated breadboard Row 26 (`f26–h26`)** fed from Pi Pin 4 (`5V`), strictly separated from the `3.3V` breadboard rail.
- Servo grounds connect directly to **Pi Pins 30 and 34 (`GND`)** beside GPIO 12 & 13 to keep motor return spikes away from the breadboard logic ground.
- In software (`hardware/hardware.py`), both servos initialize detached (`initial_angle=None`), share a `threading.Lock()` mutual-exclusion interlock so only one servo can ever actuate at a time, hold for `0.45s`, retract to `0°`, and call `.detach()` inside `finally:`.
