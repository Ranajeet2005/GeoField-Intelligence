import hashlib
import hmac
import secrets

from datetime import datetime, timedelta, timezone

from jose import jwt, JWTError

from app.core.config import settings


def hash_password(password: str) -> str:

    salt = secrets.token_bytes(16)

    hashed = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=2**14,
        r=8,
        p=1
    )

    return f"scrypt${salt.hex()}${hashed.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:

    try:
        algorithm, salt_hex, digest_hex = stored_hash.split("$", 2)

        if algorithm != "scrypt":
            return False

        salt = bytes.fromhex(salt_hex)

        calculated = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=2**14,
            r=8,
            p=1
        )

        return hmac.compare_digest(
            calculated.hex(),
            digest_hex
        )

    except (ValueError, TypeError):
        return False


def create_access_token(subject: str) -> str:

    expiration = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": subject,
        "exp": expiration
    }

    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )


def decode_access_token(token: str):

    try:

        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )

        return payload.get("sub")

    except JWTError:
        return None