from __future__ import annotations
from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field

class UserBase(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr = Field(max_length=320)

class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=255)

class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    image_file: str | None = None
    image_path: str

class UserUpdate(UserBase):
    username: str | None = Field(default=None, min_length=3, max_length=50)
    email: EmailStr | None = Field(default=None, max_length=320)
    image_file: str | None = Field(default=None)

class ReadingBase(BaseModel):
    sensor: str = Field(min_length=1, max_length=30)
    content: float

class ReadingCreate(ReadingBase):
     user_id: int

class ReadingResponse(ReadingBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    date_timestamp: datetime
    author: UserResponse

class ReadingUpdate(BaseModel):
    sensor: str | None = Field(default=None, min_length=1, max_length=30)
    content: float | None = Field(default=None)


class RoutineAnalytics(BaseModel):
    total_motion_events: int = 0
    active_session_seconds: float = 0.0
    last_alarm_latency_seconds: float | None = None
    last_seen_timestamp: datetime | None = None

class WeatherHour(BaseModel):
    time: str = Field(description="Local hour label, e.g. '16:00'")
    temperature: float
    label: str
    icon: str


class WeatherResponse(BaseModel):
    city: str
    temperature: float
    feels_like: float
    label: str
    icon: str
    high: float
    low: float
    hourly: list[WeatherHour]
    fetched_at: datetime
    stale: bool = False
