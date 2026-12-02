"""Configuration management loading secrets and settings from `.env`."""

from __future__ import annotations

import os
from pathlib import Path
from pydantic import BaseModel, ConfigDict, Field


def _load_dotenv_file(dotenv_path: Path) -> None:
    """Load `.env` via python-dotenv if available, or fall back to a safe parser."""
    try:
        from dotenv import load_dotenv  # type: ignore import-not-found

        load_dotenv(dotenv_path=dotenv_path, override=False)
        return
    except ImportError:
        pass

    if not dotenv_path.exists():
        return

    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


DEFAULT_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


def _parse_allowed_origins(raw_origins: str | None) -> list[str]:
    """Parse comma-separated CORS origins, falling back to local Vite dev origins."""
    if not raw_origins or not raw_origins.strip():
        return list(DEFAULT_ALLOWED_ORIGINS)
    parsed = [origin.strip().rstrip("/") for origin in raw_origins.split(",") if origin.strip()]
    return parsed or list(DEFAULT_ALLOWED_ORIGINS)


class AgentSettings(BaseModel):
    """Runtime settings for the Personal Nutrition & Smart Shopping Agent."""

    model_config = ConfigDict(extra="forbid")

    project_root: Path
    data_dir: Path
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"
    default_timeout_seconds: float = Field(10.0, gt=0)
    allowed_origins: list[str] = Field(default_factory=lambda: list(DEFAULT_ALLOWED_ORIGINS))
    port: int = Field(8000, ge=1, le=65535)


def load_settings(project_root: Path | None = None) -> AgentSettings:
    """Load runtime settings and environment variables from `.env`."""
    root = project_root or Path(__file__).resolve().parent.parent
    _load_dotenv_file(root / ".env")

    raw_key = os.getenv("GEMINI_API_KEY", "").strip()
    timeout_raw = os.getenv("AGENT_DEFAULT_TIMEOUT_SECONDS", "10.0").strip()
    try:
        timeout = float(timeout_raw)
    except ValueError:
        timeout = 10.0

    port_raw = os.getenv("PORT", "8000").strip()
    try:
        port = int(port_raw)
    except ValueError:
        port = 8000

    return AgentSettings(
        project_root=root,
        data_dir=root / "data",
        gemini_api_key=raw_key or None,
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip() or "gemini-2.0-flash",
        default_timeout_seconds=timeout if timeout > 0 else 10.0,
        allowed_origins=_parse_allowed_origins(os.getenv("ALLOWED_ORIGINS")),
        port=port if 1 <= port <= 65535 else 8000,
    )
