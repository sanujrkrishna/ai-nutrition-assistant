"""Pydantic schemas for Meal & Grocery List Generator."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from src.schemas.pantry import FoodCategory, MacroBreakdown, PantryNutritionResult
from src.schemas.profile import ProfileConstraintResult

MealSlot = Literal["breakfast", "lunch", "dinner", "snack"]


class MealIngredientSpec(BaseModel):
    """Ingredient allocation in grams for a meal."""

    model_config = ConfigDict(extra="forbid")

    ingredient_id: str = Field(..., min_length=1)
    grams: float = Field(..., gt=0)


class MealTemplate(BaseModel):
    """Base meal template eligible for constraint filtering and macro scaling."""

    model_config = ConfigDict(extra="forbid")

    template_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    slot: MealSlot
    diet_tags: list[str] = Field(default_factory=list)
    ingredients: list[MealIngredientSpec] = Field(..., min_length=1)


class PlannedMeal(BaseModel):
    """Concrete scaled meal assigned to a day and slot."""

    model_config = ConfigDict(extra="forbid")

    template_id: str
    name: str
    slot: MealSlot
    scale_factor: float = Field(..., gt=0)
    ingredients: list[MealIngredientSpec]
    macros: MacroBreakdown


class DailyMealPlan(BaseModel):
    """Full day's meal plan and daily macro adherence status."""

    model_config = ConfigDict(extra="forbid")

    day: int = Field(..., ge=1)
    meals: list[PlannedMeal]
    total_macros: MacroBreakdown
    within_target_tolerance: bool


class ShoppingListItem(BaseModel):
    """Consolidated grocery requirement after subtracting pantry stock."""

    model_config = ConfigDict(extra="forbid")

    ingredient_id: str
    name: str
    category: FoodCategory
    required_grams: float = Field(..., ge=0)
    pantry_deducted_grams: float = Field(..., ge=0)
    to_buy_grams: float = Field(..., gt=0)


class MealGroceryInput(BaseModel):
    """Input schema for Meal & Grocery List Generator."""

    model_config = ConfigDict(extra="forbid")

    constraints: ProfileConstraintResult
    pantry_nutrition: PantryNutritionResult
    meal_templates: list[MealTemplate] | None = None
    preferred_template_ids: list[str] | None = None
    timeout_seconds: float = Field(5.0, gt=0)


class MealGroceryResult(BaseModel):
    """Multi-day meal plan and pantry-adjusted categorized shopping list."""

    model_config = ConfigDict(extra="forbid")

    days: list[DailyMealPlan]
    total_required_grams: dict[str, float]
    pantry_used_grams: dict[str, float]
    shopping_list: list[ShoppingListItem]
    categorized_shopping_list: dict[str, list[ShoppingListItem]]
