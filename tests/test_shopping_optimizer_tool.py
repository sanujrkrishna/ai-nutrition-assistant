"""Unit tests for Tool 4: Smart Shopping & Budget Optimizer."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.schemas.meal_plan import MealGroceryInput, MealGroceryResult, ShoppingListItem
from src.schemas.pantry import PantryNutritionInput
from src.schemas.profile import ProfileToolInput
from src.schemas.shopping import ShoppingOptimizerInput
from src.tools.base import DataValidationError
from src.tools.meal_grocery_tool import generate_meal_plan_and_grocery_list
from src.tools.pantry_nutrition_tool import lookup_pantry_and_nutrition
from src.tools.profile_tool import load_user_profile_constraints
from src.tools.shopping_optimizer_tool import optimize_shopping_and_budget


def _build_base_pipeline(data_dir: Path, weekly_budget: float = 65.0):
    constraints = load_user_profile_constraints(
        ProfileToolInput(
            profile_data={
                "user_id": "u1",
                "name": "Alex",
                "dietary_preferences": ["high_protein", "omnivore"],
                "allergies": ["peanut", "shellfish"],
                "excluded_ingredients": ["cilantro"],
                "daily_targets": {
                    "calories": 2100,
                    "protein_g": 150,
                    "carbs_g": 210,
                    "fat_g": 70,
                    "tolerance_pct": 0.12,
                },
                "weekly_budget": weekly_budget,
                "plan_days": 3,
                "meals_per_day": 4,
            }
        )
    )
    pantry = lookup_pantry_and_nutrition(
        PantryNutritionInput(
            pantry_path=data_dir / "pantry.json",
            nutrition_db_path=data_dir / "nutrition_db.json",
        )
    )
    meal_plan = generate_meal_plan_and_grocery_list(
        MealGroceryInput(constraints=constraints, pantry_nutrition=pantry)
    )
    return constraints, pantry, meal_plan


def test_optimizer_excludes_allergen_skus_and_fits_budget(data_dir: Path) -> None:
    constraints, pantry, meal_plan = _build_base_pipeline(data_dir, weekly_budget=65.0)
    result = optimize_shopping_and_budget(
        ShoppingOptimizerInput(
            constraints=constraints,
            meal_plan_result=meal_plan,
            store_catalog_path=data_dir / "store_catalog.json",
            protein_per_100g_by_id={k: v.protein_per_100g for k, v in pantry.catalog_by_id.items()},
            calories_per_100g_by_id={k: v.calories_per_100g for k, v in pantry.catalog_by_id.items()},
        )
    )
    assert result.is_within_budget is True
    assert result.total_estimated_cost <= 65.0
    skus = {item.sku for item in result.cart_items}
    assert "FM-ALMD-350" not in skus
    assert any(
        f.flag_type == "ALLERGEN_CONFLICT" and f.sku == "FM-ALMD-350"
        for f in result.flagged_items
    )
    assert result.daily_nutrition_summary.days_within_tolerance == 3


def test_optimizer_flags_over_budget_items(data_dir: Path) -> None:
    constraints, pantry, meal_plan = _build_base_pipeline(data_dir, weekly_budget=30.0)
    result = optimize_shopping_and_budget(
        ShoppingOptimizerInput(
            constraints=constraints,
            meal_plan_result=meal_plan,
            store_catalog_path=data_dir / "store_catalog.json",
            protein_per_100g_by_id={k: v.protein_per_100g for k, v in pantry.catalog_by_id.items()},
            calories_per_100g_by_id={k: v.calories_per_100g for k, v in pantry.catalog_by_id.items()},
        )
    )
    assert result.is_within_budget is False
    assert result.budget_remaining < 0
    assert any(flag.flag_type == "OVER_BUDGET" for flag in result.flagged_items)


def test_optimizer_flags_unavailable_ingredient(data_dir: Path) -> None:
    constraints, _, meal_plan = _build_base_pipeline(data_dir, weekly_budget=100.0)
    custom_plan = MealGroceryResult(
        days=meal_plan.days,
        total_required_grams={"truffle_oil": 100.0},
        pantry_used_grams={},
        shopping_list=[
            ShoppingListItem(
                ingredient_id="truffle_oil",
                name="Truffle Oil",
                category="fat",
                required_grams=100.0,
                pantry_deducted_grams=0.0,
                to_buy_grams=100.0,
            )
        ],
        categorized_shopping_list={},
    )
    result = optimize_shopping_and_budget(
        ShoppingOptimizerInput(
            constraints=constraints,
            meal_plan_result=custom_plan,
            store_catalog_path=data_dir / "store_catalog.json",
        )
    )
    assert result.cart_items == []
    assert any(
        f.flag_type == "UNAVAILABLE" and f.ingredient_id == "truffle_oil"
        for f in result.flagged_items
    )


def test_optimizer_missing_catalog_raises_error(data_dir: Path, tmp_path: Path) -> None:
    constraints, _, meal_plan = _build_base_pipeline(data_dir)
    with pytest.raises(DataValidationError, match="not found"):
        optimize_shopping_and_budget(
            ShoppingOptimizerInput(
                constraints=constraints,
                meal_plan_result=meal_plan,
                store_catalog_path=tmp_path / "missing_catalog.json",
            )
        )
