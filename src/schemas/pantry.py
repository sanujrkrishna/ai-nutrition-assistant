"""Pydantic schemas for Pantry & Nutrition Lookup Tool."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

UnitType = Literal["g", "kg", "ml", "l", "piece"]
FoodCategory = Literal["protein", "grain", "produce", "dairy", "fat", "pantry_staple", "other"]


class IngredientNutrition(BaseModel):
    """Per-100g nutrition catalog entry and canonical unit conversions."""

    model_config = ConfigDict(extra="forbid")

    ingredient_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    category: FoodCategory
    calories_per_100g: float = Field(..., ge=0)
    protein_per_100g: float = Field(..., ge=0)
    carbs_per_100g: float = Field(..., ge=0)
    fat_per_100g: float = Field(..., ge=0)
    grams_per_piece: float | None = Field(default=None, gt=0)
    grams_per_ml: float | None = Field(default=None, gt=0)
    allergens: list[str] = Field(default_factory=list)
    diet_tags: list[str] = Field(default_factory=list)

    @field_validator("allergens", "diet_tags", mode="before")
    @classmethod
    def _normalize_str_list(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("Expected a list of strings.")
        return sorted({str(v).strip().lower() for v in value if str(v).strip()})


class NutritionDatabase(BaseModel):
    """Collection of ingredient nutrition entries."""

    model_config = ConfigDict(extra="forbid")

    ingredients: list[IngredientNutrition] = Field(..., min_length=1)


class PantryItem(BaseModel):
    """Single ingredient currently available in the user's pantry."""

    model_config = ConfigDict(extra="forbid")

    ingredient_id: str = Field(..., min_length=1)
    quantity: float = Field(..., ge=0)
    unit: UnitType
    expires_in_days: int | None = Field(default=None, ge=0)


class PantryInventory(BaseModel):
    """User pantry inventory snapshot."""

    model_config = ConfigDict(extra="forbid")

    updated_at: str | None = None
    items: list[PantryItem] = Field(default_factory=list)


class IngredientAmount(BaseModel):
    """Ingredient quantity request for nutrition calculation."""

    model_config = ConfigDict(extra="forbid")

    ingredient_id: str = Field(..., min_length=1)
    quantity: float = Field(..., gt=0)
    unit: UnitType = "g"


class MacroBreakdown(BaseModel):
    """Calculated calories and macronutrients."""

    model_config = ConfigDict(extra="forbid")

    calories: float = Field(0.0, ge=0)
    protein_g: float = Field(0.0, ge=0)
    carbs_g: float = Field(0.0, ge=0)
    fat_g: float = Field(0.0, ge=0)


class PantryNutritionInput(BaseModel):
    """Input schema for Pantry & Nutrition Lookup Tool."""

    model_config = ConfigDict(extra="forbid")

    pantry_path: Path | None = None
    pantry_data: dict[str, Any] | None = None
    nutrition_db_path: Path
    ingredients_to_calculate: list[IngredientAmount] = Field(default_factory=list)
    timeout_seconds: float = Field(5.0, gt=0)


class PantryNutritionResult(BaseModel):
    """Validated nutrition catalog, normalized pantry stocks, and macro calculations."""

    model_config = ConfigDict(extra="forbid")

    catalog_by_id: dict[str, IngredientNutrition]
    pantry_items: list[PantryItem]
    pantry_grams_by_id: dict[str, float]
    calculated_macros: MacroBreakdown
    ingredient_macros: dict[str, MacroBreakdown]
