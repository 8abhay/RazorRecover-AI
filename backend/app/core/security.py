import hashlib
import hmac
import secrets
import bcrypt
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from app.core.config import settings


class UserRole(str, Enum):
    ADMIN = "admin"
    OPERATOR = "operator"
    VIEWER = "viewer"


def hash_password(password: str) -> str:
    """
    Hash a password for storing using bcrypt.
    """
    # Bcrypt has a 72-byte limit, so we hash the password first if it's longer
    if len(password.encode('utf-8')) > 72:
        password = hashlib.sha256(password.encode('utf-8')).hexdigest()
    
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against a hashed password.
    """
    # Handle the same 72-byte limit for verification
    if len(plain_password.encode('utf-8')) > 72:
        plain_password = hashlib.sha256(plain_password.encode('utf-8')).hexdigest()
    
    try:
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
    except Exception:
        return False


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token.
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access"
    })
    
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Decode and validate a JWT access token.
    Returns the payload if valid, None otherwise.
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None


def hash_api_key(api_key: str) -> str:
    """
    Hashes an API key securely using SHA-256 with a salt derived from SECRET_KEY.
    """
    salt = settings.SECRET_KEY.encode("utf-8")
    return hmac.new(salt, api_key.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_api_key(plain_api_key: str, hashed_key: str) -> bool:
    """
    Verifies a plain API key against the stored HMAC hash using constant-time comparison.
    """
    expected = hash_api_key(plain_api_key)
    return hmac.compare_digest(expected, hashed_key)


def generate_api_key(prefix: str = "rzr_live_") -> str:
    """
    Generates a secure random API key with a standard prefix.
    """
    random_bytes = secrets.token_urlsafe(32)
    return f"{prefix}{random_bytes}"
