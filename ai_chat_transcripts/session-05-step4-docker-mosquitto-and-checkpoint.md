# Session 5 — Step 4 Docker, Mosquitto Auth/ACLs & Checkpoint Prep (12–13 Nov 2026)

Back to [AI_Chat_Log.md](../AI_Chat_Log.md)

> Redacted full conversation transcript exported from local Antigravity IDE logs (internal tool JSON and sensitive credentials omitted).

---

## Thread `4f9da9a9`

### Student (2026-11-12 15:54:29 UTC)

Im ready for the next step

---

### AI Assistant (2026-11-12 15:56:59 UTC)

Welcome back! According to [[07 Checkpoint Roadmap and Current Progress]], **Steps 1–3** (Database, FastAPI + MQTT Backend, Control Dashboard, and Smart Mirror Kiosk with Open-Meteo Weather & Orientation Toggle) are complete on disk.

We are now moving into **Step 4: Docker Compose, Hardened Mosquitto Broker & Nginx HTTPS Reverse Proxy** ([[05 Docker and AWS Nginx Deployment]]).

While inspecting the repository before starting Step 4, I spotted two small things in the working tree worth addressing right away:
1. **`pyproject.toml`**: `httpx>=0.28.0` is currently listed under `[dependency-groups] dev`, but `backend/weather.py` imports `httpx` at runtime. In a production `Dockerfile` (`uv sync --frozen --no-dev`), `httpx` would be skipped and crash the server on startup.
2. **`.env.example`**: Lines 20–26 have `WEATHER_LAT`, `WEATHER_LON`, and `WEATHER_CITY` duplicated twice.

---

### 🔥 Step 4 Pre-Code Alignment (Grill-Me Round 1)

Before we write the Step 4 files together step-by-step, please confirm or adjust these 4 decisions:

❓ **Q1: `Dockerfile` Base Image & `uv` Production Build**
How should we package the FastAPI application container (`fastapi_app`)?
- ➡️ **Recommended**: Move `httpx>=0.28.0` into `[project] dependencies` in `pyproject.toml`, use `python:3.14-slim` with `COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/` (matching John Loane's `uv` standard), install dependencies with `uv sync --frozen --no-dev`, and launch via `uv run uvicorn main:app --host 0.0.0.0 --port 8000 --proxy-headers`.
- *Alternative*: Install dependencies globally via `pip` inside the container without `uv.lock`.

❓ **Q2: Mosquitto Broker Authentication & Secret Provisioning (0-Mark Guardrail)**
Per the CA spec, `allow_anonymous true` or committing credentials/password files to Git results in **0 marks**, so `backend/mosquitto/config/passwd` is git-ignored in `.gitignore`. How should we handle `mosquitto.conf`, `acl`, and generating the `passwd` file on a fresh host?
- ➡️ **Recommended**: Commit `backend/mosquitto/config/mosquitto.conf` (`allow_anonymous false`, listener `1883` internal for `fastapi_app` on the isolated Docker bridge network, listener `8883` TLS external for `mirror_pi`) and `backend/mosquitto/config/acl` (`mirror_pi` write `sensors/#` & read `actuators/#`; `fastapi_server` read `sensors/#` & write `actuators/#`). Provide a tiny setup script / `docker run ... mosquitto_passwd` command that reads `MQTT_PASSWORD` and `PI_MQTT_PASSWORD` from `.env` to generate the hashed `passwd` file locally/on EC2 without ever committing it.
- *Alternative*: Create `passwd` manually by typing passwords interactively on EC2 after deployment.

❓ **Q3: Nginx HTTPS & Mosquitto TLS Certificate Strategy (Chicken-and-Egg Problem)**
If Nginx and Mosquitto expect TLS certificates (`fullchain.pem` / `privkey.pem` or `ca.crt` / `server.crt` / `server.key`) on first boot, `docker compose up` will fail before Let's Encrypt (`certbot`) has had a chance to solve the HTTP-01 challenge on port 80. How should we structure the TLS certificates?
- ➡️ **Recommended**:
  1. **Mosquitto (`8883`)**: Use a dedicated self-signed CA + server certificate (`ca.crt`, `server.crt`, `server.key` in git-ignored `backend/mosquitto/certs/`) generated via a one-step script (`openssl`), so the Pi 3B+ can pin `ca.crt` (`PI_MQTT_TLS_CA=./certs/ca.crt` as already in `.env.example`) and work with either an EC2 IP or domain name.
  2. **Nginx (`80` / `443`) + Certbot**: Configure `backend/nginx/nginx.conf` with HTTP (`80`) serving `/.well-known/acme-challenge/` and redirecting to HTTPS (`443`), plus proxy headers (`Host`, `X-Real-IP`, `X-Forwarded-For`, `X-Forwarded-Proto`), and let the bootstrap script generate a temporary self-signed cert in `backend/nginx/certs/` if Let's Encrypt certs don't exist yet so `docker compose up -d` always starts cleanly on the first try.
- *Alternative*: Reuse the Let's Encrypt certificate for both Nginx and Mosquitto (requires the custom domain DNS to be live before testing Mosquitto TLS).

❓ **Q4: Git Checkpoint Hygiene Before Step 4**
Your Step 3 files (`frontend/`, `backend/weather.py`, `backend/schemas.py`, `main.py`, `.env.example`, `README.md`) are currently uncommitted in Git.
- ➡️ **Recommended**: First, let's clean up the duplicate lines in `.env.example` and move `httpx` to `[project] dependencies` in `pyproject.toml`, then you can make your clean Step 3 commit in VS Code / GitHub Desktop before we create the Step 4 Docker/Mosquitto/Nginx files.
- *Alternative*: Leave Step 3 uncommitted for now and start writing Step 4 files immediately.

How do Q1–Q4 look to you? Once you confirm, we'll dive right in!

---

### Student (2026-11-12 16:16:20 UTC)

all recommended

---

### AI Assistant (2026-11-12 16:16:43 UTC)

### Step 4.0 — Pre-Commit Cleanup (`pyproject.toml` & `.env.example`)

#### 🧠 Plain-English Mental Model: Packing for a Trip vs. Leaving Tools in the Garage
Think of `[project] dependencies` in `pyproject.toml` as your **carry-on suitcase** that travels to AWS inside the Docker container, while `[dependency-groups] dev` is the **garage toolbox** left behind at home when Docker runs `uv sync --frozen --no-dev`. Because `backend/weather.py` imports `httpx` every time the Smart Mirror Kiosk checks the forecast, `httpx` must be packed in the main `dependencies` suitcase.

---

#### 1. Update `pyproject.toml`
In `pyproject.toml`, move `"httpx>=0.28.0",` into the main `dependencies = [...]` list (and you can remove the unused `[dependency-groups]` section at the bottom):

```toml
dependencies = [
    "fastapi-mqtt>=3.0.0",
    "fastapi[standard]>=0.141.1",
    "gpiozero>=2.0.1.post3",
    "httpx>=0.28.0",
    "jinja2>=3.1.6",
    "paho-mqtt>=2.1.0",
    "pwdlib[bcrypt]>=0.2.1",
    "python-dotenv>=1.0.1",
    "sqlalchemy>=2.0.36",
    "uvicorn>=0.34.0",
]
```

#### 2. Deduplicate `.env.example`
In `.env.example`, delete the duplicate second block of `WEATHER_LAT`, `WEATHER_LON`, and `WEATHER_CITY` (lines 24–26) so lines 19–28 look like this:

```dotenv
# Mirror Kiosk Weather (Open-Meteo — free, no API key)
WEATHER_LAT=54.0090
WEATHER_LON=-6.4049
WEATHER_CITY=Dundalk

# Raspberry Pi Edge Client
PI_MQTT_HOST=your-aws-domain.com
```

---

#### 🔍 Predict–Run–Observe
1. Before running `uv lock`, **predict**: When you move `httpx` from `dev` to `dependencies` and run `uv lock` inside `iot_ica_roman_korol`, does `uv` need to download new packages from PyPI, or will `uv.lock` simply re-mark the already-resolved `httpx` package as a production dependency?
2. Make those two edits, run `uv lock` in your terminal to keep `uv.lock` in sync, and commit your **Step 3** changes in VS Code / GitHub Desktop (e.g., `Add frontend dashboard, mirror kiosk, and weather API`).

Let me know once that's done and we'll build **Step 4A (`Dockerfile`)**!

---

### AI Assistant (2026-11-12 16:17:50 UTC)

*(Obsidian vault note [[07 Checkpoint Roadmap and Current Progress]] is now synced with your Step 4 decisions and the active Step 4.0 code queue—ready whenever you've applied the `pyproject.toml` / `.env.example` cleanup and committed Step 3!)*

---

### Student (2026-11-12 16:18:02 UTC)

i dont know, lets move to step 4A

---

### AI Assistant (2026-11-12 16:18:47 UTC)

Good edits on `pyproject.toml` and `.env.example`!
*(Answer to the prediction: When I ran `uv lock`, it resolved in **0.75 ms** without touching the internet—because `httpx` and its exact version were already recorded in `uv.lock`, so `uv` just moved the tag from "dev-only" to "production".)*

---

### Step 4A — Containerizing FastAPI (`Dockerfile` & `.dockerignore`)

#### 🧠 Plain-English Mental Model: Layer Caching & the Moving-Truck Checklist
- **`Dockerfile` Layer Caching (The Sandwich Stack)**: Docker builds images top-to-bottom and caches each step like layers of a sandwich. By copying `pyproject.toml` and `uv.lock` *before* copying `main.py`, `backend/`, and `frontend/`, Docker only re-downloads Python packages when your dependencies change—not every time you tweak a line of HTML or Python.
- **`.dockerignore` (The Moving-Truck "Do Not Pack" List)**: Without `.dockerignore`, Docker could accidentally pack your local Windows `.venv/` folder, `.env` secrets, or `data/readings.db` into the Linux container image.

---

#### 1. Create `Dockerfile` in the root of `iot_ica_roman_korol/`
Create `Dockerfile` with the following contents:

```dockerfile
FROM python:3.14-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY main.py ./
COPY backend ./backend
COPY frontend ./frontend

RUN mkdir -p /app/data

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
```

#### 2. Create `.dockerignore` in the root of `iot_ica_roman_korol/`
Create `.dockerignore` right next to `Dockerfile`:

```dockerignore
.venv/
__pycache__/
.git/
.env
.env.*
data/
*.db
AI_Chat_Log.md
AGENTS.md
GEMINI.md
.agents/
```

---

#### 🔍 Spot-the-Seam Question
Look at the `CMD` line at the bottom of `Dockerfile`:
`CMD ["uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]`

Why do we bind `--host 0.0.0.0` inside a Docker container instead of the default `127.0.0.1` (`localhost`) that we use when running on Windows? What would happen when Nginx tries to forward web traffic to `http://fastapi_app:8000` if Uvicorn listened on `127.0.0.1`?

Create those two files and let me know when you're ready for **Step 4B (Hardened Mosquitto Config & ACLs)**!

---

### AI Assistant (2026-11-12 16:19:58 UTC)

*(Vault note [[07 Checkpoint Roadmap and Current Progress]] synced with the Step 4A `Dockerfile` & `.dockerignore` snippet—ready whenever you've created those two files!)*

---

### Student (2026-11-12 16:34:00 UTC)

It wont work as binding default would only allow traffic from local host?
im ready for step 4b, i have also purchased mirrohaven.tech for hosting on

---

### AI Assistant (2026-11-12 16:34:42 UTC)

Spot on! Each Docker container has its own isolated `localhost` (`127.0.0.1`). If Uvicorn bound to `127.0.0.1`, only processes *inside* the `fastapi_app` container could talk to it, and the separate `nginx` container would get `Connection refused`. Binding `0.0.0.0` opens the door on the internal Docker bridge network.

*(Quick Linux catch: I also normalized your `dockerfile` filename to capital `Dockerfile` on disk—Windows ignores uppercase/lowercase filenames, but Ubuntu on AWS EC2 is case-sensitive and looks specifically for `Dockerfile`!)*

Awesome news on getting your `.tech` domain! Before we put it into `nginx.conf` in Step 4C, quick check: is the domain you registered spelled **`mirrorhaven.tech`** (with two `r`s) or **`mirrohaven.tech`**?

---

### Step 4B — Hardened Eclipse Mosquitto Configuration & ACLs

#### 🧠 Plain-English Mental Model: The Two-Door Mailroom with ID Checks & Mailbox Keys
Think of the Mosquitto MQTT broker as a **secure building mailroom**:
1. **Two Doors (`listener 1883` & `listener 8883`)**: Door `1883` is an **inside hallway door** that only the FastAPI container inside the Docker network can reach. Door `8883` is the **armoured street door** (encrypted with TLS certificates) that your Raspberry Pi 3B+ connects to across the internet.
2. **ID Check at the Door (`allow_anonymous false` + `password_file`)**: Nobody gets in without a username and password hash (preventing the CA **0-mark default-config penalty**).
3. **Mailbox Keys (`acl_file`)**: Even after logging in, the Pi (`mirror_pi`) is only allowed to *drop off* sensor mail (`write sensors/#`) and *pick up* actuator commands (`read actuators/#`), while the cloud server (`fastapi_server`) has the exact opposite keys.

---

#### 1. Create `backend/mosquitto/config/mosquitto.conf`
Create `mosquitto.conf` inside `iot_ica_roman_korol/backend/mosquitto/config/`:

```text
persistence true
persistence_location /mosquitto/data/
log_dest stdout

# Internal Docker network listener (FastAPI container only)
listener 1883 0.0.0.0
allow_anonymous false
password_file /mosquitto/config/passwd
acl_file /mosquitto/config/acl

# External encrypted TLS listener (Raspberry Pi 3B+ over the internet)
listener 8883 0.0.0.0
allow_anonymous false
password_file /mosquitto/config/passwd
acl_file /mosquitto/config/acl
cafile /mosquitto/certs/ca.crt
certfile /mosquitto/certs/server.crt
keyfile /mosquitto/certs/server.key
tls_version tlsv1.2
```

#### 2. Create `backend/mosquitto/config/acl`
Create `acl` inside `iot_ica_roman_korol/backend/mosquitto/config/`:

```text
# Raspberry Pi 3B+ Edge Controller: publish sensor telemetry, receive actuator commands
user mirror_pi
topic write sensors/#
topic read actuators/#

# FastAPI Cloud Hub: receive sensor telemetry, publish actuator commands
user fastapi_server
topic read sensors/#
topic write actuators/#
```

---

#### 🔍 Predict–Run–Observe
Suppose someone extracts the `mirror_pi` credentials from the Raspberry Pi SD card and tries to hijack your vanity mirror by publishing `{"action": "alarm"}` to `actuators/buzzer/command` as `mirror_pi`.
Looking at `backend/mosquitto/config/acl` above, what will Mosquitto do when `mirror_pi` tries to **publish (`write`)** to `actuators/buzzer/command`, and why?

Let me know once `mosquitto.conf` and `acl` are saved (plus the exact `.tech` domain spelling), and we'll move to **Step 4C (`backend/nginx/nginx.conf`)**!

---

### AI Assistant (2026-11-12 16:35:52 UTC)

*(Vault note [[07 Checkpoint Roadmap and Current Progress]] synced with Step 4B `mosquitto.conf` and `acl`—ready when you are!)*

---

### Student (2026-11-12 16:46:44 UTC)

Im not sure
saved and https://www.name.com/account/domain/details/mirrorhaven.tech

---

### AI Assistant (2026-11-12 16:47:17 UTC)

`mosquitto.conf` and `acl` are verified on disk, and **`mirrorhaven.tech`** is locked in!

*(Answer to the Step 4B ACL question: Because `mirror_pi` only has `topic read actuators/#` and NOT `write actuators/#`, Mosquitto immediately blocks and drops any message `mirror_pi` tries to publish to `actuators/buzzer/command`—only `fastapi_server` has the `write` permission to send actuator commands.)*

---

### Step 4C — Nginx HTTPS Reverse Proxy (`backend/nginx/nginx.conf`)

#### 🧠 Plain-English Mental Model: The Hotel Front Desk Receptionist
Think of **Nginx** as the **front desk receptionist** at the entrance of your AWS server, while **FastAPI (`fastapi_app:8000`)** works in the back office:
1. **Upgrading Visitors to Encrypted Doors (`listen 80` $\rightarrow$ `301 https://...`)**: If someone walks up to unencrypted port `80` (`http://mirrorhaven.tech`), Nginx immediately redirects them to encrypted port `443` (`https://mirrorhaven.tech`)—with one exception: `/.well-known/acme-challenge/`, which is the drop-box Let's Encrypt checks to verify you own `mirrorhaven.tech`.
2. **Forwarding the Visitor's Real Caller ID (`X-Forwarded-*` headers)**: Because Nginx passes the request internally to `http://fastapi_app:8000`, FastAPI would otherwise think every single visitor is just "Nginx" (`172.x.x.x` over plain `http`). Passing `X-Real-IP` and `X-Forwarded-Proto $scheme` tells FastAPI the visitor's real IP address and that they connected over `https` (which pairs with `--proxy-headers` in your `Dockerfile`!).

---

#### Create `backend/nginx/nginx.conf`
Create `nginx.conf` inside `iot_ica_roman_korol/backend/nginx/`:

```nginx
events {
    worker_connections 1024;
}

http {
    include       /etc/nginx/mime.types;
    default_type  application/octet-stream;

    server_tokens off;

    # Port 80: Let's Encrypt ACME HTTP-01 challenge + redirect all HTTP to HTTPS
    server {
        listen 80;
        server_name mirrorhaven.tech www.mirrorhaven.tech _;

        location /.well-known/acme-challenge/ {
            root /var/www/certbot;
        }

        location / {
            return 301 https://$host$request_uri;
        }
    }

    # Port 443: TLS 1.2/1.3 termination + reverse proxy to FastAPI container
    server {
        listen 443 ssl;
        server_name mirrorhaven.tech www.mirrorhaven.tech;

        ssl_certificate     /etc/nginx/certs/live/mirrorhaven.tech/fullchain.pem;
        ssl_certificate_key /etc/nginx/certs/live/mirrorhaven.tech/privkey.pem;

        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_prefer_server_ciphers on;

        location / {
            proxy_pass         http://fastapi_app:8000;
            proxy_http_version 1.1;
            proxy_set_header   Host              $host;
            proxy_set_header   X-Real-IP         $remote_addr;
            proxy_set_header   X-Forwarded-For   $proxy_add_x_forwarded_for;
            proxy_set_header   X-Forwarded-Proto $scheme;
        }
    }
}
```

---

#### 🔍 Predict–Run–Observe
Look at the `server` block for port `80`: it has **two** `location` rules (`location /.well-known/acme-challenge/` and `location /`).
What would happen when Let's Encrypt tries to verify your domain at `http://mirrorhaven.tech/.well-known/acme-challenge/test-token` before your SSL certificate exists if we **removed** `location /.well-known/acme-challenge/` and only kept `location / { return 301 https://...; }`?

Save `backend/nginx/nginx.conf` and let me know when you're ready for **Step 4D (`docker-compose.yml` & Bootstrap Provisioning Script)**!

---

### AI Assistant (2026-11-12 16:49:36 UTC)

*(Vault notes [[07 Checkpoint Roadmap and Current Progress]] and [[05 Docker and AWS Nginx Deployment]] synced with `mirrorhaven.tech` and the Step 4C `nginx.conf` snippet—ready whenever you've saved `backend/nginx/nginx.conf`!)*

---

### Student (2026-11-12 16:48:26 UTC)

Ready for step 4d

---

### AI Assistant (2026-11-12 16:50:33 UTC)

`nginx.conf` is verified on disk!
*(Quick note on the Step 4C question: without `location /.well-known/acme-challenge/`, Nginx would redirect Let's Encrypt's HTTP verification bot to `https://mirrorhaven.tech` before a valid certificate exists, causing the domain check to fail—that's why keeping that challenge folder on port `80` is essential.)*

---

### Step 4D — Multi-Container Orchestration (`docker-compose.yml` & `backend/init_security.sh`)

#### 🧠 Plain-English Mental Model: The Private Apartment Building & the Locksmith
1. **Private Building Hallway (`iot_net` bridge network)**: Notice that `fastapi_app` has **no `ports:` block at all**, and `mosquitto` only exposes `"8883:8883"` (TLS)—never `"1883:1883"`. That means the outside internet can **only** knock on Nginx (`80`/`443`) and encrypted Mosquitto (`8883`), while `fastapi_app` talks to `mosquitto:1883` and `nginx` talks to `fastapi_app:8000` down the locked internal hallway (`iot_net`).
2. **The Locksmith Script (`backend/init_security.sh`)**: Since `.env`, `passwd`, and TLS private keys are git-ignored (0-mark guardrail), running `bash backend/init_security.sh` once on AWS EC2 reads your `.env`, hashes the Mosquitto passwords, generates the port `8883` certificates, and creates a starter Nginx certificate so `docker compose up -d --build` boots cleanly on the very first run.

---

#### 1. Create `docker-compose.yml` in the root of `iot_ica_roman_korol/`
Create `docker-compose.yml`:

```yaml
services:
  fastapi_app:
    build: .
    container_name: mirror_haven_fastapi
    restart: unless-stopped
    depends_on:
      - mosquitto
    env_file:
      - .env
    environment:
      - MQTT_HOST=mosquitto
      - MQTT_PORT=1883
      - SQLALCHEMY_DATABASE_URL=sqlite:///./data/readings.db
    volumes:
      - sqlite_data:/app/data
    networks:
      - iot_net

  mosquitto:
    image: eclipse-mosquitto:2
    container_name: mirror_haven_mosquitto
    restart: unless-stopped
    ports:
      - "8883:8883"
    volumes:
      - ./backend/mosquitto/config:/mosquitto/config:ro
      - ./backend/mosquitto/certs:/mosquitto/certs:ro
      - mosquitto_data:/mosquitto/data
    networks:
      - iot_net

  nginx:
    image: nginx:alpine
    container_name: mirror_haven_nginx
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./backend/nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./backend/nginx/certs:/etc/nginx/certs:ro
      - ./backend/nginx/www:/var/www/certbot:ro
    depends_on:
      - fastapi_app
    networks:
      - iot_net

  certbot:
    image: certbot/certbot:latest
    container_name: mirror_haven_certbot
    restart: unless-stopped
    volumes:
      - ./backend/nginx/certs:/etc/letsencrypt
      - ./backend/nginx/www:/var/www/certbot
    entrypoint: "/bin/sh -c 'trap exit TERM; while :; do certbot renew; sleep 12h & wait $${!}; done;'"

volumes:
  sqlite_data:
  mosquitto_data:

networks:
  iot_net:
    driver: bridge
```

#### 2. Create `backend/init_security.sh`
Create `backend/init_security.sh` so your AWS EC2 server can provision the git-ignored `passwd` and TLS certs in one command:

```bash
#!/usr/bin/env bash
set -euo pipefail

DOMAIN="${1:-mirrorhaven.tech}"

if [ ! -f .env ]; then
    echo "Error: .env file not found. Copy .env.example to .env and fill in credentials first."
    exit 1
fi

set -a
source .env
set +a

mkdir -p backend/mosquitto/config backend/mosquitto/certs
mkdir -p "backend/nginx/certs/live/${DOMAIN}" backend/nginx/www

echo "[1/3] Generating hashed Mosquitto password file..."
touch backend/mosquitto/config/passwd
docker run --rm -v "$(pwd)/backend/mosquitto/config:/mosquitto/config" eclipse-mosquitto:2 \
    sh -c "mosquitto_passwd -b -c /mosquitto/config/passwd '${MQTT_USERNAME}' '${MQTT_PASSWORD}' && \
           mosquitto_passwd -b /mosquitto/config/passwd '${PI_MQTT_USERNAME}' '${PI_MQTT_PASSWORD}' && \
           chmod 0600 /mosquitto/config/passwd /mosquitto/config/acl"

if [ ! -f backend/mosquitto/certs/server.key ]; then
    echo "[2/3] Generating Mosquitto TLS CA and server certificates (port 8883)..."
    openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
        -subj "/CN=MirrorHaven-MQTT-CA" \
        -keyout backend/mosquitto/certs/ca.key \
        -out backend/mosquitto/certs/ca.crt
    openssl req -nodes -newkey rsa:2048 \
        -subj "/CN=${DOMAIN}" \
        -keyout backend/mosquitto/certs/server.key \
        -out backend/mosquitto/certs/server.csr
    openssl x509 -req -in backend/mosquitto/certs/server.csr \
        -CA backend/mosquitto/certs/ca.crt -CAkey backend/mosquitto/certs/ca.key \
        -CAcreateserial -out backend/mosquitto/certs/server.crt -days 365 \
        -extfile <(printf "subjectAltName=DNS:%s,DNS:localhost,IP:127.0.0.1" "${DOMAIN}")
    rm -f backend/mosquitto/certs/server.csr backend/mosquitto/certs/ca.srl
    chmod 644 backend/mosquitto/certs/ca.crt backend/mosquitto/certs/server.crt
    chmod 600 backend/mosquitto/certs/server.key backend/mosquitto/certs/ca.key
fi

if [ ! -f "backend/nginx/certs/live/${DOMAIN}/fullchain.pem" ]; then
    echo "[3/3] Creating temporary bootstrap HTTPS cert for Nginx..."
    openssl req -x509 -nodes -newkey rsa:2048 -days 7 \
        -subj "/CN=${DOMAIN}" \
        -keyout "backend/nginx/certs/live/${DOMAIN}/privkey.pem" \
        -out "backend/nginx/certs/live/${DOMAIN}/fullchain.pem"
fi

echo "Security bootstrap complete. You can now run: docker compose up -d --build"
```

---

#### 🔍 Spot-the-Seam Question
Look at the `mosquitto_passwd` lines inside `backend/init_security.sh`:
- The **first** line uses `mosquitto_passwd -b -c /mosquitto/config/passwd ...` (with `-c`).
- The **second** line uses `mosquitto_passwd -b /mosquitto/config/passwd ...` (without `-c`).

What does the `-c` flag do in `mosquitto_passwd`, and what would happen to the `fastapi_server` user if we accidentally put `-c` on the **second** command too?

Let me know once you've saved `docker-compose.yml` and `backend/init_security.sh`!$]一股

---

### AI Assistant (2026-11-12 16:52:10 UTC)

*(Vault note [[07 Checkpoint Roadmap and Current Progress]] synced with Step 4D `docker-compose.yml` & `backend/init_security.sh`—ready whenever you've saved those two files!)*

---

### Student (2026-11-12 16:51:57 UTC)

i dont know
saved and ready

---

### AI Assistant (2026-11-12 16:53:42 UTC)

Both `docker-compose.yml` and `backend/init_security.sh` are verified on disk (and I normalized all your Docker/Linux config files and `.sh` script to Unix `LF` line endings so Ubuntu on AWS EC2 won't trip over Windows `\r\n` line breaks).

*(Answer to the Step 4D question: In `mosquitto_passwd`, `-c` stands for **Create new file**—it overwrites anything already in `passwd`. We use `-c` on the first command to create a fresh file with `fastapi_server`, and omit `-c` on the second command so `mirror_pi` is **added** to line 2 instead of erasing `fastapi_server`!)*

---

### 📇 Step 4 Reference Card — Docker, Mosquitto & Nginx Invariants

| Component / Flag | Anti-Pattern (Breaks / 0-Mark) | Idiomatic Solution (Mirror Haven) | Why It Matters |
| :--- | :--- | :--- | :--- |
| **Container Bind** | `--host 127.0.0.1` inside `Dockerfile` | `--host 0.0.0.0 --proxy-headers` | `127.0.0.1` is isolated to the container itself; `0.0.0.0` lets `nginx` reach `fastapi_app:8000` over `iot_net`. |
| **Port Exposure** | Publishing `"8000:8000"` and `"1883:1883"` to the host | Only publish `"80:80"`, `"443:443"` (Nginx) and `"8883:8883"` (Mosquitto TLS) | Forces all external web traffic through HTTPS and all external Pi MQTT traffic through TLS `8883`. |
| **Mosquitto Auth** | `allow_anonymous true` or committing `passwd` to Git | `allow_anonymous false` + git-ignored `passwd` built from `.env` via `init_security.sh` | Prevents the **0-mark default-config / secret-leak penalty** while using PBKDF2 password hashes. |
| **Mosquitto ACLs** | Giving both clients `readwrite #` | `mirror_pi`: write `sensors/#`, read `actuators/#`<br>`fastapi_server`: read `sensors/#`, write `actuators/#` | Least-privilege isolation: a compromised Pi cannot forge cloud actuator commands. |
| **ACME Challenge** | Redirecting *all* port `80` paths to `https://` | Carve out `location /.well-known/acme-challenge/` before `location /` | Lets Certbot verify `mirrorhaven.tech` over HTTP before the production certificate exists. |

---

### 🚀 Step 5 Pre-Code Alignment (Grill-Me Round 1): Raspberry Pi 3B+ Edge Client & AWS Deployment

**Step 4 is now 100% complete!** That leaves **Step 5** ([[02 Hardware GPIO and Fritzing Plan]], [[05 Docker and AWS Nginx Deployment]]): building the Raspberry Pi 3B+ hardware & MQTT edge client (`hardware/hardware.py` and `hardware/pi_client.py`) and deploying to AWS EC2 under `mirrorhaven.tech`.

Before we write the Step 5 code step-by-step, please confirm or adjust these 4 decisions:

❓ **Q1: `hardware/hardware.py` Design (`SmartMirrorHardware` & Optional Servos)**
Your physical servo motors are still in transit, and we want `hardware/hardware.py` to run cleanly both on Windows (for local verification) and on `romanpi.local` (with PIR, 3-pin active-low Buzzer, and Vanity LED right now, plus Servos when they arrive).
- ➡️ **Recommended**: Build `SmartMirrorHardware` in `hardware/hardware.py` so it:
  1. Automatically falls back to `gpiozero.pins.mock.MockFactory(pin_class=MockPWMPin)` on Windows (or when `USE_MOCK_GPIO=1`), and uses physical GPIO (`rpi-lgpio`) on the Pi 3B+.
  2. Initializes **PIR** (`MotionSensor(23)`), **Active-Low Buzzer** (`Buzzer(24, active_high=False, initial_value=False)`), and **Vanity LED** (`LED(25)`), plus optional **Dual Servos** (`AngularServo(12)` & `AngularServo(13)`) guarded by `enable_servos: bool` (or `try/except`) so missing physical servos never crash the Pi daemon.
- *Alternative*: Hardcode physical pins only and comment out the servo code until the motors arrive.

❓ **Q2: Edge Automation Rules in `hardware/pi_client.py`**
How should the Raspberry Pi edge loop coordinate local sensor reactions with AWS MQTT messages?
- ➡️ **Recommended**:
  1. **PIR Motion (`sensors/pir/status`)**: Polls/detects motion transitions (`0 -> 1` and `1 -> 0`) and publishes `{"value": 1|0}` to AWS.
  2. **Auto Vanity LED (`sensors/led/status`)**: When `led_mode == "auto"`, motion turns the LED **ON** immediately on the edge and keeps it on until **30 seconds** after motion clears, publishing LED state changes to AWS. Cloud commands on `actuators/led/command` (`"on"`, `"off"`, `"auto"`) switch between manual override and auto mode.
  3. **Wake-Up Buzzer Alarm (`sensors/buzzer/status`)**: When AWS sends `{"action": "alarm"}` (or `"on"`), the buzzer pulses an audible alarm pattern; walking up to the mirror (**PIR motion detected**) or clicking **Silence** on the dashboard (`{"action": "off"}`) immediately silences the buzzer and publishes `{"value": 0, "reason": "pir_dismissed" | "remote_off"}` (which triggers our MLO3 wake-up latency calculation on the server!).
- *Alternative*: Do all LED and buzzer automation exclusively on the cloud server over MQTT round-trips.

❓ **Q3: MQTT Last Will & Testament (LWT) & TLS Connection on the Pi (`hardware/pi_client.py`)**
How should `pi_client.py` connect to Mosquitto so the dashboard accurately knows whether the Pi is online or unplugged?
- ➡️ **Recommended**: Configure `paho-mqtt` with:
  - **Last Will (`will_set`)**: Topic `sensors/pi/status`, payload `{"value": 0}`, `retain=True` (so if the Pi loses power or Wi-Fi, Mosquitto automatically broadcasts that the Pi went offline).
  - **On Connect**: Immediately publish `{"value": 1}` (`retain=True`) to `sensors/pi/status` and subscribe to `actuators/+/command`, plus a 30s heartbeat loop.
  - **TLS Support**: Enable `tls_set(ca_certs=PI_MQTT_TLS_CA)` automatically when connecting to port `8883` (`mirrorhaven.tech`), while allowing plain port `1883` if testing against a local broker.
- *Alternative*: Only send periodic heartbeats without MQTT Last Will.

❓ **Q4: Order of Execution in Step 5**
Which part of Step 5 would you like to do first?
- ➡️ **Recommended**:
  1. **Step 5A**: Write and verify `hardware/hardware.py` (`SmartMirrorHardware` with Windows `MockFactory` seam).
  2. **Step 5B**: Write and verify `hardware/pi_client.py` (Async GPIO + MQTT daemon) and update `.env.example` / `README.md` with `mirrorhaven.tech`.
  3. **Step 5C**: Walk through pointing `mirrorhaven.tech` DNS (Name.com `A` record) to your AWS EC2 instance and running `init_security.sh` + `docker compose up -d --build` + Certbot.
- *Alternative*: Set up AWS EC2 and `mirrorhaven.tech` DNS first before writing `hardware/hardware.py` and `hardware/pi_client.py`.

How do Q1–Q4 sound? (And feel free to commit your Step 3 & Step 4 files in VS Code / GitHub Desktop whenever you'd like!)

---

### AI Assistant (2026-11-12 16:56:30 UTC)

*(Obsidian vault note [[07 Checkpoint Roadmap and Current Progress]], [[00 Smart Mirror MOC]], and new learning record [[learning-records/0006-docker-mosquitto-acls-and-nginx-tls|0006 — Docker Compose Isolation, Mosquitto ACLs & Nginx TLS]] are now synced—let me know how Q1–Q4 for Step 5 look!)*

---

## Thread `9a632cc2`

### Student (2026-11-12 15:55:29 UTC)

Double check the recent code added alligns with johnloane

---

### AI Assistant (2026-11-12 15:57:04 UTC)

Here is the audit of the recent Step 3D2 & Step 3E additions against John Loane’s `sd3a_iot_26_aws` and `sd3b_iot_26/fastapi_intro` repositories:

---

### ✅ 1. What Aligns 100% with John Loane’s Standards

| Layer | John Loane Standard (`sd3a_iot_26_aws` / `sd3b_iot_26`) | Your Implementation | Status |
| :--- | :--- | :--- | :---: |
| **FastAPI + MQTT Lifespan** | `@asynccontextmanager async def lifespan`, `FastMQTT(config=mqtt_config)`, `@mqtt.on_connect()`, `@mqtt.subscribe(...)`, in-memory `data` dict | `main.py` initializes tables, seeds admin, runs `mqtt_startup()` / `mqtt_shutdown()`, and subscribes to `sensors/+/status`. | ✅ Aligned |
| **1s Heartbeat Polling** | `fetch('/keep_alive')` every `1000ms` updating DOM status indicators & actuator controls | `main.js` polls `/keep_alive` every `1000ms` (`POLL_MS = 1000`) and updates `#hub-status`, `#pi-status`, `#pir-status`, `#led-status`, `#switch-status`, `#buzzer-status`, and MLO3 metrics. | ✅ Aligned |
| **Actuator Routes** | `/status={action}` route updating `data` and publishing to MQTT | `main.py` keeps `/status={action}` for compatibility alongside `POST /actuators/{device}/{action}` called by `sendCommand(device, action)` in `main.js`. | ✅ Aligned |
| **Jinja2 & StaticFiles** | `templates.TemplateResponse(request, "name.html", {...})` (request-first signature) & `url_for('static', path=...)` | All routes in `main.py` and templates (`layout.html`, `index.html`, `mirror.html`, `login.html`, `error.html`) use the exact same signatures. | ✅ Aligned |
| **Bootstrap 5 Dark/Light Theme** | `data-bs-theme` on `<html>` persisted in `localStorage` (`sd3b_iot_26 layout.html`) | `theme.js` sets both `root.dataset.theme` and Bootstrap’s `root.dataset.bsTheme` before first paint and persists to `localStorage`. | ✅ Aligned |
| **Pydantic v2 Schemas & DI** | `BaseModel`, `Field`, `ConfigDict(from_attributes=True)`, `Annotated[Session, Depends(get_db)]`, `response_model=...` | `schemas.py` and `weather.py` use strict Pydantic v2 models (`model_validate`, `model_copy`, `response_model=WeatherResponse`). | ✅ Aligned |
| **Dual Exception Handlers** | `StarletteHTTPException` & `RequestValidationError` using `status.HTTP_422_UNPROCESSABLE_CONTENT` (`sd3b_iot_26 main.py`) | `main.py` matches John Loane’s exact handler signatures and `HTTP_422_UNPROCESSABLE_CONTENT` constant. | ✅ Aligned |

---

### ⚠️ 2. Three Minor Cleanup Items Found

1. **`httpx` is in `[dependency-groups] dev` instead of `[project] dependencies` in `pyproject.toml`**
   - **Why it matters**: `backend/weather.py` imports `httpx` at runtime. When we build the production `Dockerfile` in Step 4 (`uv sync --frozen --no-dev`), `httpx` won't be installed unless it is moved from `dev` into the main `dependencies` list in `pyproject.toml`.

2. **Duplicate `WEATHER_*` lines in `.env.example`**
   - Lines 20–22 and 24–26 repeat `WEATHER_LAT`, `WEATHER_LON`, and `WEATHER_CITY` twice.

3. **JSON Exception Path Prefix for Actuator Fetch Calls in `main.py`**
   - In `main.py` and `L418`, the exception handlers check:
     ```python
     if request.url.path.startswith("/api") or request.url.path == "/keep_alive":
     ```
   - Because `sendCommand()` in `main.js` calls `/actuators/{device}/{action}` via `fetch(..., { headers: { Accept: 'application/json' } })`, expanding that check to `request.url.path.startswith(("/api", "/actuators", "/status=")) or request.url.path == "/keep_alive"` ensures actuator errors (`400`/`401`) return JSON `{"detail": ...}` instead of rendering `error.html`.

Would you like to tidy up those 3 small items now?

---

### Student (2026-11-12 16:12:27 UTC)

yes

---

### AI Assistant (2026-11-12 16:12:49 UTC)

Here are the 3 quick cleanups to apply across your files.

### 🧠 Plain-English Mental Model
Think of `pyproject.toml` like a packing list with two columns: **"Carry-On Essentials"** (`dependencies`, packed into the production Docker container) and **"Home Workshop Tools"** (`dev`, left behind in production). Because `weather.py` uses `httpx` while the server is running live, `httpx` belongs in the Carry-On column. Similarly, our exception handler acts like a bilingual receptionist: browser page visits get a full HTML error page (`error.html`), while background `fetch()` calls (`/api`, `/keep_alive`, `/actuators`, `/status=`) get a compact JSON reply.

---

### 1. Move `httpx` to Runtime Dependencies in `pyproject.toml`

Move `"httpx>=0.28.0",` from `[dependency-groups] dev` up into `[project] dependencies`:

```toml
dependencies = [
    "fastapi-mqtt>=3.0.0",
    "fastapi[standard]>=0.141.1",
    "gpiozero>=2.0.1.post3",
    "httpx>=0.28.0",
    "jinja2>=3.1.6",
    "paho-mqtt>=2.1.0",
    "pwdlib[bcrypt]>=0.2.1",
    "python-dotenv>=1.0.1",
    "sqlalchemy>=2.0.36",
    "uvicorn>=0.34.0",
]

[dependency-groups]
dev = [
    "pytest>=8.3.0",
    "pytest-asyncio>=0.25.0",
]
```

---

### 2. Remove the Duplicate Weather Block in `.env.example`

Delete the repeated lines `24–26` so the weather section appears once:

```dotenv
# Mirror Kiosk Weather (Open-Meteo — free, no API key)
WEATHER_LAT=54.0090
WEATHER_LON=-6.4049
WEATHER_CITY=Dundalk

PI_MQTT_HOST=your-aws-domain.com
```

---

### 3. Include `/actuators` and `/status=` in JSON Exception Routing in `main.py`

Update the `if` condition inside both `general_http_exception_handler` (`line 393`) and `validation_exception_handler` (`line 418`):

```python
    if request.url.path.startswith(("/api", "/actuators", "/status=")) or request.url.path == "/keep_alive":
```

---

### 🔍 Predict-Run-Observe Check
Before testing it: why does Python's `str.startswith()` accept a **tuple** `("/api", "/actuators", "/status=")` here, and what would happen if you accidentally passed a **list** `["/api", "/actuators", "/status="]` instead?

Let me know once you've saved those 3 edits!

---

### AI Assistant (2026-11-12 16:13:28 UTC)

*(Obsidian handoff queue in `07 Checkpoint Roadmap and Current Progress.md` is synced — ready whenever you've applied those 3 edits!)*

---

### Student (2026-11-12 16:13:17 UTC)

do it for me

---

### AI Assistant (2026-11-12 16:14:25 UTC)

All 3 cleanups are applied and verified:

1. **`pyproject.toml`**: Moved `"httpx>=0.28.0"` from `[dependency-groups] dev` into `[project] dependencies` so `backend/weather.py` has `httpx` in production Docker builds.
2. **`.env.example`**: Removed the duplicate `WEATHER_LAT`, `WEATHER_LON`, and `WEATHER_CITY` block.
3. **`main.py`**: Expanded both exception handlers (`general_http_exception_handler` & `validation_exception_handler`) to check `request.url.path.startswith(("/api", "/actuators", "/status=")) or request.url.path == "/keep_alive"` — verified via `TestClient` that unauthenticated `POST /actuators/led/on` now returns `401 application/json {'detail': 'Authentication required. Please log in.'}`.
4. **`07 Checkpoint Roadmap and Current Progress.md`**: Cleared the pending code snippet queue.

---

## Thread `cdffd5a8`

### Student (2026-11-13 11:21:29 UTC)

run this

---

### AI Assistant (2026-11-13 11:22:51 UTC)

The Mirror Haven FastAPI server is running in the background via `.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000`:

- **URL**: http://127.0.0.1:8000
- **Status**: `Application startup complete` (MQTT broker version 5 connected, Uvicorn listening on port `8000`).

*(Note: `uv run uvicorn` hit a Windows OneDrive junction trampoline error, so it was launched directly with `.venv\Scripts\python.exe -m uvicorn`.)*

---

### Student (2026-11-13 11:28:49 UTC)

where is my database

---

### AI Assistant (2026-11-13 11:28:56 UTC)

Your SQLite database is at:

- `readings.db` (`32,768` bytes, last updated `13/11/2026 11:24:36`)

It is configured in `database.py` via `SQLALCHEMY_DATABASE_URL` (defaulting to `sqlite:///./data/readings.db`).

---

### Student (2026-11-13 11:29:24 UTC)

how can i see it

---

### AI Assistant (2026-11-13 11:29:25 UTC)

You have a few quick options to inspect `readings.db`:

### 1. Directly inside VS Code (Easiest)
Install the **SQLite Viewer** extension (`qwtel.sqlite-viewer`) from the VS Code Extensions marketplace. Once installed, clicking `readings.db` opens an interactive table browser instead of the binary file warning.

### 2. Via your `.venv` Python in the terminal (No extra tools)
Run this from `iot_ica_roman_korol`:

```powershell
# List tables
.\.venv\Scripts\python.exe -c "import sqlite3; con = sqlite3.connect('data/readings.db'); print(con.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall())"

# View latest 10 readings
.\.venv\Scripts\python.exe -c "import sqlite3; con = sqlite3.connect('data/readings.db'); print(*con.execute('SELECT * FROM reading ORDER BY id DESC LIMIT 10').fetchall(), sep='\n')"
```

### 3. Desktop GUI
Open it in **DB Browser for SQLite** (free standalone app) to browse the `user` and `reading` tables and run SQL queries visually.

### 4. Through the running FastAPI app
With the server running and logged in, open `http://127.0.0.1:8000/api/readings` or `http://127.0.0.1:8000/docs` in your browser.

---

### Student (2026-11-13 11:31:35 UTC)

show the http stuff in terminal

---

### AI Assistant (2026-11-13 11:31:39 UTC)

The background server is currently logging HTTP requests to `task-11.log`. Recent output:

```text
INFO:     127.0.0.1:50474 - "GET /keep_alive HTTP/1.1" 200 OK
INFO:     127.0.0.1:50474 - "GET /api/readings?limit=20 HTTP/1.1" 200 OK
```

### Watch it live in your VS Code terminal
Run this in PowerShell to stream the live HTTP logs without restarting the server:

```powershell
Get-Content "C:\Users\roman\.gemini\antigravity\brain\cdffd5a8-e771-40ca-8c1f-20a75f224e44\.system_generated\tasks\task-11.log" -Wait -Tail 20
```

*(If you'd rather run Uvicorn directly in your own VS Code terminal, let me know and I'll stop the background process so port `8000` is free for `.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload`.)*

---

### Student (2026-11-13 11:37:15 UTC)

im going to present this now for the checkpoint what i have currently what do i do

---

### AI Assistant (2026-11-13 11:37:15 UTC)

You're in great shape for the checkpoint—your server is already running at **http://127.0.0.1:8000** and connected to MQTT. Here is a quick 5-minute demo flow to follow:

### Before You Start (30 seconds)
1. Open a VS Code terminal and run this so the lecturer can see live HTTP requests in real time:
   ```powershell
   Get-Content "C:\Users\roman\.gemini\antigravity\brain\cdffd5a8-e771-40ca-8c1f-20a75f224e44\.system_generated\tasks\task-11.log" -Wait -Tail 20
   ```
2. Open **http://127.0.0.1:8000** in your browser (make sure you're logged out first if you want to show the login gate).

---

### Demo Walkthrough Order

1. **Auth & Security Gate (`/login`)**
   - Show that protected routes redirect to `/login` when unauthenticated (bcrypt password hashing + HMAC-signed session cookies in `auth.py`, no default credentials leaked in the UI).
   - Log in.

2. **Dashboard (`/`) & Live Telemetry**
   - Point out the **1s `/keep_alive` polling** and **5s `/api/readings?limit=20`** activity stream in the terminal logs.
   - Toggle the **Light/Dark theme** button (`localStorage` persistence).
   - Click the **LED (`On/Off/Auto`)**, **Switch**, and **Buzzer** controls—show the `POST /actuators/...` logs in the terminal, the new rows appearing in the activity table, and mention they persist to `readings.db` via SQLAlchemy 2.0 (`models.py`).
   - Highlight the **Routine Analytics KPIs** (`analytics.py`).

3. **Smart Mirror Kiosk Mode (`/mirror`)**
   - Switch to the **Mirror** tab: high-contrast `#000000`/`#FFFFFF` layout, live clock, time-of-day greeting, Open-Meteo weather (`GET /api/weather` with 10-minute cache & stale fallback in `weather.py`), device status dots, and 60s no-motion burn-in dimming.

4. **API & Schemas (`/docs`)**
   - Briefly open **http://127.0.0.1:8000/docs** to show the typed FastAPI endpoints and Pydantic v2 schemas (`schemas.py`).

5. **Docker, Broker Security & TLS Proxy (Code Walkthrough)**
   - Show `docker-compose.yml`, `Dockerfile` (`uv` + Python), `mosquitto.conf` + `acl` (`allow_anonymous false` + topic ACLs), `nginx.conf` (TLS reverse proxy for `mirrorhaven.tech`), and `init_security.sh`.

6. **What's Next (Step 5)**
   - State clearly: deploying the Docker stack to AWS EC2 Ubuntu, pointing `mirrorhaven.tech` DNS + Let's Encrypt Certbot TLS, and completing `hardware/pi_client.py` on the Raspberry Pi 3B+ (servos pending delivery).

Good luck with the checkpoint!

---

### Student (2026-11-13 11:39:41 UTC)

where is keep alive

---

### AI Assistant (2026-11-13 11:39:44 UTC)

`/keep_alive` lives in two places:

- **Backend endpoint**: `main.py` (`@app.get("/keep_alive")`) — computes live routine analytics from the DB and returns the current `data` state dict as JSON.
- **Frontend 1s polling loop**: `main.js` (`pollKeepAlive()`) — calls `fetch('/keep_alive', ...)` every `1000ms` (`POLL_MS`), redirects to `/login` on `401`, and passes the JSON into `renderState(data)` (`main.js`).

---

### Student (2026-11-13 11:42:15 UTC)

uv run python -m uvicorn main:app --reload --port 8000(Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned) ; (& "c:\Users\roman\OneDrive - Dundalk Institute of Technology\Year 3\IoT Development\iot_ica_roman_korol\.venv\Scripts\Activate.ps1")
INFO:     Will watch for changes in these directories: ['C:\\Users\\roman\\OneDrive - Dundalk Institute of Technology\\Year 3\\IoT Development\\iot_ica_roman_korol']
ERROR:    [WinError 10013] An attempt was made to access a socketin a way forbidden by its access permissions
(mirror-haven) PS C:\Users\roman\OneDrive - Dundalk Institute of Technology\Year 3\IoT Development\iot_ica_roman_korol>

---

### AI Assistant (2026-11-13 11:42:20 UTC)

I stopped the background server (`task-11`), so port `8000` is now free.

Since your `(mirror-haven)` venv is already active in that terminal, run:

```powershell
python -m uvicorn main:app --reload --port 8000
```

---

### Student (2026-11-13 12:27:33 UTC)

how does the backend work

---

### AI Assistant (2026-11-13 12:27:38 UTC)

The backend is a **FastAPI** hub (`main.py`) that acts as a bridge between your **browser**, your **SQLite database**, and your **MQTT broker (Mosquitto)**—with an in-memory `data` dictionary holding the live mirror state.

### 1. Startup & Lifespan (`main.py`)
- On startup, `lifespan()` creates any missing SQLite tables (`Base.metadata.create_all`), ensures an admin user exists (`ensure_admin_user(db)`), computes initial analytics, and connects `FastMQTT` to Mosquitto (`MQTT_HOST`, `MQTT_PORT`, `MQTT_USERNAME`, `MQTT_PASSWORD` from `.env`).
- If Mosquitto isn't running locally, it catches the error and continues in **HTTP-only mode** so you can still demo the web UI.

### 2. Two-Way MQTT Loop (`main.py`)
- **Pi → Backend (Telemetry)**: On connect, FastMQTT subscribes to `sensors/+/status`. When a JSON payload (`{"value": ...}`) arrives, `handle_sensor_telemetry` updates `data["pi_online"]` and `data[sensor_name]` (`pir`, `led`, `switch`, `buzzer`) and calls `record_sensor_reading()` to save it to SQLite.
- **Backend → Pi (Commands)**: When you click an actuator button in the UI (`POST /actuators/{device}/{action}`), `control_actuator()` updates `data`, saves a `Reading` row to SQLite, and calls `publish_mqtt_safe(f"actuators/{device}/command", {"action": normalized})`.

### 3. Authentication & Security (`auth.py`, `main.py`)
- `POST /login` checks the username/password against `User.password_hash` (bcrypt) and sets an `httponly`, `samesite="lax"` signed session cookie (`SESSION_COOKIE_NAME`, 24-hour `max_age=86400`).
- HTML pages (`/`, `/mirror`) redirect to `/login` if the cookie is missing or invalid; API/polling routes use `CurrentUser` (`Depends(get_current_user)`) and return `401` JSON if unauthenticated.

### 4. Database & Live Analytics (`database.py`, `models.py`, `analytics.py`)
- **Tables**: `user` (`User`) and `reading` (`Reading`: `sensor`, `content`, `user_id`, `date_timestamp`) stored in `readings.db`.
- **Analytics**: `compute_routine_analytics(db)` scans `Reading` rows in chronological order to calculate:
  - `total_motion_events` (count of `pir >= 1.0`)
  - `active_session_seconds` (sum of gaps `<= 60s` between consecutive PIR triggers)
  - `last_alarm_latency_seconds` (time from a `buzzer >= 1.0` alarm to the next `pir >= 1.0` motion event)
  - `last_seen_timestamp`

### 5. Routes & Dual Error Handling (`main.py`)
- **Pages**: `/` (dashboard), `/mirror` (kiosk), `/login`, `/logout`.
- **Polling & Control**: `GET /keep_alive` (returns `data` + fresh `analytics`), `POST /actuators/{device}/{action}`, `GET /status={action}` (legacy buzzer route).
- **REST API**: `/api/users`, `/api/readings` (`GET`/`POST`/`DELETE`), `/api/analytics`, and `/api/weather` (calls `weather.py` for Open-Meteo data).
- **Dual Exception Handlers**: Paths starting with `/api`, `/actuators`, `/status=`, or `/keep_alive` return JSON errors; all other routes render `error.html`.

---
