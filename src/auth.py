import base64
import binascii
import hashlib
import hmac
import json
import logging
import os
import secrets
import time
from pathlib import Path

from fastapi import HTTPException, Request

TEACHERS_FILE = Path(__file__).with_name("teachers.json")
SESSION_COOKIE = "teacher_session"
SESSION_MAX_AGE = 8 * 60 * 60
PASSWORD_HASH_ITERATIONS = 310_000

logger = logging.getLogger(__name__)
_configured_session_secret = os.environ.get("SESSION_SECRET")
if _configured_session_secret:
    _session_secret = _configured_session_secret.encode("utf-8")
else:
    _session_secret = secrets.token_bytes(32)
    logger.warning(
        "SESSION_SECRET is not configured; teacher sessions will not survive "
        "server restarts. Set SESSION_SECRET for a stable deployment."
    )


def load_teachers() -> dict[str, dict[str, str]]:
    try:
        data = json.loads(TEACHERS_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}

    teachers = data.get("teachers") if isinstance(data, dict) else None
    if not isinstance(teachers, dict):
        raise ValueError(f"{TEACHERS_FILE} must contain a 'teachers' object")

    for username, credentials in teachers.items():
        if (
            not isinstance(username, str)
            or not username
            or not isinstance(credentials, dict)
            or not isinstance(credentials.get("salt"), str)
            or not isinstance(credentials.get("password_hash"), str)
        ):
            raise ValueError(f"Invalid teacher credentials in {TEACHERS_FILE}")
        try:
            bytes.fromhex(credentials["salt"])
            bytes.fromhex(credentials["password_hash"])
        except ValueError as exc:
            raise ValueError(
                f"Invalid password hash for teacher '{username}' in {TEACHERS_FILE}"
            ) from exc

    return teachers


def hash_password(password: str) -> dict[str, str]:
    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_HASH_ITERATIONS,
    )
    return {"salt": salt.hex(), "password_hash": password_hash.hex()}


def verify_password(password: str, credentials: dict[str, str]) -> bool:
    salt = bytes.fromhex(credentials["salt"])
    expected_hash = bytes.fromhex(credentials["password_hash"])
    candidate_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_HASH_ITERATIONS,
    )
    return hmac.compare_digest(candidate_hash, expected_hash)


def create_session_token(username: str, now: int | None = None) -> str:
    issued_at = int(time.time()) if now is None else now
    payload = json.dumps(
        {"username": username, "expires_at": issued_at + SESSION_MAX_AGE},
        separators=(",", ":"),
    ).encode("utf-8")
    encoded_payload = base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=")
    signature = hmac.new(
        _session_secret, encoded_payload.encode("ascii"), hashlib.sha256
    ).hexdigest()
    return f"{encoded_payload}.{signature}"


def get_session_username(token: str | None, now: int | None = None) -> str | None:
    if not token:
        return None

    try:
        encoded_payload, signature = token.split(".", 1)
        expected_signature = hmac.new(
            _session_secret, encoded_payload.encode("ascii"), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(signature, expected_signature):
            return None

        payload_bytes = base64.urlsafe_b64decode(
            encoded_payload + "=" * (-len(encoded_payload) % 4)
        )
        payload = json.loads(payload_bytes)
    except (ValueError, TypeError, UnicodeDecodeError, binascii.Error):
        return None

    if not isinstance(payload, dict):
        return None
    username = payload.get("username")
    expires_at = payload.get("expires_at")
    current_time = int(time.time()) if now is None else now
    if (
        not isinstance(username, str)
        or not isinstance(expires_at, int)
        or current_time >= expires_at
    ):
        return None
    return username


def get_authenticated_teacher(request: Request) -> str | None:
    username = get_session_username(request.cookies.get(SESSION_COOKIE))
    if username is None:
        return None
    return username if username in load_teachers() else None


def require_teacher(request: Request) -> str:
    username = get_authenticated_teacher(request)
    if username is None:
        raise HTTPException(
            status_code=401,
            detail="Teacher login required to manage activity registrations",
        )
    return username
