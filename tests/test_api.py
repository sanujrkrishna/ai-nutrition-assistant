"""API tests for the FastAPI backend serving the nutrition & shopping agent."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from src.api.server import create_app
from src.config import load_settings


def _make_client(project_root: Path) -> TestClient:
    settings = load_settings(project_root)
    return TestClient(create_app(settings=settings))


def test_get_defaults_returns_profile_pantry_and_catalog(project_root: Path) -> None:
    client = _make_client(project_root)
    response = client.get("/api/defaults")
    assert response.status_code == 200
    payload = response.json()
    assert payload["profile"]["user_id"] == "user_001"
    assert len(payload["pantry"]["items"]) >= 1
    assert any(
        item["ingredient_id"] == "chicken_breast"
        for item in payload["available_ingredients"]
    )


def test_post_plan_returns_structured_agent_result(project_root: Path) -> None:
    client = _make_client(project_root)
    defaults = client.get("/api/defaults").json()
    profile = defaults["profile"]

    response = client.post(
        "/api/plan",
        json={
            "calories": profile["daily_targets"]["calories"],
            "protein_g": profile["daily_targets"]["protein_g"],
            "carbs_g": profile["daily_targets"]["carbs_g"],
            "fat_g": profile["daily_targets"]["fat_g"],
            "tolerance_pct": profile["daily_targets"]["tolerance_pct"],
            "weekly_budget": profile["weekly_budget"],
            "plan_days": 3,
            "meals_per_day": 4,
            "dietary_preferences": profile["dietary_preferences"],
            "allergies": profile["allergies"],
            "excluded_ingredients": profile["excluded_ingredients"],
            "pantry_items": defaults["pantry"]["items"],
        },
    )
    assert response.status_code == 200
    result = response.json()
    assert result["planning_mode"] == "deterministic"
    assert len(result["meal_plan"]["days"]) == 3
    assert result["shopping"]["is_within_budget"] is True
    assert result["shopping"]["daily_nutrition_summary"]["days_within_tolerance"] == 3


def test_post_plan_validates_days_range_and_budget(project_root: Path) -> None:
    client = _make_client(project_root)
    bad_days = client.post(
        "/api/plan",
        json={
            "calories": 2100,
            "protein_g": 150,
            "carbs_g": 210,
            "fat_g": 70,
            "weekly_budget": 65,
            "plan_days": 8,
            "pantry_items": [],
        },
    )
    assert bad_days.status_code == 422

    bad_budget = client.post(
        "/api/plan",
        json={
            "calories": 2100,
            "protein_g": 150,
            "carbs_g": 210,
            "fat_g": 70,
            "weekly_budget": -10,
            "plan_days": 3,
            "pantry_items": [],
        },
    )
    assert bad_budget.status_code == 422


def test_post_plan_returns_400_on_impossible_allergen_constraints(project_root: Path) -> None:
    client = _make_client(project_root)
    response = client.post(
        "/api/plan",
        json={
            "calories": 1900,
            "protein_g": 90,
            "carbs_g": 220,
            "fat_g": 60,
            "weekly_budget": 70,
            "plan_days": 2,
            "dietary_preferences": ["vegan"],
            "allergies": ["soy", "tree_nut", "peanut"],
            "pantry_items": [],
        },
    )
    assert response.status_code == 400
    assert "No safe meal templates" in response.json()["detail"]


def test_cors_allows_vite_localhost_origin(project_root: Path) -> None:
    client = _make_client(project_root)
    response = client.options(
        "/api/plan",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_reads_allowed_origins_and_port_from_env(
    project_root: Path, monkeypatch
) -> None:
    monkeypatch.setenv(
        "ALLOWED_ORIGINS",
        "https://nutrition.example.com/, https://preview.example.com",
    )
    monkeypatch.setenv("PORT", "9001")

    settings = load_settings(project_root)
    assert settings.allowed_origins == [
        "https://nutrition.example.com",
        "https://preview.example.com",
    ]
    assert settings.port == 9001

    client = TestClient(create_app(settings=settings))
    allowed_resp = client.options(
        "/api/plan",
        headers={
            "Origin": "https://nutrition.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert allowed_resp.status_code == 200
    assert (
        allowed_resp.headers.get("access-control-allow-origin")
        == "https://nutrition.example.com"
    )

    blocked_resp = client.options(
        "/api/plan",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert blocked_resp.headers.get("access-control-allow-origin") is None
