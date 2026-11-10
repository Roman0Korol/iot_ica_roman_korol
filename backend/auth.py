import hashlib
import hmac
import os
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, Request, status
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User

load_dotenv()  

SECRET_KEY = os.getenv("SECRET_KEY", "hope we don't use this in production")
SESSION_COOKIE_NAME = "mirror_haven_session"

password_hasher = PasswordHash((BcryptHasher(),))

def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt hasher."""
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
    """blocks unauthenticated requests (401)."""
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
    password = os.getenv("ADMIN_PASSWORD", "MirrorHaven2026!")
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