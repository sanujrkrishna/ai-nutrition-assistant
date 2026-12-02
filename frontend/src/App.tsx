import { useEffect, useState } from "react";
import { API_BASE_URL, fetchDefaults, generatePlan } from "./api/client";
import { ConfigPanel, type ConfigFormState } from "./components/ConfigPanel";
import { KpiSummaryBar } from "./components/KpiSummaryBar";
import { MealPlanTabs } from "./components/MealPlanTabs";
import { ShoppingCartTable } from "./components/ShoppingCartTable";
import type { AgentRunResult, AvailableIngredientOption } from "./types/api";
import { downloadCartCsv, downloadMealPlanMarkdown } from "./utils/exporters";

type ActiveTab = "meals" | "cart";

export default function App() {
  const [form, setForm] = useState<ConfigFormState | null>(null);
  const [availableIngredients, setAvailableIngredients] = useState<AvailableIngredientOption[]>([]);
  const [result, setResult] = useState<AgentRunResult | null>(null);
  const [activeTab, setActiveTab] = useState<ActiveTab>("meals");
  const [isInitializing, setIsInitializing] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const runGeneration = async (state: ConfigFormState) => {
    setIsGenerating(true);
    setErrorMessage(null);
    try {
      const nextResult = await generatePlan({
        calories: state.calories,
        protein_g: state.protein_g,
        carbs_g: state.carbs_g,
        fat_g: state.fat_g,
        tolerance_pct: state.tolerance_pct,
        weekly_budget: state.weekly_budget,
        plan_days: state.plan_days,
        meals_per_day: state.meals_per_day,
        dietary_preferences: state.dietary_preferences,
        allergies: state.allergies,
        excluded_ingredients: state.excluded_ingredients,
        pantry_items: state.pantry_items,
        use_llm: false,
      });
      setResult(nextResult);
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to generate meal plan.");
    } finally {
      setIsGenerating(false);
    }
  };

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const defaults = await fetchDefaults();
        if (!active) return;
        const initialState: ConfigFormState = {
          calories: defaults.profile.daily_targets.calories,
          protein_g: defaults.profile.daily_targets.protein_g,
          carbs_g: defaults.profile.daily_targets.carbs_g,
          fat_g: defaults.profile.daily_targets.fat_g,
          tolerance_pct: defaults.profile.daily_targets.tolerance_pct,
          weekly_budget: defaults.profile.weekly_budget,
          plan_days: Math.min(7, Math.max(1, defaults.profile.plan_days)),
          meals_per_day: defaults.profile.meals_per_day,
          dietary_preferences: defaults.profile.dietary_preferences,
          allergies: defaults.profile.allergies,
          excluded_ingredients: defaults.profile.excluded_ingredients,
          pantry_items: defaults.pantry.items,
        };
        setForm(initialState);
        setAvailableIngredients(defaults.available_ingredients);
        await runGeneration(initialState);
      } catch (err) {
        if (!active) return;
        setErrorMessage(
          err instanceof Error
            ? err.message
            : `Could not connect to FastAPI server at ${API_BASE_URL}.`
        );
      } finally {
        if (active) setIsInitializing(false);
      }
    })();

    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="min-h-screen text-ink">
      {/* Editorial Culinary Hero Header */}
      <header className="px-4 sm:px-6 pt-5">
        <div className="max-w-7xl mx-auto hero-banner-bg border border-border rounded-2xl shadow-raised px-6 py-6 sm:px-8 sm:py-7 flex flex-wrap items-center justify-between gap-5">
          <div className="max-w-xl">
            <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-tight text-ink">
              Personal Nutrition &amp; Smart Shopping
            </h1>
            <p className="text-sm text-muted mt-1.5 leading-relaxed">
              Plan balanced multi-day meals, subtract ingredients already in your pantry, screen
              allergens, and compare unit prices across local grocers.
            </p>
            {form && (
              <div className="mt-3 flex flex-wrap items-center gap-2 text-xs font-semibold tabular-nums">
                <span className="rounded-full bg-white/90 border border-border px-3 py-1 text-ink">
                  {form.plan_days}-day plan
                </span>
                <span className="rounded-full bg-white/90 border border-border px-3 py-1 text-ink">
                  {form.calories.toLocaleString()} kcal target
                </span>
                <span className="rounded-full bg-emeraldSoft border border-emeraldAccent/25 px-3 py-1 text-emeraldAccent">
                  ${form.weekly_budget.toFixed(0)} weekly budget
                </span>
              </div>
            )}
          </div>

          {result && (
            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={() => downloadCartCsv(result)}
                className="px-4 py-2 rounded-xl border border-border bg-white/95 text-xs font-semibold text-ink shadow-sm hover:bg-emeraldSoft hover:border-emeraldAccent/40 transition-all"
              >
                Export Cart CSV
              </button>
              <button
                type="button"
                onClick={() => downloadMealPlanMarkdown(result)}
                className="px-4 py-2 rounded-xl border border-border bg-white/95 text-xs font-semibold text-ink shadow-sm hover:bg-emeraldSoft hover:border-emeraldAccent/40 transition-all"
              >
                Export Meal Plan MD
              </button>
            </div>
          )}
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-6">
        {errorMessage && (
          <div className="mb-5 rounded-2xl border border-red-300 bg-red-50/95 px-4 py-3 text-sm text-red-900 shadow-sm">
            <strong className="font-semibold">Unable to complete request:</strong> {errorMessage}
          </div>
        )}

        {isInitializing && !form ? (
          <div className="frost-panel border border-border rounded-2xl p-10 text-center text-sm text-muted shadow-card">
            Loading default profile and pantry from FastAPI backend...
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            <div className="lg:col-span-4 lg:sticky lg:top-6">
              {form && (
                <ConfigPanel
                  form={form}
                  availableIngredients={availableIngredients}
                  isLoading={isGenerating}
                  onChange={setForm}
                  onSubmit={() => form && runGeneration(form)}
                />
              )}
            </div>

            <div className="lg:col-span-8 space-y-5">
              {result ? (
                <>
                  <KpiSummaryBar result={result} />

                  <div className="inline-flex items-center gap-1.5 rounded-xl bg-white/90 border border-border p-1 shadow-sm">
                    <button
                      type="button"
                      onClick={() => setActiveTab("meals")}
                      className={`px-4 py-2 rounded-lg text-sm font-semibold transition-all ${
                        activeTab === "meals"
                          ? "bg-emeraldAccent text-white shadow-sm"
                          : "text-muted hover:text-ink hover:bg-sageTint/70"
                      }`}
                    >
                      Daily Meal Plan ({result.meal_plan.days.length}d)
                    </button>
                    <button
                      type="button"
                      onClick={() => setActiveTab("cart")}
                      className={`px-4 py-2 rounded-lg text-sm font-semibold transition-all ${
                        activeTab === "cart"
                          ? "bg-emeraldAccent text-white shadow-sm"
                          : "text-muted hover:text-ink hover:bg-sageTint/70"
                      }`}
                    >
                      Shopping Cart ({result.shopping.cart_items.length} SKUs)
                    </button>
                  </div>

                  {activeTab === "meals" ? (
                    <MealPlanTabs
                      days={result.meal_plan.days}
                      ingredientNames={result.pantry_nutrition.catalog_by_id}
                    />
                  ) : (
                    <ShoppingCartTable result={result} />
                  )}
                </>
              ) : (
                <div className="frost-panel border border-border rounded-2xl p-10 text-center text-sm text-muted shadow-card">
                  Configure your targets and click{" "}
                  <strong className="text-ink">Generate Meal Plan &amp; Cart</strong> to run the
                  agent.
                </div>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
