import asyncio
from contextlib import asynccontextmanager
import json
import os
from typing import Annotated, Any

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Form, HTTPException, Query, Request, status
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
    WeatherResponse,
)
from backend.weather import get_weather

load_dotenv()

mqtt_config = MQTTConfig(
    host=os.getenv("MQTT_HOST", "localhost"),
    port=int(os.getenv("MQTT_PORT", "1883")),
    username=os.getenv("MQTT_USERNAME", "fastapi_server"),
    password=os.getenv("MQTT_PASSWORD", ""),
    keepalive=60,
)
mqtt = FastMQTT(config=mqtt_config)

ALLOWED_ACTUATOR_ACTIONS: dict[str, set[str]] = {
    "led": {"on", "off", "auto"},
    "switch": {"on", "off"},
    "buzzer": {"on", "off", "alarm"},
}

data: dict[str, Any] = {
    "online": True,
    "pi_online": False,
    "pir": 0,
    "led": 0,
    "led_mode": "auto",
    "switch": 0,
    "buzzer": 0,
    "reading_version": 0,
    "analytics": {
        "total_motion_events": 0,
        "active_session_seconds": 0.0,
        "last_alarm_latency_seconds": None,
        "last_seen_timestamp": None,
    },
}


def record_sensor_reading(sensor: str, content: float) -> None:
    with SessionLocal() as db:
        admin = ensure_admin_user(db)
        reading = Reading(sensor=sensor, content=content, user_id=admin.id)
        db.add(reading)
        db.commit()
        data["reading_version"] += 1
        if sensor in ("pir", "buzzer") and content >= 1.0:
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
        await asyncio.to_thread(record_sensor_reading, sensor_name, value)


def publish_mqtt_safe(topic: str, payload: dict[str, Any]) -> None:
    try:
        mqtt.publish(topic, json.dumps(payload))
    except Exception as exc:
        print(f"[MQTT] Publish skipped ({topic}): {exc}")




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
        secure=request.url.scheme == "https",
        samesite="lax",
        max_age=86400,
    )
    return response


@app.get("/logout", include_in_schema=False)
def logout(request: Request):
    response = RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(
        SESSION_COOKIE_NAME,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="lax",
    )
    return response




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




@app.get("/keep_alive")
def keep_alive(_current_user: CurrentUser):
    return data


@app.post("/actuators/{device}/{action}")
def control_actuator(device: str, action: str, _current_user: CurrentUser):
    if device not in ALLOWED_ACTUATOR_ACTIONS:
        raise HTTPException(status_code=400, detail="Unsupported actuator device")
    normalized = action.lower()
    if normalized not in ALLOWED_ACTUATOR_ACTIONS[device]:
        raise HTTPException(status_code=400, detail="Unsupported actuator action")

    pi_online = bool(data["pi_online"])
    if device == "led":
        if normalized == "auto":
            data["led_mode"] = "auto"
        else:
            data["led_mode"] = "manual"
            data["led"] = 1 if normalized == "on" else 0
            if not pi_online:
                record_sensor_reading("led", float(data["led"]))
    elif device == "switch":
        data["switch"] = 1 if normalized == "on" else 0
        if not pi_online:
            record_sensor_reading("switch", float(data["switch"]))
    elif device == "buzzer":
        data["buzzer"] = 1 if normalized in ("on", "alarm") else 0
        if not pi_online:
            record_sensor_reading("buzzer", float(data["buzzer"]))

    publish_mqtt_safe(f"actuators/{device}/command", {"action": normalized})
    return data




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
def get_readings(
    db: DBSession,
    _current_user: CurrentUser,
    limit: int = Query(default=50, ge=1, le=500),
):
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
    data["reading_version"] += 1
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
    data["reading_version"] += 1
    analytics = compute_routine_analytics(db)
    data["analytics"] = analytics.model_dump(mode="json")


@app.get("/api/analytics", response_model=RoutineAnalytics)
def get_analytics(db: DBSession, _current_user: CurrentUser):
    return compute_routine_analytics(db)


@app.get("/api/weather", response_model=WeatherResponse)
async def get_weather_forecast(_current_user: CurrentUser):
    weather = await get_weather()
    if weather is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Weather service unavailable",
        )
    return weather



@app.exception_handler(StarletteHTTPException)
def general_http_exception_handler(request: Request, exception: StarletteHTTPException):
    message = (
        exception.detail
        if exception.detail
        else "An error occurred. Please check your request and try again."
    )
    if request.url.path.startswith(("/api", "/actuators")) or request.url.path == "/keep_alive":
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
    if request.url.path.startswith(("/api", "/actuators")) or request.url.path == "/keep_alive":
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