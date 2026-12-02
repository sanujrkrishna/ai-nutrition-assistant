"""Pydantic schemas for User Profile & Constraint Engine."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _normalize_tags(values: list[str]) -> list[str]:
    """Normalize string tags to lowercase, deduplicated in insertion order."""
    seen: set[str] = set()
    normalized: list[str] = []
    for item in values:
        cleaned = item.strip().lower()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            normalized.append(cleaned)
    return normalized


class MacroTargets(BaseModel):
    """Daily nutritional targets and acceptable adherence tolerance."""

    model_config = ConfigDict(extra="forbid")

    calories: float = Field(..., gt=0, description="Daily calorie target in kcal.")
    protein_g: float = Field(..., gt=0, description="Daily protein target in grams.")
    carbs_g: float = Field(..., ge=0, description="Daily carbohydrate target in grams.")
    fat_g: float = Field(..., ge=0, description="Daily fat target in grams.")
    tolerance_pct: float = Field(
        0.12,
        gt=0,
        le=0.5,
        description="Allowed fractional deviation from daily macro/calorie targets.",
    )


class UserProfile(BaseModel):
    """Structured user dietary profile, exclusions, targets, and budget."""

    model_config = ConfigDict(extra="forbid")

    user_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    dietary_preferences: list[str] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    excluded_ingredients: list[str] = Field(default_factory=list)
    daily_targets: MacroTargets
    weekly_budget: float = Field(..., gt=0, description="Maximum weekly grocery budget.")
    currency: str = Field("USD", min_length=3, max_length=3)
    plan_days: int = Field(3, ge=1, le=14)
    meals_per_day: int = Field(4, ge=1, le=6)

    @field_validator("dietary_preferences", "allergies", "excluded_ingredients", mode="before")
    @classmethod
    def _clean_tag_lists(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("Expected a list of strings.")
        return _normalize_tags([str(v) for v in value])


class ProfileToolInput(BaseModel):
    """Input schema for the User Profile & Constraint Engine tool."""

    model_config = ConfigDict(extra="forbid")

    profile_path: Path | None = None
    profile_data: dict[str, Any] | None = None
    timeout_seconds: float = Field(5.0, gt=0)


class ProfileConstraintResult(BaseModel):
    """Validated user constraints and derived planning bounds."""

    model_config = ConfigDict(extra="forbid")

    profile: UserProfile
    blocked_allergens: list[str]
    blocked_ingredients: list[str]
    normalized_preferences: list[str]
    effective_plan_budget: float = Field(..., gt=0)
    macro_bounds: dict[str, tuple[float, float]]
