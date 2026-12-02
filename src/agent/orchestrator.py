"""Orchestrator for the Personal Nutrition & Smart Shopping Agent."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Literal

from pydantic import BaseModel, ConfigDict

from src.config import AgentSettings, load_settings
from src.schemas.meal_plan import MealGroceryInput, MealGroceryResult
from src.schemas.pantry import PantryNutritionInput, PantryNutritionResult
from src.schemas.profile import ProfileConstraintResult, ProfileToolInput
from src.schemas.shopping import ShoppingOptimizerInput, ShoppingOptimizerResult
from src.tools.base import ToolExecutionError, run_with_timeout
from src.tools.meal_grocery_tool import (
    DEFAULT_MEAL_TEMPLATES,
    generate_meal_plan_and_grocery_list,
)
from src.tools.pantry_nutrition_tool import lookup_pantry_and_nutrition
from src.tools.profile_tool import load_user_profile_constraints
from src.tools.shopping_optimizer_tool import optimize_shopping_and_budget


class AgentRunResult(BaseModel):
    """Complete end-to-end output from all four nutrition and shopping tools."""

    model_config = ConfigDict(extra="forbid")

    constraints: ProfileConstraintResult
    pantry_nutrition: PantryNutritionResult
    meal_plan: MealGroceryResult
    shopping: ShoppingOptimizerResult
    planning_mode: Literal["deterministic", "llm_reranked"] = "deterministic"


class NutritionShoppingAgent:
    """Coordinates profile constraints, pantry lookup, meal planning, and store optimization."""

    def __init__(
        self,
        settings: AgentSettings | None = None,
        llm_reranker: Callable[[str, str], str] | None = None,
    ) -> None:
        self.settings = settings or load_settings()
        self._llm_reranker = llm_reranker

    def _default_gemini_call(self, prompt: str, model_name: str) -> str:
        """Invoke Gemini using the API key loaded from `.env`."""
        import google.generativeai as genai  # type: ignore import-not-found

        genai.configure(api_key=self.settings.gemini_api_key)
        model = genai.GenerativeModel(model_name)
        response = model.generate_content(prompt)
        return str(getattr(response, "text", "") or "")

    def _maybe_rerank_templates(
        self,
        constraints: ProfileConstraintResult,
        pantry_nutrition: PantryNutritionResult,
        timeout_seconds: float,
    ) -> list[str] | None:
        """Optionally ask an LLM to suggest preferred template IDs; falls back cleanly."""
        if not self.settings.gemini_api_key and self._llm_reranker is None:
            return None

        available_summary = [
            {"template_id": t.template_id, "name": t.name, "slot": t.slot, "tags": t.diet_tags}
            for t in DEFAULT_MEAL_TEMPLATES
        ]
        prompt = (
            "Return ONLY a JSON array of template_id strings best matching the user.\n"
            f"Preferences: {constraints.normalized_preferences}\n"
            f"Allergies: {constraints.blocked_allergens}\n"
            f"Pantry keys: {sorted(pantry_nutrition.pantry_grams_by_id.keys())}\n"
            f"Templates: {json.dumps(available_summary)}"
        )

        caller = self._llm_reranker or self._default_gemini_call
        try:
            raw_reply = run_with_timeout(
                caller,
                timeout_seconds,
                prompt,
                self.settings.gemini_model,
            )
            cleaned = raw_reply.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.strip("`").removeprefix("json").strip()
            parsed = json.loads(cleaned)
            if isinstance(parsed, list) and all(isinstance(item, str) for item in parsed):
                known_ids = {t.template_id for t in DEFAULT_MEAL_TEMPLATES}
                valid_ids = [item for item in parsed if item in known_ids]
                return valid_ids or None
        except (ToolExecutionError, ValueError, TypeError, ImportError):
            return None
        return None

    def run(
        self,
        profile_path: Path | None = None,
        pantry_path: Path | None = None,
        nutrition_db_path: Path | None = None,
        store_catalog_path: Path | None = None,
        use_llm: bool = False,
        timeout_seconds: float | None = None,
        profile_data: dict[str, Any] | None = None,
        pantry_data: dict[str, Any] | None = None,
    ) -> AgentRunResult:
        """Execute the 4-stage Personal Nutrition & Smart Shopping pipeline."""
        timeout = timeout_seconds or self.settings.default_timeout_seconds
        data_dir = self.settings.data_dir

        profile_input = (
            ProfileToolInput(profile_data=profile_data, timeout_seconds=timeout)
            if profile_data is not None
            else ProfileToolInput(
                profile_path=profile_path or (data_dir / "profile.json"),
                timeout_seconds=timeout,
            )
        )
        constraints = load_user_profile_constraints(profile_input)

        pantry_input = (
            PantryNutritionInput(
                pantry_data=pantry_data,
                nutrition_db_path=nutrition_db_path or (data_dir / "nutrition_db.json"),
                timeout_seconds=timeout,
            )
            if pantry_data is not None
            else PantryNutritionInput(
                pantry_path=pantry_path or (data_dir / "pantry.json"),
                nutrition_db_path=nutrition_db_path or (data_dir / "nutrition_db.json"),
                timeout_seconds=timeout,
            )
        )
        pantry_nutrition = lookup_pantry_and_nutrition(pantry_input)

        preferred_ids: list[str] | None = None
        planning_mode: Literal["deterministic", "llm_reranked"] = "deterministic"
        if use_llm:
            preferred_ids = self._maybe_rerank_templates(constraints, pantry_nutrition, timeout)
            if preferred_ids:
                planning_mode = "llm_reranked"

        meal_plan = generate_meal_plan_and_grocery_list(
            MealGroceryInput(
                constraints=constraints,
                pantry_nutrition=pantry_nutrition,
                preferred_template_ids=preferred_ids,
                timeout_seconds=timeout,
            )
        )

        protein_map = {
            k: v.protein_per_100g for k, v in pantry_nutrition.catalog_by_id.items()
        }
        calories_map = {
            k: v.calories_per_100g for k, v in pantry_nutrition.catalog_by_id.items()
        }

        shopping = optimize_shopping_and_budget(
            ShoppingOptimizerInput(
                constraints=constraints,
                meal_plan_result=meal_plan,
                store_catalog_path=store_catalog_path or (data_dir / "store_catalog.json"),
                protein_per_100g_by_id=protein_map,
                calories_per_100g_by_id=calories_map,
                timeout_seconds=timeout,
            )
        )

        return AgentRunResult(
            constraints=constraints,
            pantry_nutrition=pantry_nutrition,
            meal_plan=meal_plan,
            shopping=shopping,
            planning_mode=planning_mode,
        )
