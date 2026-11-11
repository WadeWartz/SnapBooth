import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import bcrypt
from jose import JWTError, jwt

from app.core.config import settings


def _prepare_bcrypt_bytes(plain_password: str) -> bytes:
    """Encode password for bcrypt, pre-hashing with SHA-256 if UTF-8 length exceeds 72 bytes."""
    password_bytes = plain_password.encode("utf-8")
    if len(password_bytes) > 72:
        return hashlib.sha256(password_bytes).hexdigest().encode("utf-8")
    return password_bytes


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using salted bcrypt."""
    prepared = _prepare_bcrypt_bytes(plain_password)
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(prepared, salt).decode("utf-8")


# Alias for backward compatibility with database seed scripts
get_password_hash = hash_password


def verify_password(plain_password: str, hashed_password: Optional[str]) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    if not plain_password or not hashed_password:
        return False
    try:
        prepared = _prepare_bcrypt_bytes(plain_password)
        return bcrypt.checkpw(
            prepared,
            hashed_password.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False


def get_session_revision(hashed_value: Optional[str]) -> str:
    """Return a short non-reversible revision tag for session token revocation."""
    raw = (hashed_value or "oauth-only").encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def create_jwt_token(
    subject: str,
    role: str,
    token_type: str,
    expires_delta: timedelta,
    extra_claims: Optional[Dict[str, Any]] = None,
) -> str:
    """Encode a signed JWT with subject, role, token type, and expiration claims."""
    now = datetime.now(timezone.utc)
    expire = now + expires_delta
    payload: Dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_jwt_token(token: str) -> Dict[str, Any]:
    """Decode and validate a signed JWT. Raises JWTError if invalid or expired."""
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])


def generate_reset_token() -> str:
    """Generate a high-entropy URL-safe password reset token."""
    return secrets.token_urlsafe(32)


def hash_reset_token(raw_token: str) -> str:
    """Compute the SHA-256 hex digest of a raw password reset token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
