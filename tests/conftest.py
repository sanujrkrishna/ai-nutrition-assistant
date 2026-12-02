"""Shared pytest fixtures for sample workspace data and temporary test files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest


@pytest.fixture(scope="session")
def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def data_dir(project_root: Path) -> Path:
    return project_root / "data"


@pytest.fixture
def write_json(tmp_path: Path):
    """Helper fixture to write arbitrary JSON payloads into a temporary directory."""

    def _write(filename: str, payload: Any) -> Path:
        target = tmp_path / filename
        target.write_text(json.dumps(payload), encoding="utf-8")
        return target

    return _write
