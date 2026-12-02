"""Tool 2: Pantry & Nutrition Lookup Tool."""

from __future__ import annotations

from typing import Iterable

from pydantic import ValidationError

from src.schemas.pantry import (
    IngredientNutrition,
    MacroBreakdown,
    NutritionDatabase,
    PantryInventory,
    PantryNutritionInput,
    PantryNutritionResult,
    UnitType,
)
from src.tools.base import DataValidationError, load_and_validate_json, run_with_timeout


def convert_to_grams(quantity: float, unit: UnitType, entry: IngredientNutrition) -> float:
    """Normalize a quantity in g/kg/ml/l/piece to grams using catalog conversion factors."""
    if quantity < 0:
        raise DataValidationError(
            f"Quantity for '{entry.ingredient_id}' must be non-negative, got {quantity}."
        )
    if unit == "g":
        return float(quantity)
    if unit == "kg":
        return float(quantity) * 1000.0
    if unit == "ml":
        factor = entry.grams_per_ml if entry.grams_per_ml is not None else 1.0
        return float(quantity) * factor
    if unit == "l":
        factor = entry.grams_per_ml if entry.grams_per_ml is not None else 1.0
        return float(quantity) * 1000.0 * factor
    if unit == "piece":
        if entry.grams_per_piece is None:
            raise DataValidationError(
                f"Ingredient '{entry.ingredient_id}' has no 'grams_per_piece' conversion."
            )
        return float(quantity) * entry.grams_per_piece
    raise DataValidationError(f"Unsupported unit '{unit}' for '{entry.ingredient_id}'.")


def calculate_ingredient_macros(entry: IngredientNutrition, grams: float) -> MacroBreakdown:
    """Calculate calories, protein, carbs, and fats for a given gram amount."""
    if grams < 0:
        raise DataValidationError(f"Gram amount must be non-negative, got {grams}.")
    scale = grams / 100.0
    return MacroBreakdown(
        calories=round(entry.calories_per_100g * scale, 2),
        protein_g=round(entry.protein_per_100g * scale, 2),
        carbs_g=round(entry.carbs_per_100g * scale, 2),
        fat_g=round(entry.fat_per_100g * scale, 2),
    )


def sum_macros(breakdowns: Iterable[MacroBreakdown]) -> MacroBreakdown:
    """Sum multiple MacroBreakdown records cleanly."""
    calories = 0.0
    protein_g = 0.0
    carbs_g = 0.0
    fat_g = 0.0
    for item in breakdowns:
        calories += item.calories
        protein_g += item.protein_g
        carbs_g += item.carbs_g
        fat_g += item.fat_g
    return MacroBreakdown(
        calories=round(calories, 2),
        protein_g=round(protein_g, 2),
        carbs_g=round(carbs_g, 2),
        fat_g=round(fat_g, 2),
    )


def _execute_pantry_nutrition_lookup(tool_input: PantryNutritionInput) -> PantryNutritionResult:
    nutrition_db = load_and_validate_json(tool_input.nutrition_db_path, NutritionDatabase)
    if tool_input.pantry_data is not None:
        try:
            pantry = PantryInventory.model_validate(tool_input.pantry_data)
        except ValidationError as exc:
            raise DataValidationError(f"Invalid pantry payload: {exc}") from exc
    elif tool_input.pantry_path is not None:
        pantry = load_and_validate_json(tool_input.pantry_path, PantryInventory)
    else:
        raise DataValidationError("Either 'pantry_path' or 'pantry_data' must be provided.")

    catalog_by_id: dict[str, IngredientNutrition] = {}
    for entry in nutrition_db.ingredients:
        if entry.ingredient_id in catalog_by_id:
            raise DataValidationError(
                f"Duplicate ingredient_id '{entry.ingredient_id}' in nutrition database."
            )
        catalog_by_id[entry.ingredient_id] = entry

    pantry_grams_by_id: dict[str, float] = {}
    for item in pantry.items:
        entry = catalog_by_id.get(item.ingredient_id)
        if entry is None:
            raise DataValidationError(
                f"Pantry item '{item.ingredient_id}' not found in nutrition database."
            )
        grams = convert_to_grams(item.quantity, item.unit, entry)
        pantry_grams_by_id[item.ingredient_id] = round(
            pantry_grams_by_id.get(item.ingredient_id, 0.0) + grams,
            2,
        )

    ingredient_macros: dict[str, MacroBreakdown] = {}
    for req in tool_input.ingredients_to_calculate:
        entry = catalog_by_id.get(req.ingredient_id)
        if entry is None:
            raise DataValidationError(
                f"Requested ingredient '{req.ingredient_id}' not found in nutrition database."
            )
        grams = convert_to_grams(req.quantity, req.unit, entry)
        macros = calculate_ingredient_macros(entry, grams)
        if req.ingredient_id in ingredient_macros:
            ingredient_macros[req.ingredient_id] = sum_macros(
                [ingredient_macros[req.ingredient_id], macros]
            )
        else:
            ingredient_macros[req.ingredient_id] = macros

    total_macros = sum_macros(ingredient_macros.values())

    return PantryNutritionResult(
        catalog_by_id=catalog_by_id,
        pantry_items=pantry.items,
        pantry_grams_by_id=pantry_grams_by_id,
        calculated_macros=total_macros,
        ingredient_macros=ingredient_macros,
    )


def lookup_pantry_and_nutrition(tool_input: PantryNutritionInput) -> PantryNutritionResult:
    """Load pantry inventory and nutrition catalog, normalize units, and compute macros."""
    return run_with_timeout(
        _execute_pantry_nutrition_lookup,
        tool_input.timeout_seconds,
        tool_input,
    )
