"""Unit tests for Tool 3: Meal & Grocery List Generator."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.schemas.meal_plan import MealGroceryInput
from src.schemas.pantry import PantryNutritionInput
from src.schemas.profile import ProfileToolInput
from src.tools.base import AllergenConflictError, DataValidationError
from src.tools.meal_grocery_tool import generate_meal_plan_and_grocery_list
from src.tools.pantry_nutrition_tool import lookup_pantry_and_nutrition
from src.tools.profile_tool import load_user_profile_constraints


def test_meal_plan_respects_allergies_pantry_and_targets(data_dir: Path) -> None:
    constraints = load_user_profile_constraints(
        ProfileToolInput(profile_path=data_dir / "profile.json")
    )
    pantry = lookup_pantry_and_nutrition(
        PantryNutritionInput(
            pantry_path=data_dir / "pantry.json",
            nutrition_db_path=data_dir / "nutrition_db.json",
        )
    )
    result = generate_meal_plan_and_grocery_list(
        MealGroceryInput(constraints=constraints, pantry_nutrition=pantry)
    )

    assert len(result.days) == 3
    assert all(day.within_target_tolerance for day in result.days)

    used_ingredients = set(result.total_required_grams.keys())
    assert "peanut_butter" not in used_ingredients
    assert "shrimp" not in used_ingredients
    assert "cilantro" not in used_ingredients

    # Pantry items used should reduce shopping quantities.
    assert result.pantry_used_grams["rolled_oats"] > 0
    assert result.pantry_used_grams["olive_oil"] > 0
    assert "olive_oil" not in {item.ingredient_id for item in result.shopping_list}
    assert result.categorized_shopping_list


def test_vegan_preference_filters_animal_products(data_dir: Path) -> None:
    constraints = load_user_profile_constraints(
        ProfileToolInput(
            profile_data={
                "user_id": "vegan_1",
                "name": "Riley",
                "dietary_preferences": ["vegan"],
                "allergies": ["peanut"],
                "daily_targets": {
                    "calories": 1900,
                    "protein_g": 95,
                    "carbs_g": 240,
                    "fat_g": 60,
                    "tolerance_pct": 0.15,
                },
                "weekly_budget": 70.0,
                "plan_days": 2,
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
    result = generate_meal_plan_and_grocery_list(
        MealGroceryInput(constraints=constraints, pantry_nutrition=pantry)
    )
    for ing_id in result.total_required_grams:
        assert "vegan" in pantry.catalog_by_id[ing_id].diet_tags


def test_impossible_allergies_raise_allergen_conflict_error(data_dir: Path) -> None:
    constraints = load_user_profile_constraints(
        ProfileToolInput(
            profile_data={
                "user_id": "strict",
                "name": "Blocked",
                "dietary_preferences": ["vegan"],
                "allergies": ["soy", "tree_nut", "peanut"],
                "daily_targets": {
                    "calories": 1800,
                    "protein_g": 80,
                    "carbs_g": 200,
                    "fat_g": 60,
                },
                "weekly_budget": 50.0,
                "plan_days": 1,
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
    with pytest.raises(AllergenConflictError, match="No safe meal templates"):
        generate_meal_plan_and_grocery_list(
            MealGroceryInput(constraints=constraints, pantry_nutrition=pantry)
        )


def test_empty_templates_raise_data_validation_error(data_dir: Path) -> None:
    constraints = load_user_profile_constraints(
        ProfileToolInput(profile_path=data_dir / "profile.json")
    )
    pantry = lookup_pantry_and_nutrition(
        PantryNutritionInput(
            pantry_path=data_dir / "pantry.json",
            nutrition_db_path=data_dir / "nutrition_db.json",
        )
    )
    with pytest.raises(DataValidationError, match="empty"):
        generate_meal_plan_and_grocery_list(
            MealGroceryInput(constraints=constraints, pantry_nutrition=pantry, meal_templates=[])
        )
