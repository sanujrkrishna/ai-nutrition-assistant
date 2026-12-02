import type { AgentRunResult } from "../types/api";

function escapeCsvCell(value: string | number): string {
  const raw = String(value);
  if (raw.includes(",") || raw.includes('"') || raw.includes("\n")) {
    return `"${raw.replace(/"/g, '""')}"`;
  }
  return raw;
}

function triggerDownload(filename: string, content: string, mimeType: string): void {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

export function downloadCartCsv(result: AgentRunResult): void {
  const shoppingById = new Map(
    result.meal_plan.shopping_list.map((item) => [item.ingredient_id, item])
  );

  const headers = [
    "Category",
    "Ingredient",
    "Store",
    "SKU",
    "Product Name",
    "Packs",
    "Pack Grams",
    "Total Grams",
    "Required Grams",
    "Pantry Deducted Grams",
    "Unit Price ($/100g)",
    "Total Cost ($)",
    "Nutrition Density",
    "Selection Reason",
  ];

  const rows = result.shopping.cart_items.map((item) => {
    const reqInfo = shoppingById.get(item.ingredient_id);
    return [
      item.category,
      reqInfo?.name ?? item.ingredient_id,
      item.store,
      item.sku,
      item.product_name,
      item.packs_to_buy,
      item.pack_grams,
      item.total_grams,
      reqInfo?.required_grams ?? item.required_grams,
      reqInfo?.pantry_deducted_grams ?? 0,
      item.unit_price_per_100g.toFixed(2),
      item.total_cost.toFixed(2),
      item.nutrition_density_score.toFixed(2),
      item.selection_reason,
    ]
      .map(escapeCsvCell)
      .join(",");
  });

  const csv = [headers.map(escapeCsvCell).join(","), ...rows].join("\n");
  triggerDownload("smart-shopping-cart.csv", csv, "text/csv;charset=utf-8");
}

export function downloadMealPlanMarkdown(result: AgentRunResult): void {
  const { profile, blocked_allergens, blocked_ingredients } = result.constraints;
  const { shopping, meal_plan } = result;
  const avg = shopping.daily_nutrition_summary.average_daily_macros;
  const tgt = shopping.daily_nutrition_summary.target_daily_macros;

  const lines: string[] = [
    `# Personal Nutrition & Smart Shopping Plan`,
    ``,
    `- **Days Planned:** ${meal_plan.days.length}`,
    `- **Budget:** $${shopping.total_estimated_cost.toFixed(2)} / $${shopping.effective_budget.toFixed(2)} (${shopping.is_within_budget ? "Within budget" : "Over budget"})`,
    `- **Daily Target:** ${tgt.calories.toFixed(0)} kcal | ${tgt.protein_g.toFixed(0)}g P | ${tgt.carbs_g.toFixed(0)}g C | ${tgt.fat_g.toFixed(0)}g F`,
    `- **Average Output:** ${avg.calories.toFixed(0)} kcal | ${avg.protein_g.toFixed(1)}g P | ${avg.carbs_g.toFixed(1)}g C | ${avg.fat_g.toFixed(1)}g F`,
    `- **Blocked Allergens:** ${blocked_allergens.length > 0 ? blocked_allergens.join(", ") : "None"}`,
    `- **Excluded Ingredients:** ${blocked_ingredients.length > 0 ? blocked_ingredients.join(", ") : "None"}`,
    ``,
    `## Daily Meal Plan`,
  ];

  for (const day of meal_plan.days) {
    lines.push(
      ``,
      `### Day ${day.day} (${day.total_macros.calories.toFixed(0)} kcal | P ${day.total_macros.protein_g.toFixed(1)}g | C ${day.total_macros.carbs_g.toFixed(1)}g | F ${day.total_macros.fat_g.toFixed(1)}g)`
    );
    for (const meal of day.meals) {
      const ingSummary = meal.ingredients
        .map((spec) => `${spec.ingredient_id} (${spec.grams}g)`)
        .join(", ");
      lines.push(
        `- **${meal.slot[0].toUpperCase() + meal.slot.slice(1)}:** ${meal.name} — ${meal.macros.calories.toFixed(0)} kcal (${meal.macros.protein_g.toFixed(1)}g P) · ${ingSummary}`
      );
    }
  }

  lines.push(``, `## Pantry Deductions`);
  const pantryEntries = Object.entries(meal_plan.pantry_used_grams);
  if (pantryEntries.length === 0) {
    lines.push(`- None`);
  } else {
    for (const [id, grams] of pantryEntries) {
      lines.push(`- ${id}: -${grams.toFixed(1)}g used from pantry`);
    }
  }

  if (shopping.flagged_items.length > 0) {
    lines.push(``, `## Flagged Items`);
    for (const flag of shopping.flagged_items) {
      lines.push(`- [${flag.flag_type}] ${flag.detail}`);
    }
  }

  lines.push(``, `_Generated for ${profile.name} (${profile.user_id})_`);
  triggerDownload("meal-plan.md", lines.join("\n"), "text/markdown;charset=utf-8");
}
