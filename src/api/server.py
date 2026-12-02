"""FastAPI server exposing the Personal Nutrition & Smart Shopping Agent."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

from src.agent.orchestrator import AgentRunResult, NutritionShoppingAgent
from src.config import AgentSettings, load_settings
from src.schemas.pantry import (
    FoodCategory,
    NutritionDatabase,
    PantryInventory,
    PantryItem,
    UnitType,
)
from src.schemas.profile import UserProfile
from src.tools.base import (
    AllergenConflictError,
    DataValidationError,
    ToolExecutionError,
    ToolTimeoutError,
    load_and_validate_json,
)


class AvailableIngredientOption(BaseModel):
    """Catalog metadata for UI pantry toggles."""

    model_config = ConfigDict(extra="forbid")

    ingredient_id: str
    name: str
    category: FoodCategory
    default_unit: UnitType
    allergens: list[str]


class DefaultsResponse(BaseModel):
    """Initial profile, pantry, and catalog options returned by GET /api/defaults."""

    model_config = ConfigDict(extra="forbid")

    profile: UserProfile
    pantry: PantryInventory
    available_ingredients: list[AvailableIngredientOption]


class PlanRequest(BaseModel):
    """Validated request body for POST /api/plan."""

    model_config = ConfigDict(extra="forbid")

    calories: float = Field(..., gt=0)
    protein_g: float = Field(..., gt=0)
    carbs_g: float = Field(..., ge=0)
    fat_g: float = Field(..., ge=0)
    tolerance_pct: float = Field(0.12, gt=0, le=0.5)
    weekly_budget: float = Field(..., gt=0)
    plan_days: int = Field(..., ge=1, le=7)
    meals_per_day: int = Field(4, ge=1, le=6)
    dietary_preferences: list[str] = Field(default_factory=lambda: ["high_protein", "omnivore"])
    allergies: list[str] = Field(default_factory=list)
    excluded_ingredients: list[str] = Field(default_factory=list)
    pantry_items: list[PantryItem] = Field(default_factory=list)
    use_llm: bool = False


def create_app(settings: AgentSettings | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    active_settings = settings or load_settings()
    agent = NutritionShoppingAgent(settings=active_settings)

    app = FastAPI(
        title="AI Nutrition & Smart Shopping Assistant API",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/")
    def root() -> dict[str, str]:
        return {
            "status": "ok",
            "service": "AI Nutrition & Smart Shopping Assistant API",
            "docs": "/docs",
        }

    @app.get("/api/defaults", response_model=DefaultsResponse)
    def get_defaults() -> DefaultsResponse:
        data_dir = active_settings.data_dir
        try:
            profile = load_and_validate_json(data_dir / "profile.json", UserProfile)
            pantry = load_and_validate_json(data_dir / "pantry.json", PantryInventory)
            nutrition_db = load_and_validate_json(
                data_dir / "nutrition_db.json", NutritionDatabase
            )
        except DataValidationError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

        options: list[AvailableIngredientOption] = []
        for entry in nutrition_db.ingredients:
            default_unit: UnitType = "ml" if entry.grams_per_ml and entry.category == "fat" else "g"
            if entry.ingredient_id in ("eggs", "banana"):
                default_unit = "piece"
            options.append(
                AvailableIngredientOption(
                    ingredient_id=entry.ingredient_id,
                    name=entry.name,
                    category=entry.category,
                    default_unit=default_unit,
                    allergens=entry.allergens,
                )
            )
        options.sort(key=lambda item: (item.category, item.name))

        return DefaultsResponse(
            profile=profile,
            pantry=pantry,
            available_ingredients=options,
        )

    @app.post("/api/plan", response_model=AgentRunResult)
    def generate_plan(request: PlanRequest) -> AgentRunResult:
        data_dir = active_settings.data_dir
        try:
            base_profile = load_and_validate_json(data_dir / "profile.json", UserProfile)
        except DataValidationError:
            base_profile = None

        profile_payload: dict[str, Any] = {
            "user_id": base_profile.user_id if base_profile else "user_001",
            "name": base_profile.name if base_profile else "User",
            "currency": base_profile.currency if base_profile else "USD",
            "dietary_preferences": request.dietary_preferences,
            "allergies": request.allergies,
            "excluded_ingredients": request.excluded_ingredients,
            "daily_targets": {
                "calories": request.calories,
                "protein_g": request.protein_g,
                "carbs_g": request.carbs_g,
                "fat_g": request.fat_g,
                "tolerance_pct": request.tolerance_pct,
            },
            "weekly_budget": request.weekly_budget,
            "plan_days": request.plan_days,
            "meals_per_day": request.meals_per_day,
        }

        pantry_payload: dict[str, Any] = {
            "items": [
                item.model_dump() for item in request.pantry_items if item.quantity > 0
            ]
        }

        try:
            return agent.run(
                profile_data=profile_payload,
                pantry_data=pantry_payload,
                use_llm=request.use_llm,
            )
        except (DataValidationError, AllergenConflictError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except ToolTimeoutError as exc:
            raise HTTPException(status_code=504, detail=str(exc)) from exc
        except ToolExecutionError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    runtime_settings = load_settings()
    uvicorn.run("src.api.server:app", host="0.0.0.0", port=runtime_settings.port)
