"""Tool 3: Meal & Grocery List Generator."""

from __future__ import annotations

from collections import defaultdict
from itertools import product

from src.schemas.meal_plan import (
    DailyMealPlan,
    MealGroceryInput,
    MealGroceryResult,
    MealIngredientSpec,
    MealSlot,
    MealTemplate,
    PlannedMeal,
    ShoppingListItem,
)
from src.schemas.pantry import IngredientNutrition, MacroBreakdown
from src.schemas.profile import ProfileConstraintResult
from src.tools.base import AllergenConflictError, DataValidationError, run_with_timeout
from src.tools.pantry_nutrition_tool import calculate_ingredient_macros, sum_macros

DEFAULT_MEAL_TEMPLATES: list[MealTemplate] = [
    MealTemplate(
        template_id="bf_oats_yogurt",
        name="Protein Oats & Greek Yogurt Bowl",
        slot="breakfast",
        diet_tags=["vegetarian", "omnivore", "high_protein"],
        ingredients=[
            MealIngredientSpec(ingredient_id="rolled_oats", grams=70.0),
            MealIngredientSpec(ingredient_id="greek_yogurt", grams=180.0),
            MealIngredientSpec(ingredient_id="blueberries", grams=80.0),
            MealIngredientSpec(ingredient_id="almonds", grams=15.0),
        ],
    ),
    MealTemplate(
        template_id="bf_eggs_oats",
        name="Scrambled Eggs, Spinach & Banana Oats",
        slot="breakfast",
        diet_tags=["vegetarian", "omnivore", "high_protein"],
        ingredients=[
            MealIngredientSpec(ingredient_id="eggs", grams=150.0),
            MealIngredientSpec(ingredient_id="spinach", grams=70.0),
            MealIngredientSpec(ingredient_id="rolled_oats", grams=60.0),
            MealIngredientSpec(ingredient_id="banana", grams=120.0),
            MealIngredientSpec(ingredient_id="olive_oil", grams=8.0),
        ],
    ),
    MealTemplate(
        template_id="bf_peanut_oats",
        name="Peanut Butter Banana Protein Oats",
        slot="breakfast",
        diet_tags=["vegan", "vegetarian", "omnivore"],
        ingredients=[
            MealIngredientSpec(ingredient_id="rolled_oats", grams=75.0),
            MealIngredientSpec(ingredient_id="banana", grams=120.0),
            MealIngredientSpec(ingredient_id="peanut_butter", grams=30.0),
        ],
    ),
    MealTemplate(
        template_id="bf_tofu_scramble",
        name="Spinach Tofu Scramble & Quinoa Bowl",
        slot="breakfast",
        diet_tags=["vegan", "vegetarian", "omnivore", "high_protein"],
        ingredients=[
            MealIngredientSpec(ingredient_id="firm_tofu", grams=200.0),
            MealIngredientSpec(ingredient_id="spinach", grams=80.0),
            MealIngredientSpec(ingredient_id="quinoa", grams=60.0),
            MealIngredientSpec(ingredient_id="olive_oil", grams=10.0),
        ],
    ),
    MealTemplate(
        template_id="ln_chicken_rice",
        name="Grilled Chicken, Brown Rice & Broccoli",
        slot="lunch",
        diet_tags=["omnivore", "high_protein"],
        ingredients=[
            MealIngredientSpec(ingredient_id="chicken_breast", grams=170.0),
            MealIngredientSpec(ingredient_id="brown_rice", grams=75.0),
            MealIngredientSpec(ingredient_id="broccoli", grams=150.0),
            MealIngredientSpec(ingredient_id="olive_oil", grams=10.0),
        ],
    ),
    MealTemplate(
        template_id="ln_chicken_quinoa",
        name="Chicken Quinoa & Spinach Power Bowl",
        slot="lunch",
        diet_tags=["omnivore", "high_protein"],
        ingredients=[
            MealIngredientSpec(ingredient_id="chicken_breast", grams=160.0),
            MealIngredientSpec(ingredient_id="quinoa", grams=75.0),
            MealIngredientSpec(ingredient_id="spinach", grams=90.0),
            MealIngredientSpec(ingredient_id="olive_oil", grams=10.0),
        ],
    ),
    MealTemplate(
        template_id="ln_shrimp_cilantro",
        name="Cilantro Lime Shrimp & Rice Bowl",
        slot="lunch",
        diet_tags=["omnivore", "pescatarian", "high_protein"],
        ingredients=[
            MealIngredientSpec(ingredient_id="shrimp", grams=180.0),
            MealIngredientSpec(ingredient_id="brown_rice", grams=75.0),
            MealIngredientSpec(ingredient_id="cilantro", grams=15.0),
            MealIngredientSpec(ingredient_id="olive_oil", grams=10.0),
        ],
    ),
    MealTemplate(
        template_id="ln_chickpea_tofu",
        name="Chickpea, Tofu & Quinoa Harvest Bowl",
        slot="lunch",
        diet_tags=["vegan", "vegetarian", "omnivore", "high_protein"],
        ingredients=[
            MealIngredientSpec(ingredient_id="firm_tofu", grams=180.0),
            MealIngredientSpec(ingredient_id="chickpeas", grams=120.0),
            MealIngredientSpec(ingredient_id="quinoa", grams=65.0),
            MealIngredientSpec(ingredient_id="broccoli", grams=120.0),
            MealIngredientSpec(ingredient_id="olive_oil", grams=10.0),
        ],
    ),
    MealTemplate(
        template_id="dn_salmon_sweet_potato",
        name="Baked Salmon, Sweet Potato & Broccoli",
        slot="dinner",
        diet_tags=["omnivore", "pescatarian", "high_protein"],
        ingredients=[
            MealIngredientSpec(ingredient_id="salmon_fillet", grams=170.0),
            MealIngredientSpec(ingredient_id="sweet_potato", grams=220.0),
            MealIngredientSpec(ingredient_id="broccoli", grams=150.0),
            MealIngredientSpec(ingredient_id="olive_oil", grams=8.0),
        ],
    ),
    MealTemplate(
        template_id="dn_chicken_sweet_potato",
        name="Herb Chicken, Sweet Potato & Spinach",
        slot="dinner",
        diet_tags=["omnivore", "high_protein"],
        ingredients=[
            MealIngredientSpec(ingredient_id="chicken_breast", grams=180.0),
            MealIngredientSpec(ingredient_id="sweet_potato", grams=230.0),
            MealIngredientSpec(ingredient_id="spinach", grams=100.0),
            MealIngredientSpec(ingredient_id="olive_oil", grams=12.0),
        ],
    ),
    MealTemplate(
        template_id="dn_tofu_rice_broccoli",
        name="Roasted Tofu, Brown Rice & Broccoli",
        slot="dinner",
        diet_tags=["vegan", "vegetarian", "omnivore"],
        ingredients=[
            MealIngredientSpec(ingredient_id="firm_tofu", grams=210.0),
            MealIngredientSpec(ingredient_id="brown_rice", grams=75.0),
            MealIngredientSpec(ingredient_id="broccoli", grams=160.0),
            MealIngredientSpec(ingredient_id="olive_oil", grams=10.0),
        ],
    ),
    MealTemplate(
        template_id="sn_yogurt_whey_berry",
        name="Greek Yogurt, Whey & Blueberry Cup",
        slot="snack",
        diet_tags=["vegetarian", "omnivore", "high_protein"],
        ingredients=[
            MealIngredientSpec(ingredient_id="greek_yogurt", grams=180.0),
            MealIngredientSpec(ingredient_id="whey_protein", grams=25.0),
            MealIngredientSpec(ingredient_id="blueberries", grams=70.0),
            MealIngredientSpec(ingredient_id="almonds", grams=15.0),
        ],
    ),
    MealTemplate(
        template_id="sn_banana_whey_oats",
        name="Banana Whey Protein Shake",
        slot="snack",
        diet_tags=["vegetarian", "omnivore", "high_protein"],
        ingredients=[
            MealIngredientSpec(ingredient_id="whey_protein", grams=30.0),
            MealIngredientSpec(ingredient_id="banana", grams=120.0),
            MealIngredientSpec(ingredient_id="rolled_oats", grams=30.0),
            MealIngredientSpec(ingredient_id="almonds", grams=15.0),
        ],
    ),
    MealTemplate(
        template_id="sn_chickpea_almond",
        name="Roasted Chickpeas, Banana & Almonds",
        slot="snack",
        diet_tags=["vegan", "vegetarian", "omnivore"],
        ingredients=[
            MealIngredientSpec(ingredient_id="chickpeas", grams=140.0),
            MealIngredientSpec(ingredient_id="banana", grams=120.0),
            MealIngredientSpec(ingredient_id="almonds", grams=20.0),
        ],
    ),
]


def _slots_for_meals_per_day(meals_per_day: int) -> list[MealSlot]:
    """Map requested meals per day to ordered meal slots."""
    mapping: dict[int, list[MealSlot]] = {
        1: ["lunch"],
        2: ["breakfast", "dinner"],
        3: ["breakfast", "lunch", "dinner"],
        4: ["breakfast", "lunch", "dinner", "snack"],
        5: ["breakfast", "snack", "lunch", "dinner", "snack"],
        6: ["breakfast", "snack", "lunch", "snack", "dinner", "snack"],
    }
    return mapping[meals_per_day]


def _template_macros(
    template: MealTemplate,
    catalog_by_id: dict[str, IngredientNutrition],
    scale_factor: float = 1.0,
) -> MacroBreakdown:
    breakdowns: list[MacroBreakdown] = []
    for item in template.ingredients:
        entry = catalog_by_id[item.ingredient_id]
        breakdowns.append(calculate_ingredient_macros(entry, item.grams * scale_factor))
    return sum_macros(breakdowns)


def _is_template_allowed(
    template: MealTemplate,
    constraints: ProfileConstraintResult,
    catalog_by_id: dict[str, IngredientNutrition],
) -> bool:
    blocked_allergens = set(constraints.blocked_allergens)
    blocked_ingredients = set(constraints.blocked_ingredients)
    prefs = set(constraints.normalized_preferences)

    for item in template.ingredients:
        if item.ingredient_id in blocked_ingredients:
            return False
        entry = catalog_by_id.get(item.ingredient_id)
        if entry is None:
            return False
        if blocked_allergens & set(entry.allergens):
            return False
        if "vegan" in prefs and "vegan" not in entry.diet_tags:
            return False
        if "vegetarian" in prefs and "vegetarian" not in entry.diet_tags and "vegan" not in entry.diet_tags:
            return False
        if "pescatarian" in prefs and "pescatarian" not in entry.diet_tags and "vegetarian" not in entry.diet_tags and "vegan" not in entry.diet_tags:
            return False

    if "vegan" in prefs and "vegan" not in template.diet_tags:
        return False
    if "vegetarian" in prefs and "vegetarian" not in template.diet_tags and "vegan" not in template.diet_tags:
        return False
    return True


def _score_template(
    template: MealTemplate,
    constraints: ProfileConstraintResult,
    pantry_grams_by_id: dict[str, float],
    catalog_by_id: dict[str, IngredientNutrition],
    preferred_ids: set[str],
    usage_counts: dict[str, int],
) -> float:
    macros = _template_macros(template, catalog_by_id)
    pantry_hits = sum(
        1 for spec in template.ingredients if pantry_grams_by_id.get(spec.ingredient_id, 0.0) > 0
    )
    pantry_ratio = pantry_hits / len(template.ingredients)
    protein_density = (macros.protein_g * 4.0) / max(macros.calories, 1.0)

    pref_bonus = 2.5 if template.template_id in preferred_ids else 0.0
    diet_bonus = 1.0 if set(constraints.normalized_preferences) & set(template.diet_tags) else 0.0
    variety_penalty = usage_counts.get(template.template_id, 0) * 1.5

    return pref_bonus + diet_bonus + (pantry_ratio * 1.5) + (protein_density * 2.0) - variety_penalty


def _scale_day_meals(
    selected_templates: list[MealTemplate],
    constraints: ProfileConstraintResult,
    catalog_by_id: dict[str, IngredientNutrition],
) -> tuple[list[PlannedMeal], MacroBreakdown, bool]:
    """Scale daily meal portions deterministically to hit daily calorie & macro targets."""
    base_macros = sum_macros(
        _template_macros(tmpl, catalog_by_id, 1.0) for tmpl in selected_templates
    )
    targets = constraints.profile.daily_targets

    if base_macros.calories <= 0:
        raise DataValidationError("Selected meals have zero total calories.")

    scale = max(0.65, min(1.65, targets.calories / base_macros.calories))

    planned_meals: list[PlannedMeal] = []
    for tmpl in selected_templates:
        scaled_ingredients = [
            MealIngredientSpec(
                ingredient_id=spec.ingredient_id,
                grams=round(spec.grams * scale, 1),
            )
            for spec in tmpl.ingredients
        ]
        meal_macros = sum_macros(
            calculate_ingredient_macros(catalog_by_id[spec.ingredient_id], spec.grams)
            for spec in scaled_ingredients
        )
        planned_meals.append(
            PlannedMeal(
                template_id=tmpl.template_id,
                name=tmpl.name,
                slot=tmpl.slot,
                scale_factor=round(scale, 3),
                ingredients=scaled_ingredients,
                macros=meal_macros,
            )
        )

    day_totals = sum_macros(meal.macros for meal in planned_meals)
    bounds = constraints.macro_bounds
    within_tolerance = (
        bounds["calories"][0] <= day_totals.calories <= bounds["calories"][1]
        and bounds["protein_g"][0] <= day_totals.protein_g <= bounds["protein_g"][1]
    )
    return planned_meals, day_totals, within_tolerance


def _score_daily_combo(
    combo: tuple[MealTemplate, ...],
    constraints: ProfileConstraintResult,
    pantry_grams: dict[str, float],
    catalog_by_id: dict[str, IngredientNutrition],
    preferred_ids: set[str],
    usage_counts: dict[str, int],
) -> float:
    """Score a full day's meal combination by macro fit, pantry reuse, and variety."""
    _, day_totals, within_tol = _scale_day_meals(list(combo), constraints, catalog_by_id)
    targets = constraints.profile.daily_targets

    cal_err = abs(day_totals.calories - targets.calories) / max(targets.calories, 1.0)
    pro_err = abs(day_totals.protein_g - targets.protein_g) / max(targets.protein_g, 1.0)
    carb_err = abs(day_totals.carbs_g - targets.carbs_g) / max(targets.carbs_g, 1.0)
    fat_err = abs(day_totals.fat_g - targets.fat_g) / max(targets.fat_g, 1.0)
    macro_fit_score = (2.0 if within_tol else 0.0) - (cal_err * 4.0 + pro_err * 4.0 + carb_err + fat_err)

    slot_score = sum(
        _score_template(
            tmpl,
            constraints,
            pantry_grams,
            catalog_by_id,
            preferred_ids,
            usage_counts,
        )
        for tmpl in combo
    ) / len(combo)

    return macro_fit_score + slot_score


def _execute_meal_grocery_generator(tool_input: MealGroceryInput) -> MealGroceryResult:
    constraints = tool_input.constraints
    catalog_by_id = tool_input.pantry_nutrition.catalog_by_id
    pantry_grams = dict(tool_input.pantry_nutrition.pantry_grams_by_id)
    templates = (
        DEFAULT_MEAL_TEMPLATES
        if tool_input.meal_templates is None
        else tool_input.meal_templates
    )
    preferred_ids = set(tool_input.preferred_template_ids or [])

    if not templates:
        raise DataValidationError("Meal templates list cannot be empty.")

    safe_by_slot: dict[MealSlot, list[MealTemplate]] = defaultdict(list)
    for tmpl in templates:
        if _is_template_allowed(tmpl, constraints, catalog_by_id):
            safe_by_slot[tmpl.slot].append(tmpl)

    slots = _slots_for_meals_per_day(constraints.profile.meals_per_day)
    for slot in set(slots):
        if not safe_by_slot.get(slot):
            raise AllergenConflictError(
                f"No safe meal templates available for slot '{slot}' given allergies "
                f"{constraints.blocked_allergens} and preferences {constraints.normalized_preferences}."
            )

    usage_counts: dict[str, int] = defaultdict(int)
    days: list[DailyMealPlan] = []
    total_required_grams: dict[str, float] = defaultdict(float)

    for day_idx in range(1, constraints.profile.plan_days + 1):
        slot_pools = [
            sorted(
                safe_by_slot[slot],
                key=lambda tmpl: (
                    -_score_template(
                        tmpl,
                        constraints,
                        pantry_grams,
                        catalog_by_id,
                        preferred_ids,
                        usage_counts,
                    ),
                    tmpl.template_id,
                ),
            )[:3]
            for slot in slots
        ]
        combos = list(product(*slot_pools))
        best_combo = max(
            combos,
            key=lambda combo: (
                _score_daily_combo(
                    combo,
                    constraints,
                    pantry_grams,
                    catalog_by_id,
                    preferred_ids,
                    usage_counts,
                ),
                tuple(t.template_id for t in combo),
            ),
        )
        for picked in best_combo:
            usage_counts[picked.template_id] += 1

        planned_meals, day_totals, within_tol = _scale_day_meals(
            list(best_combo), constraints, catalog_by_id
        )
        for meal in planned_meals:
            for spec in meal.ingredients:
                total_required_grams[spec.ingredient_id] += spec.grams

        days.append(
            DailyMealPlan(
                day=day_idx,
                meals=planned_meals,
                total_macros=day_totals,
                within_target_tolerance=within_tol,
            )
        )

    total_required_rounded = {k: round(v, 2) for k, v in sorted(total_required_grams.items())}
    pantry_used_grams: dict[str, float] = {}
    shopping_list: list[ShoppingListItem] = []
    categorized: dict[str, list[ShoppingListItem]] = defaultdict(list)

    for ingredient_id, req_grams in total_required_rounded.items():
        on_hand = pantry_grams.get(ingredient_id, 0.0)
        deducted = round(min(req_grams, on_hand), 2)
        if deducted > 0:
            pantry_used_grams[ingredient_id] = deducted
        to_buy = round(max(0.0, req_grams - deducted), 2)
        if to_buy > 0:
            entry = catalog_by_id[ingredient_id]
            item = ShoppingListItem(
                ingredient_id=ingredient_id,
                name=entry.name,
                category=entry.category,
                required_grams=req_grams,
                pantry_deducted_grams=deducted,
                to_buy_grams=to_buy,
            )
            shopping_list.append(item)
            categorized[entry.category].append(item)

    shopping_list.sort(key=lambda x: (x.category, x.name))
    sorted_categorized = {
        cat: sorted(items, key=lambda x: x.name) for cat, items in sorted(categorized.items())
    }

    return MealGroceryResult(
        days=days,
        total_required_grams=total_required_rounded,
        pantry_used_grams=pantry_used_grams,
        shopping_list=shopping_list,
        categorized_shopping_list=sorted_categorized,
    )


def generate_meal_plan_and_grocery_list(tool_input: MealGroceryInput) -> MealGroceryResult:
    """Generate a multi-day meal plan, subtract pantry items, and emit categorized groceries."""
    return run_with_timeout(
        _execute_meal_grocery_generator,
        tool_input.timeout_seconds,
        tool_input,
    )
