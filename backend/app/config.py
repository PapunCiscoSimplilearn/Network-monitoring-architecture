import os
import secrets
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

from app.db.database import BACKEND_ROOT

load_dotenv(BACKEND_ROOT / ".env")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_MINUTES = 30
CORS_ORIGINS = [origin.strip() for origin in os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_jwt_secret() -> str:
    configured = os.getenv("JWT_SECRET_KEY", "")
    if configured:
        if len(configured) < 32:
            raise RuntimeError("JWT_SECRET_KEY must contain at least 32 characters")
        return configured
    path: Path = BACKEND_ROOT / ".jwt_secret"
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        pass
    else:
        with os.fdopen(descriptor, "w", encoding="utf-8") as secret_file:
            secret_file.write(secrets.token_urlsafe(48))
    secret = path.read_text(encoding="utf-8").strip()
    if len(secret) < 32:
        raise RuntimeError("Local JWT signing key is invalid")
    return secret