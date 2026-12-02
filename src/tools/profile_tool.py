"""Tool 1: User Profile & Constraint Engine."""

from __future__ import annotations

from pydantic import ValidationError

from src.schemas.profile import (
    ProfileConstraintResult,
    ProfileToolInput,
    UserProfile,
)
from src.tools.base import DataValidationError, load_and_validate_json, run_with_timeout


def _compute_bounds(target: float, tolerance_pct: float) -> tuple[float, float]:
    """Compute inclusive lower and upper bounds around a target value."""
    low = round(target * (1.0 - tolerance_pct), 2)
    high = round(target * (1.0 + tolerance_pct), 2)
    return (low, high)


def _execute_profile_engine(tool_input: ProfileToolInput) -> ProfileConstraintResult:
    if tool_input.profile_data is not None:
        try:
            profile = UserProfile.model_validate(tool_input.profile_data)
        except ValidationError as exc:
            raise DataValidationError(f"Invalid profile payload: {exc}") from exc
    elif tool_input.profile_path is not None:
        profile = load_and_validate_json(tool_input.profile_path, UserProfile)
    else:
        raise DataValidationError("Either 'profile_path' or 'profile_data' must be provided.")

    tol = profile.daily_targets.tolerance_pct
    macro_bounds = {
        "calories": _compute_bounds(profile.daily_targets.calories, tol),
        "protein_g": _compute_bounds(profile.daily_targets.protein_g, tol),
        "carbs_g": _compute_bounds(profile.daily_targets.carbs_g, tol),
        "fat_g": _compute_bounds(profile.daily_targets.fat_g, tol),
    }

    # Weekly budget applies to a shopping trip up to 7 days; plans > 7 days scale proportionally.
    weeks_factor = max(1.0, profile.plan_days / 7.0)
    effective_budget = round(profile.weekly_budget * weeks_factor, 2)

    return ProfileConstraintResult(
        profile=profile,
        blocked_allergens=sorted(set(profile.allergies)),
        blocked_ingredients=sorted(set(profile.excluded_ingredients)),
        normalized_preferences=list(profile.dietary_preferences),
        effective_plan_budget=effective_budget,
        macro_bounds=macro_bounds,
    )


def load_user_profile_constraints(tool_input: ProfileToolInput) -> ProfileConstraintResult:
    """Load and validate user profile preferences, exclusions, targets, and budget."""
    return run_with_timeout(
        _execute_profile_engine,
        tool_input.timeout_seconds,
        tool_input,
    )
