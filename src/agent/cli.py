"""Command-line entrypoint for the Personal Nutrition & Smart Shopping Agent."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.agent.orchestrator import AgentRunResult, NutritionShoppingAgent
from src.tools.base import ToolExecutionError


def format_report(result: AgentRunResult) -> str:
    """Format the full agent result as a human-readable console report."""
    profile = result.constraints.profile
    lines: list[str] = [
        f"=== Personal Nutrition & Smart Shopping Plan for {profile.name} ({profile.user_id}) ===",
        f"Planning mode: {result.planning_mode}",
        f"Preferences: {', '.join(result.constraints.normalized_preferences) or 'none'}",
        f"Blocked allergens: {', '.join(result.constraints.blocked_allergens) or 'none'}",
        f"Excluded ingredients: {', '.join(result.constraints.blocked_ingredients) or 'none'}",
        f"Budget: ${result.shopping.effective_budget:.2f} {profile.currency}",
        "",
        "--- Multi-Day Meal Plan ---",
    ]

    for day in result.meal_plan.days:
        status = "OK" if day.within_target_tolerance else "OUT_OF_RANGE"
        m = day.total_macros
        lines.append(
            f"Day {day.day} [{status}]: {m.calories:.0f} kcal | "
            f"P {m.protein_g:.1f}g | C {m.carbs_g:.1f}g | F {m.fat_g:.1f}g"
        )
        for meal in day.meals:
            lines.append(
                f"  - {meal.slot.title()}: {meal.name} (x{meal.scale_factor:.2f}) -> "
                f"{meal.macros.calories:.0f} kcal, {meal.macros.protein_g:.1f}g P"
            )

    lines.extend(["", "--- Pantry Deductions ---"])
    if result.meal_plan.pantry_used_grams:
        for ing_id, grams in sorted(result.meal_plan.pantry_used_grams.items()):
            lines.append(f"  - {ing_id}: -{grams:.1f}g used from pantry")
    else:
        lines.append("  (none)")

    lines.extend(["", "--- Optimized Shopping Cart ---"])
    for item in result.shopping.cart_items:
        lines.append(
            f"  - [{item.category}] {item.product_name} ({item.store}, {item.sku}): "
            f"{item.packs_to_buy} pack(s) = {item.total_grams:.0f}g | "
            f"${item.total_cost:.2f} (${item.unit_price_per_100g:.2f}/100g, "
            f"density={item.nutrition_density_score:.2f})"
        )

    lines.append(
        f"Total Cost: ${result.shopping.total_estimated_cost:.2f} / "
        f"${result.shopping.effective_budget:.2f} "
        f"(Remaining: ${result.shopping.budget_remaining:.2f}, "
        f"Within budget: {result.shopping.is_within_budget})"
    )

    if result.shopping.flagged_items:
        lines.extend(["", "--- Flagged Items ---"])
        for flag in result.shopping.flagged_items:
            lines.append(f"  ! [{flag.flag_type}] {flag.detail}")

    summary = result.shopping.daily_nutrition_summary
    avg = summary.average_daily_macros
    tgt = summary.target_daily_macros
    lines.extend(
        [
            "",
            "--- Daily Nutrition Summary ---",
            f"Avg Daily: {avg.calories:.0f} kcal | P {avg.protein_g:.1f}g | "
            f"C {avg.carbs_g:.1f}g | F {avg.fat_g:.1f}g",
            f"Target:    {tgt.calories:.0f} kcal | P {tgt.protein_g:.1f}g | "
            f"C {tgt.carbs_g:.1f}g | F {tgt.fat_g:.1f}g",
            f"Days within tolerance: {summary.days_within_tolerance}/{summary.plan_days}",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description="Run Personal Nutrition & Smart Shopping Agent")
    parser.add_argument("--profile", type=Path, default=None, help="Path to profile.json")
    parser.add_argument("--pantry", type=Path, default=None, help="Path to pantry.json")
    parser.add_argument("--nutrition-db", type=Path, default=None, help="Path to nutrition_db.json")
    parser.add_argument("--catalog", type=Path, default=None, help="Path to store_catalog.json")
    parser.add_argument(
        "--use-llm",
        action="store_true",
        help="Use optional Gemini meal reranker if GEMINI_API_KEY is set in .env",
    )
    args = parser.parse_args(argv)

    agent = NutritionShoppingAgent()
    try:
        result = agent.run(
            profile_path=args.profile,
            pantry_path=args.pantry,
            nutrition_db_path=args.nutrition_db,
            store_catalog_path=args.catalog,
            use_llm=args.use_llm,
        )
    except ToolExecutionError as exc:
        print(f"Agent error: {exc}", file=sys.stderr)
        return 1

    print(format_report(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
