from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.models import Reading
from backend.schemas import RoutineAnalytics
SESSION_GAP_SECONDS = 60.0

def compute_routine_analytics(db: Session) -> RoutineAnalytics:
    readings = db.scalars(
        select(Reading)
        .where(Reading.sensor.in_(("pir", "buzzer")), Reading.content >= 1.0)
        .order_by(Reading.date_timestamp.asc())
    ).all()
    total_motion_events = 0
    active_session_seconds = 0.0
    last_alarm_latency_seconds: float | None = None
    last_seen_timestamp = None
    prev_pir_ts = None
    pending_alarm_ts = None
    for reading in readings:
        timestamp = reading.date_timestamp
        if reading.sensor == "buzzer" and reading.content >= 1.0:
            pending_alarm_ts = timestamp
        elif reading.sensor == "pir" and reading.content >= 1.0:
            total_motion_events += 1
            last_seen_timestamp = timestamp
            if prev_pir_ts is not None:
                gap = (timestamp - prev_pir_ts).total_seconds()
                if 0 <= gap <= SESSION_GAP_SECONDS:
                    active_session_seconds += gap
            prev_pir_ts = timestamp
            if pending_alarm_ts is not None:
                latency = (timestamp - pending_alarm_ts).total_seconds()
                if latency >= 0:
                    last_alarm_latency_seconds = round(latency, 2)
                pending_alarm_ts = None
    return RoutineAnalytics(
        total_motion_events=total_motion_events,
        active_session_seconds=round(active_session_seconds, 2),
        last_alarm_latency_seconds=last_alarm_latency_seconds,
        last_seen_timestamp=last_seen_timestamp,
    )