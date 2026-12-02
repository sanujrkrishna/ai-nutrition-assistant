export type UnitType = "g" | "kg" | "ml" | "l" | "piece";
export type FoodCategory =
  | "protein"
  | "grain"
  | "produce"
  | "dairy"
  | "fat"
  | "pantry_staple"
  | "other";
export type MealSlot = "breakfast" | "lunch" | "dinner" | "snack";
export type FlagType = "ALLERGEN_CONFLICT" | "OVER_BUDGET" | "UNAVAILABLE";

export interface MacroTargets {
  calories: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  tolerance_pct: number;
}

export interface UserProfile {
  user_id: string;
  name: string;
  dietary_preferences: string[];
  allergies: string[];
  excluded_ingredients: string[];
  daily_targets: MacroTargets;
  weekly_budget: number;
  currency: string;
  plan_days: number;
  meals_per_day: number;
}

export interface PantryItem {
  ingredient_id: string;
  quantity: number;
  unit: UnitType;
  expires_in_days?: number | null;
}

export interface PantryInventory {
  updated_at?: string | null;
  items: PantryItem[];
}

export interface AvailableIngredientOption {
  ingredient_id: string;
  name: string;
  category: FoodCategory;
  default_unit: UnitType;
  allergens: string[];
}

export interface DefaultsResponse {
  profile: UserProfile;
  pantry: PantryInventory;
  available_ingredients: AvailableIngredientOption[];
}

export interface PlanRequest {
  calories: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  tolerance_pct: number;
  weekly_budget: number;
  plan_days: number;
  meals_per_day: number;
  dietary_preferences: string[];
  allergies: string[];
  excluded_ingredients: string[];
  pantry_items: PantryItem[];
  use_llm: boolean;
}

export interface MacroBreakdown {
  calories: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
}

export interface MealIngredientSpec {
  ingredient_id: string;
  grams: number;
}

export interface PlannedMeal {
  template_id: string;
  name: string;
  slot: MealSlot;
  scale_factor: number;
  ingredients: MealIngredientSpec[];
  macros: MacroBreakdown;
}

export interface DailyMealPlan {
  day: number;
  meals: PlannedMeal[];
  total_macros: MacroBreakdown;
  within_target_tolerance: boolean;
}

export interface ShoppingListItem {
  ingredient_id: string;
  name: string;
  category: FoodCategory;
  required_grams: number;
  pantry_deducted_grams: number;
  to_buy_grams: number;
}

export interface OptimizedCartItem {
  ingredient_id: string;
  category: FoodCategory;
  sku: string;
  store: string;
  product_name: string;
  required_grams: number;
  pack_grams: number;
  packs_to_buy: number;
  total_grams: number;
  unit_price_per_100g: number;
  total_cost: number;
  nutrition_density_score: number;
  selection_reason: string;
}

export interface FlaggedItem {
  ingredient_id: string;
  sku?: string | null;
  store?: string | null;
  flag_type: FlagType;
  detail: string;
}

export interface DailyNutritionSummary {
  plan_days: number;
  average_daily_macros: MacroBreakdown;
  target_daily_macros: MacroBreakdown;
  days_within_tolerance: number;
}

export interface AgentRunResult {
  constraints: {
    profile: UserProfile;
    blocked_allergens: string[];
    blocked_ingredients: string[];
    normalized_preferences: string[];
    effective_plan_budget: number;
    macro_bounds: Record<string, [number, number]>;
  };
  pantry_nutrition: {
    catalog_by_id: Record<string, { ingredient_id: string; name: string; category: FoodCategory }>;
    pantry_items: PantryItem[];
    pantry_grams_by_id: Record<string, number>;
    calculated_macros: MacroBreakdown;
    ingredient_macros: Record<string, MacroBreakdown>;
  };
  meal_plan: {
    days: DailyMealPlan[];
    total_required_grams: Record<string, number>;
    pantry_used_grams: Record<string, number>;
    shopping_list: ShoppingListItem[];
    categorized_shopping_list: Record<string, ShoppingListItem[]>;
  };
  shopping: {
    cart_items: OptimizedCartItem[];
    total_estimated_cost: number;
    effective_budget: number;
    budget_remaining: number;
    is_within_budget: boolean;
    flagged_items: FlaggedItem[];
    daily_nutrition_summary: DailyNutritionSummary;
  };
  planning_mode: "deterministic" | "llm_reranked";
}
