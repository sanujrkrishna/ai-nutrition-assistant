"""Unit tests for Tool 2: Pantry & Nutrition Lookup Tool."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from src.schemas.pantry import IngredientAmount, PantryNutritionInput
from src.tools.base import DataValidationError, ToolTimeoutError
from src.tools.pantry_nutrition_tool import lookup_pantry_and_nutrition


def test_pantry_and_nutrition_lookup_success(data_dir: Path) -> None:
    result = lookup_pantry_and_nutrition(
        PantryNutritionInput(
            pantry_path=data_dir / "pantry.json",
            nutrition_db_path=data_dir / "nutrition_db.json",
            ingredients_to_calculate=[
                IngredientAmount(ingredient_id="eggs", quantity=2, unit="piece"),
                IngredientAmount(ingredient_id="rolled_oats", quantity=50, unit="g"),
            ],
        )
    )
    # 0.5 kg brown_rice -> 500g; 250 ml olive_oil * 0.92 -> 230g; 6 eggs * 50g -> 300g
    assert result.pantry_grams_by_id["brown_rice"] == 500.0
    assert result.pantry_grams_by_id["olive_oil"] == 230.0
    assert result.pantry_grams_by_id["eggs"] == 300.0
    assert result.pantry_grams_by_id["banana"] == 240.0

    # 2 eggs = 100g (143 kcal, 12.6g P) + 50g oats (194.5 kcal, 8.45g P)
    assert result.calculated_macros.calories == 337.5
    assert result.calculated_macros.protein_g == 21.05


def test_unknown_pantry_ingredient_raises_error(data_dir: Path, write_json) -> None:
    bad_pantry = write_json(
        "bad_pantry.json",
        {"items": [{"ingredient_id": "dragonfruit", "quantity": 100, "unit": "g"}]},
    )
    with pytest.raises(DataValidationError, match="dragonfruit"):
        lookup_pantry_and_nutrition(
            PantryNutritionInput(
                pantry_path=bad_pantry,
                nutrition_db_path=data_dir / "nutrition_db.json",
            )
        )


def test_piece_unit_without_conversion_raises_error(data_dir: Path, write_json) -> None:
    bad_pantry = write_json(
        "piece_pantry.json",
        {"items": [{"ingredient_id": "rolled_oats", "quantity": 2, "unit": "piece"}]},
    )
    with pytest.raises(DataValidationError, match="grams_per_piece"):
        lookup_pantry_and_nutrition(
            PantryNutritionInput(
                pantry_path=bad_pantry,
                nutrition_db_path=data_dir / "nutrition_db.json",
            )
        )


def test_unknown_calculation_ingredient_raises_error(data_dir: Path) -> None:
    with pytest.raises(DataValidationError, match="unknown_item"):
        lookup_pantry_and_nutrition(
            PantryNutritionInput(
                pantry_path=data_dir / "pantry.json",
                nutrition_db_path=data_dir / "nutrition_db.json",
                ingredients_to_calculate=[
                    IngredientAmount(ingredient_id="unknown_item", quantity=100, unit="g")
                ],
            )
        )


def test_pantry_lookup_timeout(data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import src.tools.pantry_nutrition_tool as mod

    def slow_exec(_tool_input: PantryNutritionInput):
        time.sleep(0.15)
        raise AssertionError("Should have timed out")

    monkeypatch.setattr(mod, "_execute_pantry_nutrition_lookup", slow_exec)
    with pytest.raises(ToolTimeoutError, match="timed out"):
        lookup_pantry_and_nutrition(
            PantryNutritionInput(
                pantry_path=data_dir / "pantry.json",
                nutrition_db_path=data_dir / "nutrition_db.json",
                timeout_seconds=0.03,
            )
        )
