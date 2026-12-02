"""Pydantic schemas for Smart Shopping & Budget Optimizer."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.schemas.meal_plan import MealGroceryResult
from src.schemas.pantry import FoodCategory, MacroBreakdown
from src.schemas.profile import ProfileConstraintResult

FlagType = Literal["ALLERGEN_CONFLICT", "OVER_BUDGET", "UNAVAILABLE"]


class StoreProduct(BaseModel):
    """Store SKU offering for an ingredient."""

    model_config = ConfigDict(extra="forbid")

    sku: str = Field(..., min_length=1)
    store: str = Field(..., min_length=1)
    ingredient_id: str = Field(..., min_length=1)
    product_name: str = Field(..., min_length=1)
    pack_grams: float = Field(..., gt=0)
    price: float = Field(..., gt=0)
    allergens: list[str] = Field(default_factory=list)
    quality_score: float = Field(0.85, ge=0.0, le=1.0)

    @field_validator("allergens", mode="before")
    @classmethod
    def _normalize_allergens(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("Expected a list of allergen strings.")
        return sorted({str(v).strip().lower() for v in value if str(v).strip()})


class StoreCatalog(BaseModel):
    """Multi-store product catalog."""

    model_config = ConfigDict(extra="forbid")

    products: list[StoreProduct] = Field(..., min_length=1)


class OptimizedCartItem(BaseModel):
    """Selected store product and quantity in the final shopping cart."""

    model_config = ConfigDict(extra="forbid")

    ingredient_id: str
    category: FoodCategory
    sku: str
    store: str
    product_name: str
    required_grams: float = Field(..., gt=0)
    pack_grams: float = Field(..., gt=0)
    packs_to_buy: int = Field(..., ge=1)
    total_grams: float = Field(..., gt=0)
    unit_price_per_100g: float = Field(..., gt=0)
    total_cost: float = Field(..., gt=0)
    nutrition_density_score: float = Field(..., ge=0)
    selection_reason: str


class FlaggedItem(BaseModel):
    """Warning or conflict detected during store optimization."""

    model_config = ConfigDict(extra="forbid")

    ingredient_id: str
    sku: str | None = None
    store: str | None = None
    flag_type: FlagType
    detail: str


class DailyNutritionSummary(BaseModel):
    """Average daily nutrition and target adherence summary."""

    model_config = ConfigDict(extra="forbid")

    plan_days: int = Field(..., ge=1)
    average_daily_macros: MacroBreakdown
    target_daily_macros: MacroBreakdown
    days_within_tolerance: int = Field(..., ge=0)


class ShoppingOptimizerInput(BaseModel):
    """Input schema for Smart Shopping & Budget Optimizer."""

    model_config = ConfigDict(extra="forbid")

    constraints: ProfileConstraintResult
    meal_plan_result: MealGroceryResult
    store_catalog_path: Path
    protein_per_100g_by_id: dict[str, float] = Field(default_factory=dict)
    calories_per_100g_by_id: dict[str, float] = Field(default_factory=dict)
    timeout_seconds: float = Field(5.0, gt=0)


class ShoppingOptimizerResult(BaseModel):
    """Final optimized cart, budget status, flags, and nutrition summary."""

    model_config = ConfigDict(extra="forbid")

    cart_items: list[OptimizedCartItem]
    total_estimated_cost: float = Field(..., ge=0)
    effective_budget: float = Field(..., gt=0)
    budget_remaining: float
    is_within_budget: bool
    flagged_items: list[FlaggedItem]
    daily_nutrition_summary: DailyNutritionSummary
