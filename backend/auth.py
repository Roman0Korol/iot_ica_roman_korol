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

SECRET_KEY = os.getenv("SECRET_KEY", "").strip()
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY environment variable must be set.")
SESSION_COOKIE_NAME = "mirror_haven_session"

password_hasher = PasswordHash((BcryptHasher(),))

def hash_password(password: str) -> str:
    return password_hasher.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hasher.verify(plain_password, hashed_password)

def create_session_token(username: str) -> str:
    signature = hmac.new(
        SECRET_KEY.encode(), username.encode(), hashlib.sha256
    ).hexdigest()
    return f"{username}.{signature}"

def verify_session_token(token: str | None) -> str | None:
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
    username = os.getenv("ADMIN_USERNAME", "").strip()
    email = os.getenv("ADMIN_EMAIL", "").strip()
    if not username:
        raise RuntimeError("ADMIN_USERNAME environment variable must be set.")
    user = db.scalar(select(User).where(User.username == username))
    if not user:
        password = os.getenv("ADMIN_PASSWORD", "")
        if not password or not email:
            raise RuntimeError(
                "ADMIN_EMAIL and ADMIN_PASSWORD environment variables must be set to create the initial admin user."
            )
        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user