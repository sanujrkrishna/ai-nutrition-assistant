"""End-to-end workflow tests for NutritionShoppingAgent and CLI."""

from __future__ import annotations

from pathlib import Path

from src.agent.cli import format_report, main
from src.agent.orchestrator import NutritionShoppingAgent
from src.config import load_settings


def test_agent_end_to_end_deterministic(project_root: Path) -> None:
    settings = load_settings(project_root)
    agent = NutritionShoppingAgent(settings=settings)
    result = agent.run(use_llm=False)

    assert result.planning_mode == "deterministic"
    assert result.shopping.is_within_budget is True
    assert result.shopping.daily_nutrition_summary.days_within_tolerance == 3
    assert len(result.shopping.cart_items) > 0

    report = format_report(result)
    assert "Optimized Shopping Cart" in report
    assert "Daily Nutrition Summary" in report


def test_agent_llm_reranker_success_and_invalid_fallback(project_root: Path) -> None:
    settings = load_settings(project_root)

    def mock_llm_valid(_prompt: str, _model: str) -> str:
        return '["bf_oats_yogurt", "ln_chicken_rice", "dn_salmon_sweet_potato"]'

    agent_ok = NutritionShoppingAgent(settings=settings, llm_reranker=mock_llm_valid)
    res_ok = agent_ok.run(use_llm=True)
    assert res_ok.planning_mode == "llm_reranked"

    def mock_llm_broken(_prompt: str, _model: str) -> str:
        return "not-valid-json"

    agent_fallback = NutritionShoppingAgent(settings=settings, llm_reranker=mock_llm_broken)
    res_fallback = agent_fallback.run(use_llm=True)
    assert res_fallback.planning_mode == "deterministic"


def test_cli_returns_zero_on_sample_data(capsys) -> None:
    exit_code = main([])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Personal Nutrition & Smart Shopping Plan" in captured.out


def test_cli_returns_nonzero_on_missing_profile(tmp_path: Path, capsys) -> None:
    exit_code = main(["--profile", str(tmp_path / "missing.json")])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Agent error:" in captured.err
