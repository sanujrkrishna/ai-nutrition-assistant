"""Unit tests for Tool 1: User Profile & Constraint Engine."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from src.schemas.profile import ProfileToolInput
from src.tools.base import DataValidationError, ToolTimeoutError
from src.tools.profile_tool import load_user_profile_constraints


def test_load_sample_profile_success(data_dir: Path) -> None:
    result = load_user_profile_constraints(
        ProfileToolInput(profile_path=data_dir / "profile.json")
    )
    assert result.profile.user_id == "user_001"
    assert result.blocked_allergens == ["peanut", "shellfish"]
    assert result.blocked_ingredients == ["cilantro"]
    assert result.normalized_preferences == ["high_protein", "omnivore"]
    assert result.effective_plan_budget == 65.0
    assert result.macro_bounds["calories"] == (1848.0, 2352.0)


def test_profile_normalizes_case_and_scales_multi_week_budget() -> None:
    payload = {
        "user_id": "u2",
        "name": "Sam",
        "dietary_preferences": [" Vegan ", "VEGAN"],
        "allergies": [" Soy ", "TREE_NUT"],
        "excluded_ingredients": [" Cilantro"],
        "daily_targets": {
            "calories": 2000,
            "protein_g": 120,
            "carbs_g": 240,
            "fat_g": 65,
            "tolerance_pct": 0.1,
        },
        "weekly_budget": 70.0,
        "plan_days": 14,
        "meals_per_day": 3,
    }
    result = load_user_profile_constraints(ProfileToolInput(profile_data=payload))
    assert result.normalized_preferences == ["vegan"]
    assert result.blocked_allergens == ["soy", "tree_nut"]
    assert result.blocked_ingredients == ["cilantro"]
    assert result.effective_plan_budget == 140.0


def test_profile_missing_file_raises_data_validation_error(tmp_path: Path) -> None:
    with pytest.raises(DataValidationError, match="not found"):
        load_user_profile_constraints(
            ProfileToolInput(profile_path=tmp_path / "does_not_exist.json")
        )


def test_profile_invalid_budget_and_negative_macros_fail() -> None:
    bad_payload = {
        "user_id": "u3",
        "name": "Bad",
        "daily_targets": {"calories": -100, "protein_g": 100, "carbs_g": 100, "fat_g": 50},
        "weekly_budget": 0,
    }
    with pytest.raises(DataValidationError):
        load_user_profile_constraints(ProfileToolInput(profile_data=bad_payload))


def test_profile_requires_path_or_data() -> None:
    with pytest.raises(DataValidationError, match="Either 'profile_path' or 'profile_data'"):
        load_user_profile_constraints(ProfileToolInput())


def test_profile_timeout_triggers_tool_timeout_error(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import src.tools.profile_tool as mod

    def slow_exec(_tool_input: ProfileToolInput):
        time.sleep(0.15)
        raise AssertionError("Should have timed out")

    monkeypatch.setattr(mod, "_execute_profile_engine", slow_exec)
    with pytest.raises(ToolTimeoutError, match="timed out"):
        load_user_profile_constraints(
            ProfileToolInput(profile_path=data_dir / "profile.json", timeout_seconds=0.03)
        )
