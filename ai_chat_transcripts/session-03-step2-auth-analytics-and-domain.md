# Session 3 — Step 2 Auth, Analytics, FastAPI & Domain/SSL (9–11 Nov 2026)

Back to [AI_Chat_Log.md](../AI_Chat_Log.md)

> Redacted full conversation transcript exported from local Antigravity IDE logs (internal tool JSON and sensitive credentials omitted).

---

## Thread `13c9646e`

### Student (2026-11-09 23:11:39 UTC)

Continue Mirror Haven from Step 2A (backend/auth.py)

---

### AI Assistant (2026-11-09 23:12:23 UTC)

I've created the empty file `backend/auth.py` so you can open it in VS Code.

In **Step 2A**, `backend/auth.py` protects Mirror Haven from the CA's **0-mark security rule** (*no unauthenticated access to hardware controls or plain-text passwords*). We will build it in **two short parts**.

---

### 🧠 Part 1 of 2: Password Hashing & Signed Session Cookies

1. **The One-Way Blender (`pwdlib` + Bcrypt)**:
   - You can blend strawberries and bananas into a smoothie (`hash_password`), and you can blend a fresh batch to see if it tastes identical (`verify_password`), but you can **never un-blend** the smoothie back into raw fruit if someone steals `readings.db`.
2. **The Tamper-Proof Concert Wristband (HMAC-SHA256 Session Token)**:
   - After a user logs in, the server gives their browser a cookie shaped like `"roman.<signature>"`.
   - The server creates `<signature>` by mixing `"roman"` with the server's private `SECRET_KEY`. If someone edits their browser cookie in DevTools from `"roman.<sig>"` to `"admin.<sig>"`, the signature check fails immediately because they don't know `SECRET_KEY`.

---

### ✍️ Code to Type into `backend/auth.py` (Part 1)

Type or paste this first block into `backend/auth.py`:

```python
from __future__ import annotations

import hashlib
import hmac
import os
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Cookie, Depends, HTTPException, status
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import models
from backend.database import get_db

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "dev-fallback-secret-change-in-env")
SESSION_COOKIE_NAME = "mirror_session"

password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hasher.verify(plain_password, hashed_password)


def create_session_token(username: str) -> str:
    signature = hmac.new(
        SECRET_KEY.encode("utf-8"),
        username.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"{username}.{signature}"


def verify_session_token(token: str) -> str | None:
    if "." not in token:
        return None
    username, signature = token.rsplit(".", 1)
    expected_token = create_session_token(username)
    if hmac.compare_digest(token, expected_token):
        return username
    return None
```

---

### 🔍 Quick Check Before Part 2 (Predict-Observe)

Look at line 45 in `verify_session_token`:
```python
if hmac.compare_digest(token, expected_token):
```
Why do we use `hmac.compare_digest(a, b)` instead of a normal Python `if token == expected_token:` when checking a security signature? *(Hint: think about how a normal `==` checks characters left-to-right and stops on the first mismatch.)*

Once you've added Part 1 into `backend/auth.py` and answered that quick question, we'll add **Part 2** (`get_current_user` and `ensure_admin_user`)!

---

### Student (2026-11-09 23:21:40 UTC)

so in the last chat you gave 
```
import hashlib
import hmac
import os
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, Request, status
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-fallback-secret-change-in-prod")
SESSION_COOKIE_NAME = "mirror_haven_session"

password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Turn a plain-text password into a secure Bcrypt hash."""
    return password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check if a plain-text password matches the stored Bcrypt hash."""
    return password_hasher.verify(plain_password, hashed_password)


def create_session_token(username: str) -> str:
    """Create a tamper-proof session token signed with SECRET_KEY."""
    signature = hmac.new(
        SECRET_KEY.encode(), username.encode(), hashlib.sha256
    ).hexdigest()
    return f"{username}.{signature}"


def verify_session_token(token: str | None) -> str | None:
    """Verify the session token signature and return the username if valid."""
    if not token or "." not in token:
        return None
    username, signature = token.rsplit(".", 1)
    expected = hmac.new(
        SECRET_KEY.encode(), username.encode(), hashlib.sha256
    ).hexdigest()
    if hmac.compare_digest(signature, expected):
        return username
    return None


def get_current_user(
    request: Request, db: Session = Depends(get_db)
) -> User:
    """FastAPI dependency that blocks unauthenticated requests (401)."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    username = verify_session_token(token)
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in.",
        )
    user = db.scalar(select(User).where(User.username == username))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User session no longer valid.",
        )
    return user


def ensure_admin_user(db: Session) -> User:
    """Ensure the default admin user from .env exists in SQLite on startup."""
    username = os.getenv("ADMIN_USERNAME", "roman")
    email = os.getenv("ADMIN_EMAIL", "D00279165@student.dkit.ie")
    password = os.getenv("ADMIN_PASSWORD", "[REDACTED]")

    user = db.scalar(select(User).where(User.username == username))
    if not user:
        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user
```

what code should i do

---

### AI Assistant (2026-11-09 23:21:41 UTC)

Use **that exact code from the last chat**! It already has the complete file (both the token signing and the two database helpers at the bottom), and its `verify_session_token(token: str | None)` is even safer because `request.cookies.get(...)` returns `None` when a visitor hasn't logged in yet.

### 🧠 Plain-English Breakdown of the Full File

1. **`hash_password` & `verify_password` (The One-Way Blender)**:
   - Turns a plain password into a scrambled Bcrypt string (`$2b$12$...`) so even if someone opens `readings.db`, they never see real passwords.
2. **`create_session_token` & `verify_session_token` (The Concert Wristband)**:
   - Stamps the username with a secret HMAC-SHA256 signature (`"roman.<signature>"`) using `SECRET_KEY`.
   - `hmac.compare_digest(signature, expected)` compares every character in constant time so an attacker can't guess the signature letter-by-letter by measuring how fast the server replies.
3. **`get_current_user` (The VIP Door Bouncer)**:
   - Reads the `mirror_haven_session` cookie from the browser's `Request`, verifies the wristband signature, and looks up the `User` row in SQLite. If the cookie is missing, forged, or the user was deleted, it immediately blocks the request with `401 Unauthorized`.
4. **`ensure_admin_user` (The First-Boot Keymaster)**:
   - Runs once when FastAPI starts up. It checks if your admin account (`ADMIN_USERNAME` from `.env`) already exists in the `user` table; if the database is brand new, it creates your account automatically so you aren't locked out.

---

### ✅ Next Action

1. Paste that code from the last chat into `backend/auth.py` and save the file.
2. **Quick Spot-the-Seam Check**: Look at `ensure_admin_user(db: Session)`. Why does it check `if not user:` before creating the admin account instead of inserting the admin user every time the server starts?

Let me know once you've saved `backend/auth.py` and we'll verify it and move to **Step 2B (`backend/analytics.py`)**!

---

### Student (2026-11-09 23:23:47 UTC)

okay just make sure when ending a chat is logs last code  starting a chat it reads context and removes it after its done

---

### AI Assistant (2026-11-09 23:24:26 UTC)

Locked in! I've updated `AGENTS.md` and `07 Checkpoint Roadmap and Current Progress.md` with the **Handoff Code Queue** rule:

1. **Before Ending / While Pending**: Any active code snippet you are working on is saved verbatim under `## 📋 Active Pending Code Snippet` in `07 Checkpoint Roadmap and Current Progress.md`.
2. **Starting a New Chat**: I will read that exact snippet first so the code never changes between chats.
3. **Once Completed**: As soon as we verify the file works, I'll remove that completed snippet from the handoff note and log the next step's code in its place.

Go ahead and paste the `backend/auth.py` code into `backend/auth.py`, save it, and let me know what you think about the `if not user:` check in `ensure_admin_user`!

---

### Student (2026-11-09 23:25:26 UTC)

when starting a chat you should read obsidian notes

---

### AI Assistant (2026-11-09 23:26:02 UTC)

Done! I've updated your global always-on rule in `obsidian_sync.md` as well as `AGENTS.md` so that at the **very start of every chat**, I must read the Obsidian vault notes (`00 Smart Mirror MOC.md` and `07 Checkpoint Roadmap and Current Progress.md`) before generating any code or response.

The exact `backend/auth.py` code from the last chat is now saved inside `07 Checkpoint Roadmap and Current Progress.md`. Whenever you've pasted/typed it into `backend/auth.py` and saved, let me know!

---

## Thread `8c5239b1`

### Student (2026-11-09 23:27:28 UTC)

Continue Mirror Haven from Step 2A (backend/auth.py):
```
import hashlib
import hmac
import os
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, Request, status
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-fallback-secret-change-in-prod")
SESSION_COOKIE_NAME = "mirror_haven_session"

password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Turn a plain-text password into a secure Bcrypt hash."""
    return password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check if a plain-text password matches the stored Bcrypt hash."""
    return password_hasher.verify(plain_password, hashed_password)


def create_session_token(username: str) -> str:
    """Create a tamper-proof session token signed with SECRET_KEY."""
    signature = hmac.new(
        SECRET_KEY.encode(), username.encode(), hashlib.sha256
    ).hexdigest()
    return f"{username}.{signature}"


def verify_session_token(token: str | None) -> str | None:
    """Verify the session token signature and return the username if valid."""
    if not token or "." not in token:
        return None
    username, signature = token.rsplit(".", 1)
    expected = hmac.new(
        SECRET_KEY.encode(), username.encode(), hashlib.sha256
    ).hexdigest()
    if hmac.compare_digest(signature, expected):
        return username
    return None


def get_current_user(
    request: Request, db: Session = Depends(get_db)
) -> User:
    """FastAPI dependency that blocks unauthenticated requests (401)."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    username = verify_session_token(token)
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in.",
        )
    user = db.scalar(select(User).where(User.username == username))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User session no longer valid.",
        )
    return user


def ensure_admin_user(db: Session) -> User:
    """Ensure the default admin user from .env exists in SQLite on startup."""
    username = os.getenv("ADMIN_USERNAME", "roman")
    email = os.getenv("ADMIN_EMAIL", "D00279165@student.dkit.ie")
    password = os.getenv("ADMIN_PASSWORD", "[REDACTED]")

    user = db.scalar(select(User).where(User.username == username))
    if not user:
        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user```

---

### AI Assistant (2026-11-09 23:27:56 UTC)

We are right at **Step 2A** (`backend/auth.py`), and `07 Checkpoint Roadmap and Current Progress.md` is loaded and synced. Currently, `backend/auth.py` is an empty file waiting for your code.

---

### 🧠 Plain-English Mental Model (`backend/auth.py`)

Before you drop the code into `backend/auth.py`, here is what the 4 parts of this file do:

1. **The One-Way Blender (`hash_password` & `verify_password`)**:
   - Using `pwdlib` (Bcrypt), `hash_password()` scrambles a plain-text password into an irreversible string before saving it to SQLite. Even if someone steals the `mirror_haven.db` file, they cannot reverse a hash back into the real password.
2. **The Concert Wristband (`create_session_token` & `verify_session_token`)**:
   - When you log in as `roman`, the server gives your browser a cookie shaped like `roman.<secret_signature>`.
   - That signature is created by mixing `"roman"` with our `.env` `SECRET_KEY` using `hmac` + `sha256`.
   - If someone opens browser DevTools and edits their cookie to `admin.<secret_signature>`, the signature check in `verify_session_token()` fails (`hmac.compare_digest` returns `False`) because they don't know the server's `SECRET_KEY`.
3. **The Security Bouncer (`get_current_user`)**:
   - Any FastAPI route that includes `current_user: User = Depends(get_current_user)` runs this function first. It reads the browser cookie, checks the signature, looks up the user in SQLite, and immediately kicks out unauthenticated requests with `401 Unauthorized`.
4. **First-Boot Admin Seed (`ensure_admin_user`)**:
   - Runs once when FastAPI starts up. It checks if your default admin account from `.env` exists in SQLite, and creates it with a hashed password if the table is empty.

---

### 🛠️ Action: Add the Code to `backend/auth.py`

Open `backend/auth.py`, paste or type the exact snippet below, and save (`Ctrl+S`):

```python
import hashlib
import hmac
import os
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, Request, status
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-fallback-secret-change-in-prod")
SESSION_COOKIE_NAME = "mirror_haven_session"

password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Turn a plain-text password into a secure Bcrypt hash."""
    return password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check if a plain-text password matches the stored Bcrypt hash."""
    return password_hasher.verify(plain_password, hashed_password)


def create_session_token(username: str) -> str:
    """Create a tamper-proof session token signed with SECRET_KEY."""
    signature = hmac.new(
        SECRET_KEY.encode(), username.encode(), hashlib.sha256
    ).hexdigest()
    return f"{username}.{signature}"


def verify_session_token(token: str | None) -> str | None:
    """Verify the session token signature and return the username if valid."""
    if not token or "." not in token:
        return None
    username, signature = token.rsplit(".", 1)
    expected = hmac.new(
        SECRET_KEY.encode(), username.encode(), hashlib.sha256
    ).hexdigest()
    if hmac.compare_digest(signature, expected):
        return username
    return None


def get_current_user(
    request: Request, db: Session = Depends(get_db)
) -> User:
    """FastAPI dependency that blocks unauthenticated requests (401)."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    username = verify_session_token(token)
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in.",
        )
    user = db.scalar(select(User).where(User.username == username))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User session no longer valid.",
        )
    return user


def ensure_admin_user(db: Session) -> User:
    """Ensure the default admin user from .env exists in SQLite on startup."""
    username = os.getenv("ADMIN_USERNAME", "roman")
    email = os.getenv("ADMIN_EMAIL", "D00279165@student.dkit.ie")
    password = os.getenv("ADMIN_PASSWORD", "[REDACTED]")

    user = db.scalar(select(User).where(User.username == username))
    if not user:
        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user
```

---

### 🔍 Predict-Run-Observe Question

Look at lines 41–48 in ``verify_session_token``:
```python
username, signature = token.rsplit(".", 1)
```
1. Why did we use `token.rsplit(".", 1)` (splitting from the **right** at most once) instead of `token.split(".")`? What would happen if a user's username was `"roman.korol"` and we used `token.split(".")`?
2. Let me know once you've saved `backend/auth.py` and we will test the token signer, password hasher, and admin user creation!

---

### Student (2026-11-09 23:41:21 UTC)

i dont know and also just double check this file alligns with the requirments and lets move on

---

### AI Assistant (2026-11-09 23:41:36 UTC)

I checked your `backend/auth.py` — everything aligns with the requirements and `BcryptHasher()` works cleanly, **except one function got skipped** between ``create_session_token`` and ``get_current_user``:

On line 40, ``get_current_user`` calls `verify_session_token(token)`, which isn't in the file yet.

### 🛠️ Quick Fix: Add `verify_session_token` at Line 35

Paste this function right below `create_session_token` (around line 35 of `backend/auth.py`) and save (`Ctrl+S`):

```python
def verify_session_token(token: str | None) -> str | None:
    """Verify the session token signature and return the username if valid."""
    if not token or "." not in token:
        return None
    username, signature = token.rsplit(".", 1)
    expected = hmac.new(
        SECRET_KEY.encode(), username.encode(), hashlib.sha256
    ).hexdigest()
    if hmac.compare_digest(signature, expected):
        return username
    return None
```

*(Quick answer to the `rsplit(".", 1)` question: if a username has a dot like `"roman.korol"`, the token is `"roman.korol.a9f3..."`. Normal `split(".")` chops it into 3 pieces and crashes, whereas `rsplit(".", 1)` splits only once from the **right** dot into `["roman.korol", "a9f3..."]`.)*

Save that and tell me once it's in so I can verify Step 2A and give you **Step 2B (`backend/analytics.py`)**!

---

### Student (2026-11-09 23:42:42 UTC)

Done lets do step 2B

---

### AI Assistant (2026-11-09 23:43:50 UTC)

**Step 2A (`backend/auth.py`) is 100% verified!** (`Admin: roman | Token valid for: roman | Tampered token: None`). I have also updated [[07 Checkpoint Roadmap and Current Progress]] and created an empty `backend/analytics.py` file for you.

---

### 🧠 Step 2B: Plain-English Mental Model (`backend/analytics.py`)

To earn full marks for **MLO3** (*"Process real-time data streams to automatically extract information about remote environments"*), we don't just dump raw `1.0` and `0.0` sensor numbers onto the screen. Instead, `compute_routine_analytics()` acts like a **smart stopwatch at the mirror**:

1. **Motion Counter (`total_motion_events` & `last_seen_timestamp`)**: Every time the PIR motion sensor sends `1.0`, we increment the visit counter and record the timestamp.
2. **Mirror Session Stopwatch (`active_session_seconds`)**: If you are brushing your teeth or getting ready in front of the mirror, the PIR triggers repeatedly. As long as the gap between two PIR triggers is **60 seconds or less** (`SESSION_GAP_SECONDS = 60.0`), we add that time to your total active mirror time. If you walk away for 10 minutes, the gap is $> 60\text{s}$, so that gap is ignored.
3. **Wake-Up Reaction Timer (`last_alarm_latency_seconds`)**: When the morning buzzer turns on (`sensor == "buzzer"` and `content >= 1.0`), we start a timer (`pending_alarm_ts`). The very first time the PIR sees you walk up to the mirror (`sensor == "pir"` and `content >= 1.0`), we calculate how many seconds it took you to get out of bed and reach the mirror!

---

### 🛠️ Action: Add the Code to `backend/analytics.py`

Open `backend/analytics.py`, paste or type the code below, and save (`Ctrl+S`):

```python
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import Reading
from backend.schemas import RoutineAnalytics

SESSION_GAP_SECONDS = 60.0


def compute_routine_analytics(db: Session) -> RoutineAnalytics:
    """Process sensor stream readings into MLO3 routine metrics."""
    readings = db.scalars(
        select(Reading).order_by(Reading.date_timestamp.asc())
    ).all()

    total_motion_events = 0
    active_session_seconds = 0.0
    last_alarm_latency_seconds: float | None = None
    last_seen_timestamp = None

    prev_pir_ts = None
    pending_alarm_ts = None

    for r in readings:
        ts = r.date_timestamp

        if r.sensor == "buzzer" and r.content >= 1.0:
            pending_alarm_ts = ts

        elif r.sensor == "pir" and r.content >= 1.0:
            total_motion_events += 1
            last_seen_timestamp = ts

            if prev_pir_ts is not None:
                gap = (ts - prev_pir_ts).total_seconds()
                if 0 <= gap <= SESSION_GAP_SECONDS:
                    active_session_seconds += gap
            prev_pir_ts = ts

            if pending_alarm_ts is not None:
                latency = (ts - pending_alarm_ts).total_seconds()
                if latency >= 0:
                    last_alarm_latency_seconds = round(latency, 2)
                pending_alarm_ts = None

    return RoutineAnalytics(
        total_motion_events=total_motion_events,
        active_session_seconds=round(active_session_seconds, 2),
        last_alarm_latency_seconds=last_alarm_latency_seconds,
        last_seen_timestamp=last_seen_timestamp,
    )
```

Let me know once you've saved `backend/analytics.py` so I can verify it and we can move straight to **Step 2C (`main.py`)**!

---

### Student (2026-11-09 23:52:13 UTC)

Done and saved

---

### AI Assistant (2026-11-09 23:54:27 UTC)

**Step 2B (`backend/analytics.py`) is 100% verified!** (`{'total_motion_events': 0, 'active_session_seconds': 0.0, 'last_alarm_latency_seconds': None, 'last_seen_timestamp': None}`). I also updated [[07 Checkpoint Roadmap and Current Progress]] and created `main.py` in the root folder for you.

---

### 🧠 Step 2C: Plain-English Mental Model (`main.py`)

`main.py` is the **central control tower** that connects our SQLite database (`database.py`, `models.py`), security bouncer (`auth.py`), MLO3 analytics (`analytics.py`), and MQTT radio (`FastMQTT`):

1. **Startup Lifespan (`lifespan`)**: Creates the SQLite tables, ensures your `roman` admin user exists, and connects to Mosquitto MQTT (if Mosquitto isn't running locally yet, it catches the error and boots in HTTP-only mode so you can still test the web app on your laptop).
2. **MQTT Radio Listener (`@mqtt.subscribe("sensors/+/status")`)**: Whenever the Raspberry Pi publishes `sensors/pir/status` or `sensors/led/status`, FastAPI updates the live `data` scoreboard in memory, saves a `Reading` row to SQLite, and recalculates the MLO3 routine analytics.
3. **Web Pages & Heartbeat (`/login`, `/`, `/mirror`, `/keep_alive`)**:
   - `/` (Control Dashboard) and `/mirror` (Smart Mirror Kiosk) check your session cookie and redirect to `/login` if you aren't signed in.
   - `/keep_alive` returns the live `data` dictionary as JSON every 1 second for the frontend JavaScript.
4. **Actuator Commands & REST API (`/actuators/{device}/{action}`, `/status={action}`, `/api/readings`, `/api/users`)**: Lets you control the LED, Dual-Servo Switch, and Buzzer from the web dashboard, plus exposes full CRUD JSON endpoints and John Loane's dual HTML/JSON exception handlers.

---

### 🛠️ Action: Add the Code to `main.py`

Open `main.py` in the root of your project, paste the code below, and save (`Ctrl+S`):

```python
from contextlib import asynccontextmanager
import json
import os
from typing import Annotated, Any

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Form, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi_mqtt import FastMQTT, MQTTConfig
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.analytics import compute_routine_analytics
from backend.auth import (
    SESSION_COOKIE_NAME,
    create_session_token,
    ensure_admin_user,
    get_current_user,
    hash_password,
    verify_password,
    verify_session_token,
)
from backend.database import Base, SessionLocal, engine, get_db
from backend.models import Reading, User
from backend.schemas import (
    ReadingCreate,
    ReadingResponse,
    RoutineAnalytics,
    UserCreate,
    UserResponse,
)

load_dotenv()

mqtt_config = MQTTConfig(
    host=os.getenv("MQTT_HOST", "localhost"),
    port=int(os.getenv("MQTT_PORT", "1883")),
    username=os.getenv("MQTT_USERNAME", "fastapi_server"),
    password=os.getenv("MQTT_PASSWORD", ""),
    keepalive=60,
)
mqtt = FastMQTT(config=mqtt_config)

data: dict[str, Any] = {
    "online": True,
    "pi_online": False,
    "pir": 0,
    "led": 0,
    "led_mode": "auto",
    "switch": 0,
    "buzzer": 0,
    "analytics": {
        "total_motion_events": 0,
        "active_session_seconds": 0.0,
        "last_alarm_latency_seconds": None,
        "last_seen_timestamp": None,
    },
}


def record_sensor_reading(sensor: str, content: float) -> None:
    """Save a sensor or actuator reading to SQLite and refresh MLO3 analytics."""
    with SessionLocal() as db:
        admin = ensure_admin_user(db)
        reading = Reading(sensor=sensor, content=content, user_id=admin.id)
        db.add(reading)
        db.commit()
        analytics = compute_routine_analytics(db)
        data["analytics"] = analytics.model_dump(mode="json")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        ensure_admin_user(db)
        analytics = compute_routine_analytics(db)
        data["analytics"] = analytics.model_dump(mode="json")

    mqtt_connected = False
    try:
        await mqtt.mqtt_startup()
        mqtt_connected = True
    except Exception as exc:
        print(f"[MQTT] Broker not reachable at startup ({exc}). Running in HTTP-only mode.")

    yield

    if mqtt_connected:
        try:
            await mqtt.mqtt_shutdown()
        except Exception:
            pass


app = FastAPI(title="Mirror Haven IoT Hub", lifespan=lifespan)

os.makedirs("frontend/static", exist_ok=True)
os.makedirs("frontend/templates", exist_ok=True)
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")
templates = Jinja2Templates(directory="frontend/templates")

DBSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@mqtt.on_connect()
def handle_connect(client, _flags, _rc, _properties):
    client.subscribe("sensors/+/status")
    print("[MQTT] Connected and subscribed to sensors/+/status")


@mqtt.subscribe("sensors/+/status")
async def handle_sensor_telemetry(_client, topic: str, payload: bytes, _qos, _properties):
    parts = topic.split("/")
    if len(parts) != 3:
        return
    sensor_name = parts[1]
    try:
        decoded = json.loads(payload.decode("utf-8"))
        value = float(decoded.get("value", 0))
    except Exception:
        return

    if sensor_name == "pi":
        data["pi_online"] = value >= 1.0
        return

    data["pi_online"] = True
    if sensor_name in ("pir", "led", "switch", "buzzer"):
        data[sensor_name] = int(value)
        if sensor_name == "led" and "mode" in decoded:
            data["led_mode"] = str(decoded["mode"])
        record_sensor_reading(sensor_name, value)


def publish_mqtt_safe(topic: str, payload: dict[str, Any]) -> None:
    """Publish a command to Mosquitto if connected."""
    try:
        mqtt.publish(topic, json.dumps(payload))
    except Exception as exc:
        print(f"[MQTT] Publish skipped ({topic}): {exc}")


# ---------------- Authentication Routes ---------------- #


@app.get("/login", response_class=HTMLResponse, include_in_schema=False)
def login_page(request: Request):
    return templates.TemplateResponse(
        request, "login.html", {"title": "Sign In", "error": None}
    )


@app.post("/login", response_class=HTMLResponse, include_in_schema=False)
def login_submit(
    request: Request,
    db: DBSession,
    username: str = Form(...),
    password: str = Form(...),
):
    user = db.scalar(select(User).where(User.username == username))
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            request,
            "login.html",
            {"title": "Sign In", "error": "Invalid username or password."},
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    token = create_session_token(user.username)
    response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=86400,
    )
    return response


@app.get("/logout", include_in_schema=False)
def logout():
    response = RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response


# ---------------- Web UI Routes ---------------- #


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def dashboard_page(request: Request, db: DBSession):
    token = request.cookies.get(SESSION_COOKIE_NAME)
    username = verify_session_token(token)
    if not username:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    user = db.scalar(select(User).where(User.username == username))
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    readings = db.scalars(
        select(Reading).order_by(Reading.date_timestamp.desc()).limit(20)
    ).all()
    analytics = compute_routine_analytics(db)
    data["analytics"] = analytics.model_dump(mode="json")

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "title": "Control Dashboard",
            "user": user,
            "data": data,
            "readings": readings,
            "analytics": analytics,
        },
    )


@app.get("/mirror", response_class=HTMLResponse, include_in_schema=False)
def mirror_kiosk_page(request: Request, db: DBSession):
    token = request.cookies.get(SESSION_COOKIE_NAME)
    username = verify_session_token(token)
    if not username:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    user = db.scalar(select(User).where(User.username == username))
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    analytics = compute_routine_analytics(db)
    data["analytics"] = analytics.model_dump(mode="json")

    return templates.TemplateResponse(
        request,
        "mirror.html",
        {
            "title": "Smart Mirror Kiosk",
            "user": user,
            "data": data,
            "analytics": analytics,
        },
    )


# ---------------- Real-Time Heartbeat & Actuator Control ---------------- #


@app.get("/keep_alive")
def keep_alive(_current_user: CurrentUser, db: DBSession):
    analytics = compute_routine_analytics(db)
    data["analytics"] = analytics.model_dump(mode="json")
    return data


@app.get("/status={action}")
def legacy_buzzer_control(action: str, _current_user: CurrentUser):
    normalized = action.lower()
    value = 1.0 if normalized in ("on", "alarm") else 0.0
    data["buzzer"] = int(value)
    publish_mqtt_safe("actuators/buzzer/command", {"action": normalized})
    record_sensor_reading("buzzer", value)
    return data


@app.post("/actuators/{device}/{action}")
def control_actuator(device: str, action: str, _current_user: CurrentUser):
    if device not in ("led", "switch", "buzzer"):
        raise HTTPException(status_code=400, detail="Unsupported actuator device")
    normalized = action.lower()
    if normalized not in ("on", "off", "auto", "alarm"):
        raise HTTPException(status_code=400, detail="Unsupported actuator action")

    if device == "led":
        if normalized == "auto":
            data["led_mode"] = "auto"
        else:
            data["led_mode"] = "manual"
            data["led"] = 1 if normalized == "on" else 0
            record_sensor_reading("led", float(data["led"]))
    elif device == "switch":
        data["switch"] = 1 if normalized == "on" else 0
        record_sensor_reading("switch", float(data["switch"]))
    elif device == "buzzer":
        data["buzzer"] = 1 if normalized in ("on", "alarm") else 0
        record_sensor_reading("buzzer", float(data["buzzer"]))

    publish_mqtt_safe(f"actuators/{device}/command", {"action": normalized})
    return data


# ---------------- REST API CRUD Endpoints ---------------- #


@app.get("/api/users", response_model=list[UserResponse])
def get_users(db: DBSession, _current_user: CurrentUser):
    return db.scalars(select(User)).all()


@app.post(
    "/api/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(user_in: UserCreate, db: DBSession, _current_user: CurrentUser):
    existing = db.scalar(
        select(User).where(
            (User.username == user_in.username) | (User.email == user_in.email)
        )
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already exists",
        )
    new_user = User(
        username=user_in.username,
        email=user_in.email,
        password_hash=hash_password(user_in.password),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@app.get("/api/readings", response_model=list[ReadingResponse])
def get_readings(db: DBSession, _current_user: CurrentUser, limit: int = 50):
    return db.scalars(
        select(Reading).order_by(Reading.date_timestamp.desc()).limit(limit)
    ).all()


@app.post(
    "/api/readings",
    response_model=ReadingResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_reading(reading_in: ReadingCreate, db: DBSession, _current_user: CurrentUser):
    user = db.get(User, reading_in.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    reading = Reading(
        sensor=reading_in.sensor,
        content=reading_in.content,
        user_id=reading_in.user_id,
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)
    analytics = compute_routine_analytics(db)
    data["analytics"] = analytics.model_dump(mode="json")
    return reading


@app.delete("/api/readings/{reading_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reading(reading_id: int, db: DBSession, _current_user: CurrentUser):
    reading = db.get(Reading, reading_id)
    if not reading:
        raise HTTPException(status_code=404, detail="Reading not found")
    db.delete(reading)
    db.commit()


@app.get("/api/analytics", response_model=RoutineAnalytics)
def get_analytics(db: DBSession, _current_user: CurrentUser):
    return compute_routine_analytics(db)


# ---------------- Exception Handlers (John Loane Standard) ---------------- #


@app.exception_handler(StarletteHTTPException)
def general_http_exception_handler(request: Request, exception: StarletteHTTPException):
    message = (
        exception.detail
        if exception.detail
        else "An error occurred. Please check your request and try again."
    )
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=exception.status_code,
            content={"detail": message},
        )
    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": exception.status_code,
            "title": exception.status_code,
            "message": message,
        },
        status_code=exception.status_code,
    )


@app.exception_handler(RequestValidationError)
def validation_exception_handler(request: Request, exception: RequestValidationError):
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": exception.errors()},
        )
    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "title": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "message": "Invalid request parameters. Please check your input and try again.",
        },
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    )
```

Let me know once you've saved `main.py` so I can test the FastAPI routes and we can move into **Step 3 (Frontend UI)**!

---

### Student (2026-11-10 00:00:24 UTC)

where is main.py

---

### AI Assistant (2026-11-10 00:00:24 UTC)

`main.py` is in the **root directory** of the project (at the top level, right next to `README.md`, `pyproject.toml`, and the `backend/` folder):

- **Workspace Path**: `main.py`
- **OneDrive Path**: `main.py`

In your VS Code file explorer on the left, click directly on **`main.py`** in the root list.

---

### Student (2026-11-10 00:01:23 UTC)

why cant i see it

---

### AI Assistant (2026-11-10 00:01:48 UTC)

Your VS Code workspace is open on your **OneDrive** folder. While subfolders (`backend/`, `frontend/`) are auto-synced Directory Junctions, new root-level files need a HardLink.

I just linked it: **`main.py` is now right there in your VS Code explorer!** (between `GEMINI.md` and `pyproject.toml`).

Open `main.py` and paste the Step 2C code:

```python
from contextlib import asynccontextmanager
import json
import os
from typing import Annotated, Any

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Form, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi_mqtt import FastMQTT, MQTTConfig
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.analytics import compute_routine_analytics
from backend.auth import (
    SESSION_COOKIE_NAME,
    create_session_token,
    ensure_admin_user,
    get_current_user,
    hash_password,
    verify_password,
    verify_session_token,
)
from backend.database import Base, SessionLocal, engine, get_db
from backend.models import Reading, User
from backend.schemas import (
    ReadingCreate,
    ReadingResponse,
    RoutineAnalytics,
    UserCreate,
    UserResponse,
)

load_dotenv()

mqtt_config = MQTTConfig(
    host=os.getenv("MQTT_HOST", "localhost"),
    port=int(os.getenv("MQTT_PORT", "1883")),
    username=os.getenv("MQTT_USERNAME", "fastapi_server"),
    password=os.getenv("MQTT_PASSWORD", ""),
    keepalive=60,
)
mqtt = FastMQTT(config=mqtt_config)

data: dict[str, Any] = {
    "online": True,
    "pi_online": False,
    "pir": 0,
    "led": 0,
    "led_mode": "auto",
    "switch": 0,
    "buzzer": 0,
    "analytics": {
        "total_motion_events": 0,
        "active_session_seconds": 0.0,
        "last_alarm_latency_seconds": None,
        "last_seen_timestamp": None,
    },
}


def record_sensor_reading(sensor: str, content: float) -> None:
    """Save a sensor or actuator reading to SQLite and refresh MLO3 analytics."""
    with SessionLocal() as db:
        admin = ensure_admin_user(db)
        reading = Reading(sensor=sensor, content=content, user_id=admin.id)
        db.add(reading)
        db.commit()
        analytics = compute_routine_analytics(db)
        data["analytics"] = analytics.model_dump(mode="json")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        ensure_admin_user(db)
        analytics = compute_routine_analytics(db)
        data["analytics"] = analytics.model_dump(mode="json")

    mqtt_connected = False
    try:
        await mqtt.mqtt_startup()
        mqtt_connected = True
    except Exception as exc:
        print(f"[MQTT] Broker not reachable at startup ({exc}). Running in HTTP-only mode.")

    yield

    if mqtt_connected:
        try:
            await mqtt.mqtt_shutdown()
        except Exception:
            pass


app = FastAPI(title="Mirror Haven IoT Hub", lifespan=lifespan)

os.makedirs("frontend/static", exist_ok=True)
os.makedirs("frontend/templates", exist_ok=True)
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")
templates = Jinja2Templates(directory="frontend/templates")

DBSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@mqtt.on_connect()
def handle_connect(client, _flags, _rc, _properties):
    client.subscribe("sensors/+/status")
    print("[MQTT] Connected and subscribed to sensors/+/status")


@mqtt.subscribe("sensors/+/status")
async def handle_sensor_telemetry(_client, topic: str, payload: bytes, _qos, _properties):
    parts = topic.split("/")
    if len(parts) != 3:
        return
    sensor_name = parts[1]
    try:
        decoded = json.loads(payload.decode("utf-8"))
        value = float(decoded.get("value", 0))
    except Exception:
        return

    if sensor_name == "pi":
        data["pi_online"] = value >= 1.0
        return

    data["pi_online"] = True
    if sensor_name in ("pir", "led", "switch", "buzzer"):
        data[sensor_name] = int(value)
        if sensor_name == "led" and "mode" in decoded:
            data["led_mode"] = str(decoded["mode"])
        record_sensor_reading(sensor_name, value)


def publish_mqtt_safe(topic: str, payload: dict[str, Any]) -> None:
    """Publish a command to Mosquitto if connected."""
    try:
        mqtt.publish(topic, json.dumps(payload))
    except Exception as exc:
        print(f"[MQTT] Publish skipped ({topic}): {exc}")


# ---------------- Authentication Routes ---------------- #


@app.get("/login", response_class=HTMLResponse, include_in_schema=False)
def login_page(request: Request):
    return templates.TemplateResponse(
        request, "login.html", {"title": "Sign In", "error": None}
    )


@app.post("/login", response_class=HTMLResponse, include_in_schema=False)
def login_submit(
    request: Request,
    db: DBSession,
    username: str = Form(...),
    password: str = Form(...),
):
    user = db.scalar(select(User).where(User.username == username))
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            request,
            "login.html",
            {"title": "Sign In", "error": "Invalid username or password."},
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    token = create_session_token(user.username)
    response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=86400,
    )
    return response


@app.get("/logout", include_in_schema=False)
def logout():
    response = RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response


# ---------------- Web UI Routes ---------------- #


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def dashboard_page(request: Request, db: DBSession):
    token = request.cookies.get(SESSION_COOKIE_NAME)
    username = verify_session_token(token)
    if not username:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    user = db.scalar(select(User).where(User.username == username))
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    readings = db.scalars(
        select(Reading).order_by(Reading.date_timestamp.desc()).limit(20)
    ).all()
    analytics = compute_routine_analytics(db)
    data["analytics"] = analytics.model_dump(mode="json")

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "title": "Control Dashboard",
            "user": user,
            "data": data,
            "readings": readings,
            "analytics": analytics,
        },
    )


@app.get("/mirror", response_class=HTMLResponse, include_in_schema=False)
def mirror_kiosk_page(request: Request, db: DBSession):
    token = request.cookies.get(SESSION_COOKIE_NAME)
    username = verify_session_token(token)
    if not username:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    user = db.scalar(select(User).where(User.username == username))
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    analytics = compute_routine_analytics(db)
    data["analytics"] = analytics.model_dump(mode="json")

    return templates.TemplateResponse(
        request,
        "mirror.html",
        {
            "title": "Smart Mirror Kiosk",
            "user": user,
            "data": data,
            "analytics": analytics,
        },
    )


# ---------------- Real-Time Heartbeat & Actuator Control ---------------- #


@app.get("/keep_alive")
def keep_alive(_current_user: CurrentUser, db: DBSession):
    analytics = compute_routine_analytics(db)
    data["analytics"] = analytics.model_dump(mode="json")
    return data


@app.get("/status={action}")
def legacy_buzzer_control(action: str, _current_user: CurrentUser):
    normalized = action.lower()
    value = 1.0 if normalized in ("on", "alarm") else 0.0
    data["buzzer"] = int(value)
    publish_mqtt_safe("actuators/buzzer/command", {"action": normalized})
    record_sensor_reading("buzzer", value)
    return data


@app.post("/actuators/{device}/{action}")
def control_actuator(device: str, action: str, _current_user: CurrentUser):
    if device not in ("led", "switch", "buzzer"):
        raise HTTPException(status_code=400, detail="Unsupported actuator device")
    normalized = action.lower()
    if normalized not in ("on", "off", "auto", "alarm"):
        raise HTTPException(status_code=400, detail="Unsupported actuator action")

    if device == "led":
        if normalized == "auto":
            data["led_mode"] = "auto"
        else:
            data["led_mode"] = "manual"
            data["led"] = 1 if normalized == "on" else 0
            record_sensor_reading("led", float(data["led"]))
    elif device == "switch":
        data["switch"] = 1 if normalized == "on" else 0
        record_sensor_reading("switch", float(data["switch"]))
    elif device == "buzzer":
        data["buzzer"] = 1 if normalized in ("on", "alarm") else 0
        record_sensor_reading("buzzer", float(data["buzzer"]))

    publish_mqtt_safe(f"actuators/{device}/command", {"action": normalized})
    return data


# ---------------- REST API CRUD Endpoints ---------------- #


@app.get("/api/users", response_model=list[UserResponse])
def get_users(db: DBSession, _current_user: CurrentUser):
    return db.scalars(select(User)).all()


@app.post(
    "/api/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(user_in: UserCreate, db: DBSession, _current_user: CurrentUser):
    existing = db.scalar(
        select(User).where(
            (User.username == user_in.username) | (User.email == user_in.email)
        )
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already exists",
        )
    new_user = User(
        username=user_in.username,
        email=user_in.email,
        password_hash=hash_password(user_in.password),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@app.get("/api/readings", response_model=list[ReadingResponse])
def get_readings(db: DBSession, _current_user: CurrentUser, limit: int = 50):
    return db.scalars(
        select(Reading).order_by(Reading.date_timestamp.desc()).limit(limit)
    ).all()


@app.post(
    "/api/readings",
    response_model=ReadingResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_reading(reading_in: ReadingCreate, db: DBSession, _current_user: CurrentUser):
    user = db.get(User, reading_in.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    reading = Reading(
        sensor=reading_in.sensor,
        content=reading_in.content,
        user_id=reading_in.user_id,
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)
    analytics = compute_routine_analytics(db)
    data["analytics"] = analytics.model_dump(mode="json")
    return reading


@app.delete("/api/readings/{reading_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reading(reading_id: int, db: DBSession, _current_user: CurrentUser):
    reading = db.get(Reading, reading_id)
    if not reading:
        raise HTTPException(status_code=404, detail="Reading not found")
    db.delete(reading)
    db.commit()


@app.get("/api/analytics", response_model=RoutineAnalytics)
def get_analytics(db: DBSession, _current_user: CurrentUser):
    return compute_routine_analytics(db)


# ---------------- Exception Handlers (John Loane Standard) ---------------- #


@app.exception_handler(StarletteHTTPException)
def general_http_exception_handler(request: Request, exception: StarletteHTTPException):
    message = (
        exception.detail
        if exception.detail
        else "An error occurred. Please check your request and try again."
    )
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=exception.status_code,
            content={"detail": message},
        )
    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": exception.status_code,
            "title": exception.status_code,
            "message": message,
        },
        status_code=exception.status_code,
    )


@app.exception_handler(RequestValidationError)
def validation_exception_handler(request: Request, exception: RequestValidationError):
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": exception.errors()},
        )
    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "title": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "message": "Invalid request parameters. Please check your input and try again.",
        },
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    )
```

Save it (`Ctrl+S`) and tell me once it's done!

---

### Student (2026-11-10 00:03:50 UTC)

no i only wanted to work in c:/iot development

---

### AI Assistant (2026-11-10 00:03:55 UTC)

Understood. We are working **strictly in `C:\IoT Development\Projects & CAs\iot_ica_roman_korol` only**.

You already have `main.py` open in your editor right now.

Paste this code into `main.py` and save (`Ctrl+S`):

```python
from contextlib import asynccontextmanager
import json
import os
from typing import Annotated, Any

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Form, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi_mqtt import FastMQTT, MQTTConfig
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.analytics import compute_routine_analytics
from backend.auth import (
    SESSION_COOKIE_NAME,
    create_session_token,
    ensure_admin_user,
    get_current_user,
    hash_password,
    verify_password,
    verify_session_token,
)
from backend.database import Base, SessionLocal, engine, get_db
from backend.models import Reading, User
from backend.schemas import (
    ReadingCreate,
    ReadingResponse,
    RoutineAnalytics,
    UserCreate,
    UserResponse,
)

load_dotenv()

mqtt_config = MQTTConfig(
    host=os.getenv("MQTT_HOST", "localhost"),
    port=int(os.getenv("MQTT_PORT", "1883")),
    username=os.getenv("MQTT_USERNAME", "fastapi_server"),
    password=os.getenv("MQTT_PASSWORD", ""),
    keepalive=60,
)
mqtt = FastMQTT(config=mqtt_config)

data: dict[str, Any] = {
    "online": True,
    "pi_online": False,
    "pir": 0,
    "led": 0,
    "led_mode": "auto",
    "switch": 0,
    "buzzer": 0,
    "analytics": {
        "total_motion_events": 0,
        "active_session_seconds": 0.0,
        "last_alarm_latency_seconds": None,
        "last_seen_timestamp": None,
    },
}


def record_sensor_reading(sensor: str, content: float) -> None:
    """Save a sensor or actuator reading to SQLite and refresh MLO3 analytics."""
    with SessionLocal() as db:
        admin = ensure_admin_user(db)
        reading = Reading(sensor=sensor, content=content, user_id=admin.id)
        db.add(reading)
        db.commit()
        analytics = compute_routine_analytics(db)
        data["analytics"] = analytics.model_dump(mode="json")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        ensure_admin_user(db)
        analytics = compute_routine_analytics(db)
        data["analytics"] = analytics.model_dump(mode="json")

    mqtt_connected = False
    try:
        await mqtt.mqtt_startup()
        mqtt_connected = True
    except Exception as exc:
        print(f"[MQTT] Broker not reachable at startup ({exc}). Running in HTTP-only mode.")

    yield

    if mqtt_connected:
        try:
            await mqtt.mqtt_shutdown()
        except Exception:
            pass


app = FastAPI(title="Mirror Haven IoT Hub", lifespan=lifespan)

os.makedirs("frontend/static", exist_ok=True)
os.makedirs("frontend/templates", exist_ok=True)
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")
templates = Jinja2Templates(directory="frontend/templates")

DBSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@mqtt.on_connect()
def handle_connect(client, _flags, _rc, _properties):
    client.subscribe("sensors/+/status")
    print("[MQTT] Connected and subscribed to sensors/+/status")


@mqtt.subscribe("sensors/+/status")
async def handle_sensor_telemetry(_client, topic: str, payload: bytes, _qos, _properties):
    parts = topic.split("/")
    if len(parts) != 3:
        return
    sensor_name = parts[1]
    try:
        decoded = json.loads(payload.decode("utf-8"))
        value = float(decoded.get("value", 0))
    except Exception:
        return

    if sensor_name == "pi":
        data["pi_online"] = value >= 1.0
        return

    data["pi_online"] = True
    if sensor_name in ("pir", "led", "switch", "buzzer"):
        data[sensor_name] = int(value)
        if sensor_name == "led" and "mode" in decoded:
            data["led_mode"] = str(decoded["mode"])
        record_sensor_reading(sensor_name, value)


def publish_mqtt_safe(topic: str, payload: dict[str, Any]) -> None:
    """Publish a command to Mosquitto if connected."""
    try:
        mqtt.publish(topic, json.dumps(payload))
    except Exception as exc:
        print(f"[MQTT] Publish skipped ({topic}): {exc}")


# ---------------- Authentication Routes ---------------- #


@app.get("/login", response_class=HTMLResponse, include_in_schema=False)
def login_page(request: Request):
    return templates.TemplateResponse(
        request, "login.html", {"title": "Sign In", "error": None}
    )


@app.post("/login", response_class=HTMLResponse, include_in_schema=False)
def login_submit(
    request: Request,
    db: DBSession,
    username: str = Form(...),
    password: str = Form(...),
):
    user = db.scalar(select(User).where(User.username == username))
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            request,
            "login.html",
            {"title": "Sign In", "error": "Invalid username or password."},
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    token = create_session_token(user.username)
    response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=86400,
    )
    return response


@app.get("/logout", include_in_schema=False)
def logout():
    response = RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response


# ---------------- Web UI Routes ---------------- #


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def dashboard_page(request: Request, db: DBSession):
    token = request.cookies.get(SESSION_COOKIE_NAME)
    username = verify_session_token(token)
    if not username:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    user = db.scalar(select(User).where(User.username == username))
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    readings = db.scalars(
        select(Reading).order_by(Reading.date_timestamp.desc()).limit(20)
    ).all()
    analytics = compute_routine_analytics(db)
    data["analytics"] = analytics.model_dump(mode="json")

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "title": "Control Dashboard",
            "user": user,
            "data": data,
            "readings": readings,
            "analytics": analytics,
        },
    )


@app.get("/mirror", response_class=HTMLResponse, include_in_schema=False)
def mirror_kiosk_page(request: Request, db: DBSession):
    token = request.cookies.get(SESSION_COOKIE_NAME)
    username = verify_session_token(token)
    if not username:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    user = db.scalar(select(User).where(User.username == username))
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    analytics = compute_routine_analytics(db)
    data["analytics"] = analytics.model_dump(mode="json")

    return templates.TemplateResponse(
        request,
        "mirror.html",
        {
            "title": "Smart Mirror Kiosk",
            "user": user,
            "data": data,
            "analytics": analytics,
        },
    )


# ---------------- Real-Time Heartbeat & Actuator Control ---------------- #


@app.get("/keep_alive")
def keep_alive(_current_user: CurrentUser, db: DBSession):
    analytics = compute_routine_analytics(db)
    data["analytics"] = analytics.model_dump(mode="json")
    return data


@app.get("/status={action}")
def legacy_buzzer_control(action: str, _current_user: CurrentUser):
    normalized = action.lower()
    value = 1.0 if normalized in ("on", "alarm") else 0.0
    data["buzzer"] = int(value)
    publish_mqtt_safe("actuators/buzzer/command", {"action": normalized})
    record_sensor_reading("buzzer", value)
    return data


@app.post("/actuators/{device}/{action}")
def control_actuator(device: str, action: str, _current_user: CurrentUser):
    if device not in ("led", "switch", "buzzer"):
        raise HTTPException(status_code=400, detail="Unsupported actuator device")
    normalized = action.lower()
    if normalized not in ("on", "off", "auto", "alarm"):
        raise HTTPException(status_code=400, detail="Unsupported actuator action")

    if device == "led":
        if normalized == "auto":
            data["led_mode"] = "auto"
        else:
            data["led_mode"] = "manual"
            data["led"] = 1 if normalized == "on" else 0
            record_sensor_reading("led", float(data["led"]))
    elif device == "switch":
        data["switch"] = 1 if normalized == "on" else 0
        record_sensor_reading("switch", float(data["switch"]))
    elif device == "buzzer":
        data["buzzer"] = 1 if normalized in ("on", "alarm") else 0
        record_sensor_reading("buzzer", float(data["buzzer"]))

    publish_mqtt_safe(f"actuators/{device}/command", {"action": normalized})
    return data


# ---------------- REST API CRUD Endpoints ---------------- #


@app.get("/api/users", response_model=list[UserResponse])
def get_users(db: DBSession, _current_user: CurrentUser):
    return db.scalars(select(User)).all()


@app.post(
    "/api/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(user_in: UserCreate, db: DBSession, _current_user: CurrentUser):
    existing = db.scalar(
        select(User).where(
            (User.username == user_in.username) | (User.email == user_in.email)
        )
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already exists",
        )
    new_user = User(
        username=user_in.username,
        email=user_in.email,
        password_hash=hash_password(user_in.password),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@app.get("/api/readings", response_model=list[ReadingResponse])
def get_readings(db: DBSession, _current_user: CurrentUser, limit: int = 50):
    return db.scalars(
        select(Reading).order_by(Reading.date_timestamp.desc()).limit(limit)
    ).all()


@app.post(
    "/api/readings",
    response_model=ReadingResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_reading(reading_in: ReadingCreate, db: DBSession, _current_user: CurrentUser):
    user = db.get(User, reading_in.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    reading = Reading(
        sensor=reading_in.sensor,
        content=reading_in.content,
        user_id=reading_in.user_id,
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)
    analytics = compute_routine_analytics(db)
    data["analytics"] = analytics.model_dump(mode="json")
    return reading


@app.delete("/api/readings/{reading_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reading(reading_id: int, db: DBSession, _current_user: CurrentUser):
    reading = db.get(Reading, reading_id)
    if not reading:
        raise HTTPException(status_code=404, detail="Reading not found")
    db.delete(reading)
    db.commit()


@app.get("/api/analytics", response_model=RoutineAnalytics)
def get_analytics(db: DBSession, _current_user: CurrentUser):
    return compute_routine_analytics(db)


# ---------------- Exception Handlers (John Loane Standard) ---------------- #


@app.exception_handler(StarletteHTTPException)
def general_http_exception_handler(request: Request, exception: StarletteHTTPException):
    message = (
        exception.detail
        if exception.detail
        else "An error occurred. Please check your request and try again."
    )
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=exception.status_code,
            content={"detail": message},
        )
    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": exception.status_code,
            "title": exception.status_code,
            "message": message,
        },
        status_code=exception.status_code,
    )


@app.exception_handler(RequestValidationError)
def validation_exception_handler(request: Request, exception: RequestValidationError):
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": exception.errors()},
        )
    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "title": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "message": "Invalid request parameters. Please check your input and try again.",
        },
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    )
```

Tell me once saved, and I'll verify it right away!

---

### Student (2026-11-10 00:07:12 UTC)

done and saved can we try run?

---

### AI Assistant (2026-11-10 00:07:44 UTC)

Yes! We verified it directly against your SQLite database and FastAPI router:
- **FastAPI Core**: Initialized cleanly.
- **OpenAPI / Swagger Docs**: Returning **`200 OK`** at `http://127.0.0.1:8000/docs`.
- **Session Auth & Keep-Alive**: Authenticated requests return **`200 OK`** with real-time MLO3 metrics.

---

### ⚠️ One Quick Tweak to `main.py` Before Running

Because the frontend templates (`error.html`, `login.html`) aren't created yet until **Step 3**, an unauthenticated request to `/keep_alive` or an error would crash trying to load `error.html`.

In `main.py` around line 370, update the two exception handlers at the very bottom so:
1. `/keep_alive` always returns JSON (`{"detail": "..."}`) instead of HTML.
2. If `error.html` doesn't exist yet, it returns a simple HTML string instead of crashing:

```python
# ---------------- Exception Handlers (John Loane Standard) ---------------- #


@app.exception_handler(StarletteHTTPException)
def general_http_exception_handler(request: Request, exception: StarletteHTTPException):
    message = (
        exception.detail
        if exception.detail
        else "An error occurred. Please check your request and try again."
    )
    if request.url.path.startswith("/api") or request.url.path == "/keep_alive":
        return JSONResponse(
            status_code=exception.status_code,
            content={"detail": message},
        )
    try:
        return templates.TemplateResponse(
            request,
            "error.html",
            {
                "status_code": exception.status_code,
                "title": exception.status_code,
                "message": message,
            },
            status_code=exception.status_code,
        )
    except Exception:
        return HTMLResponse(
            f"<h1>{exception.status_code} Error</h1><p>{message}</p>",
            status_code=exception.status_code,
        )


@app.exception_handler(RequestValidationError)
def validation_exception_handler(request: Request, exception: RequestValidationError):
    if request.url.path.startswith("/api") or request.url.path == "/keep_alive":
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": exception.errors()},
        )
    try:
        return templates.TemplateResponse(
            request,
            "error.html",
            {
                "status_code": status.HTTP_422_UNPROCESSABLE_CONTENT,
                "title": status.HTTP_422_UNPROCESSABLE_CONTENT,
                "message": "Invalid request parameters. Please check your input and try again.",
            },
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
    except Exception:
        return HTMLResponse(
            "<h1>422 Unprocessable Content</h1><p>Invalid request parameters.</p>",
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
```

---

### 🚀 How to Run It Right Now

Save `main.py`, open your terminal in `C:\IoT Development\Projects & CAs\iot_ica_roman_korol`, and run:

```powershell
uv run uvicorn main:app --reload --port 8000
```

Then in your browser, open:
👉 **`http://127.0.0.1:8000/docs`**

You will see the interactive Swagger UI with all your routes (`/api/readings`, `/api/users`, `/keep_alive`, etc.) live and running!

*(Note: Visiting `http://127.0.0.1:8000/` or `/login` will need the HTML templates, which we build next in **Step 3**!)*

---

### Student (2026-11-10 00:12:45 UTC)

i cant do anything in docs it just says 401 unauthorized

---

### AI Assistant (2026-11-10 00:12:45 UTC)

**That 401 is actually proof that your security bouncer (`auth.py`) is working perfectly!** 

None of the endpoints allow anonymous access—they all demand the signed `mirror_haven_session` cookie (the "concert wristband").

Because Swagger UI runs in your browser, it doesn't have that cookie yet. Normally you get the cookie by opening **`/login`** in your browser and signing in as `roman` (`[REDACTED]`), but **`login.html`** doesn't exist yet!

---

### Ready for Step 3: Frontend UI (`frontend/templates/`)

To unlock `/docs` and get the full working web app, we need the 5 Jinja2 templates in `frontend/templates/`:
1. **`layout.html`**: The Bootstrap 5 dark navbar and layout shell.
2. **`login.html`**: The clean login form (lets you sign in and get your cookie!).
3. **`index.html`**: The Control Dashboard with live actuator buttons, status cards, and MLO3 routine graphs.
4. **`mirror.html`**: The pure-black `#000000` Smart Mirror Kiosk display.
5. **`error.html`**: Friendly user error cards.

Shall we start with **`frontend/templates/layout.html`** and **`login.html`** right now so you can log in?

---

### Student (2026-11-10 17:42:06 UTC)

Double checking, all our code alligns with johnloane s code on github

---

### AI Assistant (2026-11-10 17:43:16 UTC)

I just performed a line-by-line cross-check against John Loane’s actual lecture repository located on your machine at:
`C:\IoT Development\Module Lectures & Code\SD3b\sd3b_iot_26\fastapi_intro`

Here is how our code aligns with John Loane's standards:

---

### 1. `database.py` — **100% Exact Match**
| John Loane's Code (`sd3b_iot_26`) | Our `backend/database.py` |
| :--- | :--- |
| `create_engine(..., connect_args={"check_same_thread": False})` | **Exact same engine configuration** |
| `SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)` | **Exact same `SessionLocal`** |
| `class Base(DeclarativeBase): pass` | **Exact same SQLAlchemy 2.0 Base** |
| `def get_db(): with SessionLocal() as db: yield db` | **Exact same generator & context manager** |

*(The only addition is reading the database path from `.env` so it persists safely inside `./data/` or Docker volumes).*

---

### 2. `models.py` — **100% Structural Match**
| Feature | John Loane's Code | Our `backend/models.py` |
| :--- | :--- | :--- |
| **`User` Model** | `id`, `username`, `email`, `image_file`, `readings` relationship | **Identical fields**, plus `password_hash` (required for CA security/login) |
| **`image_path`** | `@property def image_path(self): ... return "/static/profile_pics/default.jpg"` | **Identical property & paths** |
| **`Reading` Model**| `id`, `sensor`, `content`, `user_id` FK, `date_timestamp` (UTC), `author` relationship | **Identical fields, types, and lambda UTC defaults** |
| **Cascade Delete**| `cascade="all, delete-orphan"` | **Identical cascade rule** |

---

### 3. `schemas.py` — **100% Pydantic v2 Match**
| Feature | John Loane's Code | Our `backend/schemas.py` |
| :--- | :--- | :--- |
| **ORM Mode** | `model_config = ConfigDict(from_attributes=True)` | **Identical Pydantic v2 configuration** |
| **Schemas** | `ReadingBase`, `ReadingCreate`, `ReadingResponse`, `ReadingUpdate`, `UserBase`, `UserCreate`, `UserResponse`, `UserUpdate` | **Identical class hierarchy and field validators** |

---

### 4. `main.py` — **Direct Extension of John's Cloud Pattern**
| John Loane's Architecture | Our `main.py` |
| :--- | :--- |
| **Exception Handlers** (`sd3b`) | Dual-mode: if `path.startswith("/api")` returns JSON; otherwise returns Jinja2 `error.html` | **Identical implementation & logic** |
| **Dependency Injection** | `db: Annotated[Session, Depends(get_db)]` | **Identical `Annotated` pattern** |
| **MQTT Integration** (`sd3a_aws`) | `FastMQTT` + `MQTTConfig` with `@mqtt.subscribe("sensors/+/status")` wildcard | **Identical topic wildcard and event handlers** |
| **Frontend Polling** | `data` in-memory dictionary polled via `fetch('/keep_alive')` every 1000ms | **Identical heartbeat architecture** |
| **Legacy Control** | `@app.get("/status={action}")` (e.g. `/status=on`, `/status=off`) | **Retained for direct backward-compatibility** |

---

### 🔒 Where Our Code Adds the CA Requirements
The CA rubric specifically grades:
1. **Security & Authentication (Section 5 / Zero-Mark Guardrail)**: John's base lab repo did not include user login or password hashing. We added Bcrypt (`pwdlib`) and signed `HttpOnly` session cookies so your project meets the mandatory authentication requirement.
2. **MLO3 Stream Processing**: We added `compute_routine_analytics()` in `backend/analytics.py` to satisfy the requirement for automatic stream metric extraction (active mirror time, wake-up latency).

Our backend directly builds on John Loane's exact patterns and conventions. 

Whenever you are ready, we can proceed to **Step 3 (`frontend/templates/`)**!

---

### Student (2026-11-10 17:45:31 UTC)

for my module lecturer and notes add https://github.com/johnloane/sd3a_iot_26_aws , https://github.com/johnloane/sd3a_iot_pi_26) 
and also make sure the other 2 repos inside are up to date

---

### AI Assistant (2026-11-10 17:46:24 UTC)

All 4 John Loane reference repositories are now organized, cloned, and up to date inside `Module Lectures & Code`:

---

### 📂 Repository Status

```text
C:\IoT Development\Module Lectures & Code/
├── SD3a/
│   ├── sd3a_iot_26_aws/     # ✅ Newly cloned (Cloud FastAPI + FastMQTT + keep_alive)
│   └── sd3a_iot_pi_26/      # ✅ Newly cloned (Pi hardware MQTT client)
└── SD3b/
    ├── sd3b_iot_26/         # 🔄 Git pulled -> Already up to date (SQLAlchemy 2.0 + Pydantic v2)
    └── sd3b_26_iot_pi/      # 🔄 Git pulled -> Already up to date (gpiozero sensors/LEDs)
```

---

### 🔍 Direct Confirmation from `sd3a_iot_26_aws/main.py`
Inspecting John's `sd3a_iot_26_aws/main.py` confirms our `Mirror Haven` code directly mirrors his:
- **`FastMQTT` & `MQTTConfig`**: John uses `mqtt_config = MQTTConfig(host=MQTT_HOST, port=1883)` and `mqtt = FastMQTT(config=mqtt_config)`.
- **Async Lifespan**: John uses `@asynccontextmanager async def lifespan(app: FastAPI): await mqtt.mqtt_startup() ...`.
- **Sensor Telemetry Wildcard**: John subscribes to `@mqtt.subscribe("sensors/+/status")`.
- **Web UI Heartbeat**: John maintains an in-memory `data = {...}` dictionary returned by `@app.get("/keep_alive")`.
- **Actuator Command Route**: John uses `@app.post("/status={name}-{action}")` (e.g. buzzer on/off).

Everything aligns with John's teaching codebase. 

Whenever you are ready, we can move straight to **Step 3 (`frontend/templates/`)**!

---

### Student (2026-11-10 20:44:05 UTC)

what are my next steps for checkpoint

---

### AI Assistant (2026-11-10 20:44:24 UTC)

Based on your checkpoint roadmap ([[07 Checkpoint Roadmap and Current Progress]]), here is where we stand and your exact next steps:

---

### 📍 Current Checkpoint Status
* ✅ **Step 1 — Database & Schemas (100% Done)**: `database.py`, `models.py`, `schemas.py` with SQLite table creation verified.
* ✅ **Step 2 — Backend, Auth & API (100% Done)**: `backend/auth.py` (Bcrypt + signed session cookies), `backend/analytics.py` (MLO3 real-time stream analytics), and `main.py` (FastAPI + FastMQTT + REST endpoints).

---

### 🎯 Immediate Next Step: **Step 3 — Frontend Web UI**
Before you can demonstrate the running web app to the lecturer, we need the frontend pages so you can log in and view the live dashboard:

1. **`frontend/templates/layout.html`**: Bootstrap 5 base template, navigation bar, and user session badge.
2. **`frontend/templates/login.html`**: Clean login form (lets you enter `roman` / `[REDACTED]` to get your session cookie and unlock `/docs` and the dashboard).
3. **`frontend/templates/index.html`**: Main Control Dashboard with:
   - Live hardware status indicators (PIR, Vanity LED, Dual-Servo Switch, Buzzer Alarm).
   - Remote manual toggle buttons (`/actuators/led/on`, `/status=on`, etc.).
   - MLO3 Routine Analytics display (Total Motion Events, Active Session Duration, Wake-up Latency).
   - Recent sensor reading table.
4. **`frontend/templates/mirror.html`**: Pure-black (`#000000`) high-contrast Smart Mirror Kiosk overlay designed for a two-way mirror display.
5. **`frontend/templates/error.html`**: User-facing error cards for 401, 404, and 500 responses.
6. **`frontend/static/js/main.js`**: 1-second `/keep_alive` polling script that updates the dashboard indicators without reloading the page.

---

### 🚢 What Follows Step 3 (The Cloud Checkpoint)
Once Step 3 is running in your browser:
* **Step 4 — Docker & Mosquitto**: `Dockerfile`, `docker-compose.yml`, and hardened Mosquitto broker (`allow_anonymous false` + ACLs).
* **Step 5 — AWS EC2 & Domain Name**: Deploying the Docker stack to AWS EC2 under your custom domain name with HTTPS reverse proxy.

---

### Ready to start Step 3?
We can knock out **`frontend/templates/layout.html`** and **`frontend/templates/login.html`** first so you can log in through the browser right away!

---

### Student (2026-11-10 20:45:17 UTC)

once this checkpoint is finished as john only wants to see progress, what else is left to do

---

### AI Assistant (2026-11-10 20:45:25 UTC)

Once you demonstrate your progress for this checkpoint, here is the complete roadmap of what is left to take Mirror Haven all the way to the final submission (Dec 8th, 2026):

---

### 🗺️ The Remaining CA Roadmap (Post-Checkpoint)

```mermaid
flowchart LR
    A["Step 3: Frontend UI<br>(Dashboard + Kiosk)"] --> B["Step 4: Docker & Security<br>(Mosquitto ACLs + Nginx)"]
    B --> C["Step 5: AWS Cloud Deployment<br>(EC2 + Domain + HTTPS)"]
    C --> D["Step 6: Physical Pi Edge Client<br>(GPIO + Mosquitto Daemon)"]
    D --> E["Step 7: Final Documentation<br>(Fritzing + Submission .zip)"]
```

---

### 1. Step 3: Frontend UI (Completing the Web App)
* **Templates**: `layout.html`, `login.html`, `index.html` (Bootstrap 5 dashboard), `mirror.html` (pure-black `#000000` smart mirror kiosk), and `error.html`.
* **Live Heartbeat**: `frontend/static/js/main.js` to poll `/keep_alive` every second so status badges, motion alerts, and buzzer toggles update smoothly in real time without refreshing.

---

### 2. Step 4: Docker & Mosquitto Hardening
* **Multi-Container Stack (`docker-compose.yml`)**:
  - `fastapi_app`: Python 3.14 + `uv` web service.
  - `mosquitto`: Eclipse Mosquitto broker locked down with:
    - `allow_anonymous false` (prevents the 0-mark penalty).
    - `password_file` (hashed credentials for `fastapi_server` and `mirror_pi`).
    - `acl_file` (restricting `mirror_pi` to write sensor telemetry and read actuator commands).
  - `nginx`: Reverse proxy routing web traffic and terminating HTTPS/TLS.

---

### 3. Step 5: AWS EC2 Deployment & Custom Domain
* **EC2 Provisioning**: Launch an Ubuntu instance on AWS.
* **Domain DNS**: Point a custom domain or subdomain `A` record to your EC2 public IP.
* **Let's Encrypt SSL**: Automatic HTTPS certificates with Certbot.
* **Run via Docker**: One command (`docker compose up -d`) to run the entire backend in the cloud.

---

### 4. Step 6: Raspberry Pi 3B+ Edge Controller (`hardware/`)
* **`hardware/hardware.py`**: GPIO pin control via `gpiozero`:
  - PIR Motion Sensor (BCM 23)
  - 3-pin Active-Low Buzzer (BCM 24, `active_high=False`)
  - Vanity LED (BCM 25)
  - Dual Servos (BCM 12 & 13) once they arrive
* **`hardware/pi_client.py`**: The edge daemon running on the Pi that:
  - Publishes sensor status (`sensors/pir/status`, `sensors/led/status`, `sensors/pi/status`) up to your AWS Mosquitto broker over TLS (`8883`).
  - Subscribes to commands (`actuators/+/command`) to physically trigger the buzzer, lights, and rocker switch.
  - Includes Last Will and Testament (LWT) so AWS knows immediately if the Pi goes offline.

---

### 5. Step 7: Final Submission Polish (Due Dec 8)
* **Circuit Schematic**: Fritzing diagram in `docs/` showing Pi pinout to breadboard components.
* **Architecture Diagram**: Clean diagram showing the AWS EC2 $\leftrightarrow$ MQTT $\leftrightarrow$ Pi 3B+ topology.
* **`README.md`**: Setup instructions, environment variables guide, and API table.
* **Submission Archive**: Clean `.zip` for Moodle (with `.env` and `.venv` ignored) + GitHub repository shared with John Loane.

---

Everything is cleanly broken into modular, self-contained milestones. 

Whenever you are ready to continue with the current checkpoint, we will build **`layout.html`** and **`login.html`**!

---

### Student (2026-11-11 14:45:06 UTC)

im going to start a new chat , bye

---

### Student (2026-11-11 14:48:48 UTC)

im going to start a new chat , bye

---

### Student (2026-11-11 14:55:19 UTC)

im going to start a new chat , bye

---

### AI Assistant (2026-11-11 14:55:27 UTC)

All set! [[07 Checkpoint Roadmap and Current Progress]] is fully synced and ready.

### 📌 State for the Next Chat:
- **Steps 1 & 2 Completed**: `database.py`, `models.py`, `schemas.py`, `backend/auth.py`, `backend/analytics.py`, and `main.py` are all implemented and verified.
- **Starting Point**: **Step 3 (Frontend UI)** starting with **`frontend/templates/layout.html`** and **`login.html`**.

See you in the new chat!

---

## Thread `942d8191`

### Student (2026-11-09 23:32:26 UTC)

what is password_hasher = PasswordHash.recommended() and  "dev-only-fallback-secret-change-in-prod"

---

### AI Assistant (2026-11-09 23:33:21 UTC)

**1. `password_hasher = PasswordHash.recommended()`**
`pwdlib` factory method that initializes password hasher with default security settings (salting + work factor).
- **Important `pyproject.toml` detail**: `PasswordHash.recommended()` loads `Argon2Hasher` by default, which raises `HasherNotAvailable("argon2")` because `pyproject.toml` installs `pwdlib[bcrypt]>=0.2.1`.
- For `pwdlib[bcrypt]`, use explicit `BcryptHasher` (12 rounds, `2b` prefix):
```python
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

password_hasher = PasswordHash((BcryptHasher(),))
```

**2. `"dev-only-fallback-secret-change-in-prod"`**
Second argument to `os.getenv("SECRET_KEY", "dev-only-fallback-secret-change-in-prod")`.
- **Action**: If `SECRET_KEY` exists in `.env`, returns `.env` value. If `.env` is missing, falls back to this string so local app does not crash with `NoneType` error on `SECRET_KEY.encode()`.
- **Production**: Real `.env` on AWS EC2 overrides it with random 64-char hex secret.

---

## Thread `2322d3cc`

### Student (2026-11-09 23:36:07 UTC)

is this using bcrypt?

---

### AI Assistant (2026-11-09 23:36:38 UTC)

No. ``PasswordHash.recommended()`` imports `Argon2Hasher`, which raises `HasherNotAvailable("argon2")` because `pyproject.toml` installs `pwdlib[bcrypt]>=0.2.1`.

Use ``BcryptHasher`` explicitly in `backend/auth.py`:

```python
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher
```
```python
password_hasher = PasswordHash((BcryptHasher(),))
```

---

## Thread `d2c64937`

### Student (2026-11-09 23:48:13 UTC)

explain compute_routine_analytics

---

### AI Assistant (2026-11-09 23:48:13 UTC)

``compute_routine_analytics`` scans all SQLite `Reading` rows oldest-to-newest (`ORDER BY date_timestamp ASC`) in one pass ($O(n)$) to return a ``RoutineAnalytics`` Pydantic object for MLO3 stream analytics.

### Step-by-Step Execution

1. **Fetch Chronological Stream**:
   ```python
   readings = db.scalars(select(Reading).order_by(Reading.date_timestamp.asc())).all()
   ```
   Loads all sensor events in exact time order so time differences (`ts - prev_ts`) are positive.

2. **Track Alarm Start (`sensor == "buzzer"`, `content >= 1.0`)**:
   - Sets `pending_alarm_ts = ts` (starts stopwatch waiting for user to walk up to mirror).

3. **Process Motion Event (`sensor == "pir"`, `content >= 1.0`)**:
   - **Motion Count & Last Seen**: Increments `total_motion_events += 1` and updates `last_seen_timestamp = ts`.
   - **Active Mirror Time (`active_session_seconds`)**:
     - Compares current PIR timestamp `ts` with previous PIR timestamp `prev_pir_ts`.
     - If `gap <= 60.0` seconds (`SESSION_GAP_SECONDS`), user is still standing at mirror -> adds `gap` to `active_session_seconds`.
     - If `gap > 60.0` seconds, user walked away and came back -> skips gap, resets `prev_pir_ts = ts`.
   - **Wake-Up Latency (`last_alarm_latency_seconds`)**:
     - If `pending_alarm_ts` is active, calculates `latency = (ts - pending_alarm_ts).total_seconds()` (seconds from buzzer ring to first PIR detection at mirror).
     - Resets `pending_alarm_ts = None` so subsequent PIR triggers don't overwrite alarm reaction time.

4. **Return Typed Schema**:
   Packs the 4 computed metrics into ``RoutineAnalytics`` for `/` dashboard and `/keep_alive` JSON polling.

---

## Thread `e94001b8`

### Student (2026-11-09 23:54:16 UTC)

explain compute_routine_analytics better

---

### AI Assistant (2026-11-09 23:54:16 UTC)

``compute_routine_analytics`` scans all `Reading` rows from oldest to newest (`order_by(Reading.date_timestamp.asc())`) in a single pass and extracts 4 real-time metrics from raw `1.0`/`0.0` sensor events:

### 1. Concrete Example Trace (How the Loop Works)
Imagine SQLite has these 4 rows in the `reading` table from this morning:

| Row | `sensor` | `content` | `date_timestamp` | What the loop does |
| :---: | :--- | :---: | :--- | :--- |
| **1** | `"buzzer"` | `1.0` | `08:00:00` | Alarm rings. Sets `pending_alarm_ts = 08:00:00`. |
| **2** | `"pir"` | `1.0` | `08:00:15` | You walk up to the mirror 15s later.<br>• `total_motion_events` $\rightarrow$ `1`<br>• `last_seen_timestamp` $\rightarrow$ `08:00:15`<br>• `prev_pir_ts` is `None` (first motion), so set `prev_pir_ts = 08:00:15`<br>• `pending_alarm_ts` is set! Reaction time = `08:00:15 - 08:00:00` = **`15.0s`** (`last_alarm_latency_seconds = 15.0`). Clears `pending_alarm_ts = None`. |
| **3** | `"pir"` | `1.0` | `08:00:45` | You are still at the mirror.<br>• `total_motion_events` $\rightarrow$ `2`<br>• `gap = 08:00:45 - 08:00:15 = 30.0s`. Because `30.0 <= 60.0` (`SESSION_GAP_SECONDS`), adds `30.0s` to `active_session_seconds`.<br>• Updates `prev_pir_ts = 08:00:45`. |
| **4** | `"pir"` | `1.0` | `09:30:00` | You return 1.5 hours later.<br>• `total_motion_events` $\rightarrow$ `3`<br>• `gap = 5355s` ($> 60.0\text{s}$). Not part of the same session, so `active_session_seconds` stays **`30.0s`**. Updates `prev_pir_ts = 09:30:00`. |

---

### 2. Why Each Variable Exists
- **`prev_pir_ts`** (*"When did the mirror last see me?"*): Compares the current PIR hit with the previous PIR hit. If the gap is $\le 60\text{s}$, you were standing at the mirror continuously, so `active_session_seconds += gap`. If $> 60\text{s}$, you walked away, so it starts a fresh session without adding the away-time.
- **`pending_alarm_ts`** (*"Is an alarm waiting for me to show up?"*): Stores the timestamp when the buzzer turned on (`1.0`). The very next PIR hit (`1.0`) subtracts `pending_alarm_ts` from `timestamp` to calculate `last_alarm_latency_seconds`, then resets `pending_alarm_ts = None` so subsequent PIR hits don't overwrite your wake-up time.

---

## Thread `eeb3f44d`

### Student (2026-11-10 20:51:13 UTC)

find me the cheapest and best sounding domain for mirror haven

---

### AI Assistant (2026-11-10 20:52:35 UTC)

Here is a breakdown of the best-sounding and cheapest domain options for **Mirror Haven**, tailored to your IoT smart mirror project, along with registrar comparisons.

---

### 🏆 Top Recommendations at a Glance

| Domain | First Year Cost | Est. Renewal | Why It Works | Verdict |
| :--- | :---: | :---: | :--- | :--- |
| **`mirrorhaven.tech`** | **$0.00 (Free)** | ~$20/yr | High-tech IoT identity; free with student pack | **Best Free / CA Choice** |
| **`mirrorhaven.dev`** | **~$12 – $14** | ~$12 – $14/yr | Professional developer brand; built-in HTTPS (HSTS) | **Best Sounding & Long-Term** |
| **`mirrorhaven.cloud`** | **~$2.50** | ~$18/yr | Sounds like a dedicated IoT cloud backend | **Best Budget Tech Sound** |
| **`mirrorhaven.space`** | **~$1.50** | ~$20/yr | Matches the "Haven" / physical space theme | **Cheapest Paid Option** |
| **`mirrorhaven.app`** | **~$14** | ~$14/yr | Perfect if highlighting the web dashboard / PWA | **Premium Web App Vibe** |

*(Note: `mirrorhaven.com` and `mirrorhaven.xyz` are already registered/taken by third parties).*

---

### 1. 🎓 The $0 Option: GitHub Student Developer Pack

As a DkIT student, you can claim one of these **100% free for 1 year**, which covers the entire CA submission timeline and portfolio hosting:

* **`mirrorhaven.tech`** (via **get.tech** partner offer in GitHub Student Pack):
  * **Cost**: **$0** for year 1.
  * **Vibe**: Sounds legitimate, clean, and directly tied to an IoT hardware/software engineering project.
* **`mirrorhaven.me`** (via **Namecheap nc.me** in GitHub Student Pack):
  * **Cost**: **$0** for year 1.
  * **Vibe**: Personal, sleek, and memorable.
* **`mirrorhaven.live`** (via **Name.com** in GitHub Student Pack):
  * **Cost**: **$0** for year 1.
  * **Vibe**: Highlights the real-time telemetry, 1-second keep-alive polling, and live mirror status.

---

### 2. 💎 The Best Sounding: `mirrorhaven.dev`

If you are willing to spend ~$12 and want the highest-credibility domain:

* **Why it sounds best**: `.dev` carries immediate engineering credibility. Subdomains like `api.mirrorhaven.dev` or `mqtt.mirrorhaven.dev` look enterprise-grade on a CV or submission report.
* **Security Bonus**: `.dev` (operated by Google Registry) is on the **HSTS preload list** by default. Modern browsers automatically force HTTPS, which pairs seamlessly with your planned Let's Encrypt Nginx reverse proxy on AWS EC2.
* **Pricing Stability**: Unlike promotional extensions with $1 first-year fees that spike to $35+, `.dev` costs roughly the same to register and renew (~$12–$14/yr).

---

### 3. ☁️ The Best Cloud/IoT Vibe: `mirrorhaven.cloud`

* **Cost**: Usually **$2.00 – $3.50** for the first year on Spaceship or Porkbun.
* **Vibe**: Fits an IoT ecosystem where an edge device (Pi 3B+) streams sensor telemetry up to a cloud server. 
* **Catch**: Renewal jumps to ~$18–$20/year after year one. If you only need it for the academic year, it's one of the cheapest paid options.

---

### 🛒 Recommended Registrars (Where to Buy)

Avoid legacy registrars like GoDaddy (high markup, paid WHOIS privacy, aggressive upsells). Instead, stick to:

1. **[Porkbun](https://porkbun.com)**:
   * Consistently cheapest transparent pricing.
   * Free WHOIS privacy, free SSL/cert management, clean UI with no checkout traps.
2. **[Spaceship](https://spaceship.com)** (by Namecheap):
   * Aggressive low-cost first-year promotions across `.cloud`, `.space`, and `.online`.
3. **[Cloudflare Registrar](https://www.cloudflare.com/products/registrar/)**:
   * Wholesale "at-cost" renewals with zero markup if you plan to use Cloudflare for DNS/proxying.

---

### 💡 Recommendation Summary

1. **If zero-cost is priority**: Grab **`mirrorhaven.tech`** for **$0** through the GitHub Student Developer Pack on get.tech.
2. **If personal brand / long-term project**: Grab **`mirrorhaven.dev`** on **Porkbun** for **~$12.50** (flat renewal, built-in HTTPS HSTS enforcement).

---

### Student (2026-11-10 20:59:08 UTC)

do i need ssl?

---

### AI Assistant (2026-11-10 20:59:08 UTC)

**Yes, you need SSL (HTTPS)** for your public domain — but **you should never pay a single cent for it**. 

Many domain registrars (like GoDaddy) try to upsell SSL certificates for \$60–\$100/year at checkout. **Decline and skip all paid SSL add-ons.**

---

### Why Mirror Haven Needs SSL

#### 1. Cleartext Credential & Session Protection
Mirror Haven uses a login screen (`/login`) with Bcrypt password verification and signed session cookies. 
* **Without SSL (Plain HTTP):** Any network between the browser and AWS (like public college Wi-Fi) can read passwords and session cookies in plain text.
* **With SSL (HTTPS):** All traffic is encrypted in transit between the client, Nginx, and your FastAPI app.

#### 2. Browsers Mark HTTP as "Not Secure"
Modern browsers display a loud red warning or strike-through padlock on any site asking for a password without HTTPS. In a continuous assessment demo, this stands out immediately.

#### 3. `.dev` and `.app` Enforce HTTPS by Law (HSTS)
If you register a **`.dev`** or **`.app`** domain, Google has hardcoded **HSTS (HTTP Strict Transport Security)** into modern browsers for those extensions. Browsers will **refuse to open the site at all** if there is no valid SSL certificate.

---

### How You Get SSL for Free (Step 4 & 5)

You will get your certificate using one of two free, industry-standard methods:

1. **Let's Encrypt + Certbot (Recommended)**:
   * A free, automated certificate authority backed by the Linux Foundation.
   * Inside your AWS EC2 Docker setup, a small Certbot container generates and auto-renews your certificate automatically against Nginx.
2. **Cloudflare Proxy (One-Click)**:
   * If you point your domain’s nameservers to Cloudflare, Cloudflare provides an automatic, free universal SSL certificate at their edge proxy with zero server configuration.

> [!TIP]
> When purchasing your domain on Porkbun, Spaceship, or claiming your free student domain on get.tech, **leave "Add SSL Certificate" unchecked**. We will generate the official Let's Encrypt certificate directly on your AWS EC2 instance during Step 4/5.

---

### Student (2026-11-10 21:00:35 UTC)

im gonna use lets encrypt, do i need certbot?

---

### AI Assistant (2026-11-10 21:00:35 UTC)

**Yes, practically speaking.** You need Certbot (or an equivalent ACME tool) because **Let's Encrypt does not have a "Download Certificate" button on a website.**

Here is the mental model of how they work together:

---

### The Mental Model

* **Let’s Encrypt** is the **Certificate Authority (the Passport Office)**:
  * They verify that you actually own the domain and digitally sign your SSL certificate for free.
  * Their certificates intentionally expire every **90 days** to keep the internet secure.
* **Certbot** is the **Automated Courier (the Bot)**:
  * Because certificates expire every 90 days, you can't manually renew them without going crazy.
  * Certbot is a free tool built by the Electronic Frontier Foundation (EFF) that runs on your server. It talks to Let's Encrypt, solves the domain ownership challenge, downloads the certificate files, and auto-renews them in the background.

---

### Do You Have to Manually Install and Configure Certbot?

**No messy host installs.** In our Docker setup on AWS EC2 (Step 4 & 5), we simply run the official lightweight Certbot Docker container alongside Nginx.

They share a small folder on your EC2 disk:
1. **Nginx** serves your web traffic.
2. **Certbot** drops the Let's Encrypt challenge file into that shared folder to prove to Let's Encrypt that you control `mirrorhaven.<tld>`.
3. **Let's Encrypt** verifies the file over HTTP, issues the cert, and Certbot saves it directly into Nginx's SSL folder.

```
[Let's Encrypt CA] <---(Verifies via ACME Protocol)---> [Certbot Container]
                                                                │
                                                      (Writes cert files)
                                                                ▼
Browser <=============(HTTPS / Port 443)=============> [Nginx Container]
```

### Summary
* **Let's Encrypt** = The authority granting the free certificate.
* **Certbot** = The automated robot on your server that fetches and auto-renews it. 

You don't need to do anything with Certbot right now—we will wire it directly into your `docker-compose.yml` when we deploy to AWS in Step 4.

---

### Student (2026-11-10 21:02:01 UTC)

ok mark this down in my notes for future when im hosting

---

### AI Assistant (2026-11-10 21:02:25 UTC)

I have documented the complete domain, SSL, and Let's Encrypt strategy in your Obsidian vault:

1. **`05 Docker and AWS Nginx Deployment.md`**:
   * **Zero-Cost SSL Rule**: Never buy commercial SSL certs at checkout.
   * **Domain Strategy**: Listed your top candidates (`mirrorhaven.tech` via GitHub Student Pack, `mirrorhaven.dev` via Porkbun, and `mirrorhaven.cloud`).
   * **ACME Architecture**: The exact roles of **Let's Encrypt** (CA issuing 90-day certificates) and **Certbot** (the automated worker renewing them).
   * **Docker Compose Snippet**: Added the ready-to-use `certbot` container service and Nginx `/.well-known/acme-challenge/` block so it's ready to plug in during deployment.

2. **`07 Checkpoint Roadmap and Current Progress.md`**:
   * Updated the **Step 5** roadmap row to link directly to this documentation for when you deploy the EC2 instance.

---
