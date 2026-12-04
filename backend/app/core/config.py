"""Runtime configuration for the ABIGUS backend API."""

import os
from dataclasses import dataclass

DEFAULT_MAX_ENCODE_BYTES = 25 * 1024 * 1024  # 25 MiB
DEFAULT_MAX_DECODE_BYTES = 40 * 1024 * 1024  # 40 MiB (accounts for container + carrier overhead)
DEFAULT_CORS_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
)


def _read_positive_int(env_var: str, default: int) -> int:
    raw = os.getenv(env_var)
    if raw is None:
        return default
    value = int(raw)
    if value <= 0:
        raise ValueError(f"{env_var} must be positive")
    return value


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables with safe defaults."""

    max_encode_bytes: int
    max_decode_bytes: int
    cors_origins: tuple[str, ...]


def get_settings() -> Settings:
    """Build application settings from environment variables."""
    raw_origins = os.getenv("ABIGUS_CORS_ORIGINS")
    if raw_origins:
        origins = tuple(origin.strip() for origin in raw_origins.split(",") if origin.strip())
    else:
        origins = DEFAULT_CORS_ORIGINS

    return Settings(
        max_encode_bytes=_read_positive_int("ABIGUS_MAX_ENCODE_BYTES", DEFAULT_MAX_ENCODE_BYTES),
        max_decode_bytes=_read_positive_int("ABIGUS_MAX_DECODE_BYTES", DEFAULT_MAX_DECODE_BYTES),
        cors_origins=origins,
    )
