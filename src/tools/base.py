"""Shared error types, JSON validation helpers, and timeout wrappers for tools."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeoutError
from pathlib import Path
from typing import Any, Callable, TypeVar

from pydantic import BaseModel, ValidationError

TModel = TypeVar("TModel", bound=BaseModel)
TResult = TypeVar("TResult")


class ToolExecutionError(Exception):
    """Base exception raised by agent tools on recoverable failures."""


class DataValidationError(ToolExecutionError):
    """Raised when an input file is missing, unreadable, or fails schema validation."""


class AllergenConflictError(ToolExecutionError):
    """Raised when no safe non-allergenic option satisfies user constraints."""


class ToolTimeoutError(ToolExecutionError):
    """Raised when a tool exceeds its configured execution timeout."""


def run_with_timeout(
    func: Callable[..., TResult],
    timeout_seconds: float,
    *args: Any,
    **kwargs: Any,
) -> TResult:
    """Execute a synchronous callable with a strict wall-clock timeout."""
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive.")

    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(func, *args, **kwargs)
    try:
        return future.result(timeout=timeout_seconds)
    except FuturesTimeoutError as exc:
        future.cancel()
        raise ToolTimeoutError(
            f"Tool '{getattr(func, '__name__', 'callable')}' timed out after {timeout_seconds:.2f}s."
        ) from exc
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


def load_and_validate_json(path: Path, model_cls: type[TModel]) -> TModel:
    """Read a JSON file from disk and validate it into a strict Pydantic model."""
    if not path.exists():
        raise DataValidationError(f"Required data file not found: {path}")

    try:
        raw_text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise DataValidationError(f"Failed to read file {path}: {exc}") from exc

    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise DataValidationError(f"Invalid JSON in {path}: {exc}") from exc

    try:
        return model_cls.model_validate(payload)
    except ValidationError as exc:
        raise DataValidationError(f"Schema validation failed for {path}: {exc}") from exc
