"""Tool 4: Smart Shopping & Budget Optimizer."""

from __future__ import annotations

import math
from dataclasses import dataclass

from src.schemas.meal_plan import ShoppingListItem
from src.schemas.pantry import MacroBreakdown
from src.schemas.shopping import (
    DailyNutritionSummary,
    FlaggedItem,
    OptimizedCartItem,
    ShoppingOptimizerInput,
    ShoppingOptimizerResult,
    StoreCatalog,
    StoreProduct,
)
from src.tools.base import load_and_validate_json, run_with_timeout
from src.tools.pantry_nutrition_tool import sum_macros


@dataclass
class _CandidateMetrics:
    """Computed cost and nutrition-density metrics for a candidate store SKU."""

    product: StoreProduct
    packs_to_buy: int
    total_grams: float
    total_cost: float
    unit_price_per_100g: float
    nutrition_density_score: float
    composite_score: float


def _evaluate_candidate(
    item: ShoppingListItem,
    product: StoreProduct,
    protein_per_100g: float,
    calories_per_100g: float,
) -> _CandidateMetrics:
    packs = math.ceil(item.to_buy_grams / product.pack_grams)
    total_grams = round(packs * product.pack_grams, 2)
    total_cost = round(packs * product.price, 2)
    unit_price_100g = round((product.price / product.pack_grams) * 100.0, 4)

    # Higher protein per dollar and product quality score yield higher nutrition density.
    protein_per_dollar = protein_per_100g / max(unit_price_100g, 0.05)
    calorie_efficiency = min(calories_per_100g, 450.0) / 450.0
    nutrition_density = round(
        (protein_per_dollar * 0.5) + (product.quality_score * 5.0) + calorie_efficiency,
        3,
    )

    # Balance cost efficiency (lower total outlay) against nutrition density.
    composite = round(nutrition_density - (total_cost * 0.35) - (unit_price_100g * 0.4), 4)
    return _CandidateMetrics(
        product=product,
        packs_to_buy=packs,
        total_grams=total_grams,
        total_cost=total_cost,
        unit_price_per_100g=unit_price_100g,
        nutrition_density_score=nutrition_density,
        composite_score=composite,
    )


def _to_cart_item(
    item: ShoppingListItem,
    metrics: _CandidateMetrics,
    reason: str,
) -> OptimizedCartItem:
    return OptimizedCartItem(
        ingredient_id=item.ingredient_id,
        category=item.category,
        sku=metrics.product.sku,
        store=metrics.product.store,
        product_name=metrics.product.product_name,
        required_grams=item.to_buy_grams,
        pack_grams=metrics.product.pack_grams,
        packs_to_buy=metrics.packs_to_buy,
        total_grams=metrics.total_grams,
        unit_price_per_100g=metrics.unit_price_per_100g,
        total_cost=metrics.total_cost,
        nutrition_density_score=metrics.nutrition_density_score,
        selection_reason=reason,
    )


def _build_daily_summary(tool_input: ShoppingOptimizerInput) -> DailyNutritionSummary:
    days = tool_input.meal_plan_result.days
    num_days = len(days)
    total = sum_macros(day.total_macros for day in days)
    avg = MacroBreakdown(
        calories=round(total.calories / num_days, 2),
        protein_g=round(total.protein_g / num_days, 2),
        carbs_g=round(total.carbs_g / num_days, 2),
        fat_g=round(total.fat_g / num_days, 2),
    )
    targets = tool_input.constraints.profile.daily_targets
    target_macros = MacroBreakdown(
        calories=targets.calories,
        protein_g=targets.protein_g,
        carbs_g=targets.carbs_g,
        fat_g=targets.fat_g,
    )
    days_ok = sum(1 for day in days if day.within_target_tolerance)
    return DailyNutritionSummary(
        plan_days=num_days,
        average_daily_macros=avg,
        target_daily_macros=target_macros,
        days_within_tolerance=days_ok,
    )


def _execute_shopping_optimizer(tool_input: ShoppingOptimizerInput) -> ShoppingOptimizerResult:
    catalog = load_and_validate_json(tool_input.store_catalog_path, StoreCatalog)
    blocked_allergens = set(tool_input.constraints.blocked_allergens)
    effective_budget = tool_input.constraints.effective_plan_budget

    products_by_ingredient: dict[str, list[StoreProduct]] = {}
    for product in catalog.products:
        products_by_ingredient.setdefault(product.ingredient_id, []).append(product)

    flagged_items: list[FlaggedItem] = []
    chosen_candidates: list[tuple[ShoppingListItem, list[_CandidateMetrics], _CandidateMetrics]] = []

    for item in tool_input.meal_plan_result.shopping_list:
        raw_options = products_by_ingredient.get(item.ingredient_id, [])
        safe_options: list[StoreProduct] = []

        for product in raw_options:
            conflicts = sorted(blocked_allergens & set(product.allergens))
            if conflicts:
                flagged_items.append(
                    FlaggedItem(
                        ingredient_id=item.ingredient_id,
                        sku=product.sku,
                        store=product.store,
                        flag_type="ALLERGEN_CONFLICT",
                        detail=f"Excluded SKU '{product.sku}' due to allergen(s): {', '.join(conflicts)}.",
                    )
                )
            else:
                safe_options.append(product)

        if not safe_options:
            if not raw_options:
                flagged_items.append(
                    FlaggedItem(
                        ingredient_id=item.ingredient_id,
                        flag_type="UNAVAILABLE",
                        detail=f"No store product found for '{item.ingredient_id}'.",
                    )
                )
            continue

        protein_100g = tool_input.protein_per_100g_by_id.get(item.ingredient_id, 0.0)
        calories_100g = tool_input.calories_per_100g_by_id.get(item.ingredient_id, 100.0)
        evaluated = [
            _evaluate_candidate(item, prod, protein_100g, calories_100g) for prod in safe_options
        ]
        evaluated.sort(key=lambda m: (-m.composite_score, m.total_cost, m.product.sku))
        chosen_candidates.append((item, evaluated, evaluated[0]))

    total_cost = round(sum(selected.total_cost for _, _, selected in chosen_candidates), 2)

    # Budget-recovery downshift: swap to lower-cost safe SKUs when initial cart exceeds budget.
    downshifted_skus: set[str] = set()
    if total_cost > effective_budget:
        swap_options: list[tuple[float, int, _CandidateMetrics]] = []
        for idx, (_, evaluated, current) in enumerate(chosen_candidates):
            cheapest = min(evaluated, key=lambda m: (m.total_cost, m.unit_price_per_100g, m.product.sku))
            savings = round(current.total_cost - cheapest.total_cost, 2)
            if savings > 0:
                swap_options.append((savings, idx, cheapest))

        swap_options.sort(key=lambda entry: (-entry[0], entry[1]))
        for savings, idx, cheapest in swap_options:
            if total_cost <= effective_budget:
                break
            item, evaluated, _ = chosen_candidates[idx]
            chosen_candidates[idx] = (item, evaluated, cheapest)
            downshifted_skus.add(cheapest.product.sku)
            total_cost = round(total_cost - savings, 2)

    cart_items: list[OptimizedCartItem] = []
    for item, _, selected in chosen_candidates:
        reason = (
            "Downshifted to lowest-cost safe option for budget fit"
            if selected.product.sku in downshifted_skus
            else "Best balance of unit price and nutrition density"
        )
        cart_items.append(_to_cart_item(item, selected, reason))

    # Flag remaining over-budget items in descending cost order until deficit is explained.
    if total_cost > effective_budget:
        deficit = round(total_cost - effective_budget, 2)
        running_over = 0.0
        for cart_item in sorted(cart_items, key=lambda c: (-c.total_cost, c.sku)):
            if running_over >= deficit:
                break
            flagged_items.append(
                FlaggedItem(
                    ingredient_id=cart_item.ingredient_id,
                    sku=cart_item.sku,
                    store=cart_item.store,
                    flag_type="OVER_BUDGET",
                    detail=(
                        f"Cart total ${total_cost:.2f} exceeds budget ${effective_budget:.2f} "
                        f"by ${deficit:.2f}; '{cart_item.product_name}' costs ${cart_item.total_cost:.2f}."
                    ),
                )
            )
            running_over += cart_item.total_cost

    budget_remaining = round(effective_budget - total_cost, 2)
    return ShoppingOptimizerResult(
        cart_items=cart_items,
        total_estimated_cost=total_cost,
        effective_budget=effective_budget,
        budget_remaining=budget_remaining,
        is_within_budget=total_cost <= effective_budget,
        flagged_items=flagged_items,
        daily_nutrition_summary=_build_daily_summary(tool_input),
    )


def optimize_shopping_and_budget(tool_input: ShoppingOptimizerInput) -> ShoppingOptimizerResult:
    """Compare store options by unit price, nutrition density, allergens, and budget fit."""
    return run_with_timeout(
        _execute_shopping_optimizer,
        tool_input.timeout_seconds,
        tool_input,
    )
