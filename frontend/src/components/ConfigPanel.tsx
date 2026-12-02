import { useState } from "react";
import type { AvailableIngredientOption, PantryItem, UnitType } from "../types/api";

export interface ConfigFormState {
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
}

interface ConfigPanelProps {
  form: ConfigFormState;
  availableIngredients: AvailableIngredientOption[];
  isLoading: boolean;
  onChange: (next: ConfigFormState) => void;
  onSubmit: () => void;
}

const COMMON_ALLERGENS = ["peanut", "shellfish", "dairy", "egg", "soy", "tree_nut", "fish"];
const DIET_PRESETS = ["high_protein", "omnivore", "vegetarian", "vegan", "pescatarian"];
const UNITS: UnitType[] = ["g", "kg", "ml", "l", "piece"];

export function ConfigPanel({
  form,
  availableIngredients,
  isLoading,
  onChange,
  onSubmit,
}: ConfigPanelProps) {
  const [customAllergy, setCustomAllergy] = useState("");
  const [excludedText, setExcludedText] = useState(form.excluded_ingredients.join(", "));
  const [pantrySearch, setPantrySearch] = useState("");

  const pantryById = new Map(form.pantry_items.map((item) => [item.ingredient_id, item]));

  const toggleInList = (list: string[], value: string): string[] =>
    list.includes(value) ? list.filter((item) => item !== value) : [...list, value];

  const handleAddCustomAllergy = () => {
    const cleaned = customAllergy.trim().toLowerCase();
    if (!cleaned || form.allergies.includes(cleaned)) {
      setCustomAllergy("");
      return;
    }
    onChange({ ...form, allergies: [...form.allergies, cleaned] });
    setCustomAllergy("");
  };

  const handleExcludedBlur = () => {
    const parsed = excludedText
      .split(",")
      .map((s) => s.trim().toLowerCase())
      .filter(Boolean);
    onChange({ ...form, excluded_ingredients: Array.from(new Set(parsed)) });
  };

  const togglePantryItem = (option: AvailableIngredientOption) => {
    const existing = pantryById.get(option.ingredient_id);
    if (existing) {
      onChange({
        ...form,
        pantry_items: form.pantry_items.filter((i) => i.ingredient_id !== option.ingredient_id),
      });
    } else {
      const defaultQty = option.default_unit === "piece" ? 4 : 250;
      onChange({
        ...form,
        pantry_items: [
          ...form.pantry_items,
          { ingredient_id: option.ingredient_id, quantity: defaultQty, unit: option.default_unit },
        ],
      });
    }
  };

  const updatePantryField = (ingredientId: string, quantity: number, unit: UnitType) => {
    onChange({
      ...form,
      pantry_items: form.pantry_items.map((item) =>
        item.ingredient_id === ingredientId ? { ...item, quantity, unit } : item
      ),
    });
  };

  const filteredIngredients = availableIngredients.filter((item) => {
    const q = pantrySearch.trim().toLowerCase();
    if (!q) return true;
    return item.name.toLowerCase().includes(q) || item.category.toLowerCase().includes(q);
  });

  return (
    <aside className="frost-panel border border-border rounded-2xl p-5 shadow-card space-y-6">
      {/* Section 1: Targets & Budget */}
      <div className="space-y-4">
        <div className="border-b border-border pb-3">
          <h2 className="text-base font-bold text-ink">Targets &amp; Budget</h2>
          <p className="text-xs text-muted mt-0.5">
            Set daily macro bounds, plan horizon, and maximum grocery spend.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <label className="block">
            <span className="text-xs font-semibold text-ink">Daily Calories</span>
            <div className="relative mt-1">
              <input
                type="number"
                min={800}
                max={6000}
                step={50}
                value={form.calories}
                onChange={(e) => onChange({ ...form, calories: Number(e.target.value) || 0 })}
                className="w-full rounded-lg border border-border bg-white px-3 py-2 pr-11 text-sm font-medium tabular-nums shadow-sm transition-colors hover:border-emeraldAccent/50 focus:border-emeraldAccent focus:outline-none"
              />
              <span className="pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2 text-xs text-muted">
                kcal
              </span>
            </div>
          </label>

          <label className="block">
            <span className="text-xs font-semibold text-ink">Weekly Budget</span>
            <div className="relative mt-1">
              <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-sm text-muted">
                $
              </span>
              <input
                type="number"
                min={5}
                max={1000}
                step={1}
                value={form.weekly_budget}
                onChange={(e) => onChange({ ...form, weekly_budget: Number(e.target.value) || 0 })}
                className="w-full rounded-lg border border-border bg-white pl-7 pr-3 py-2 text-sm font-medium tabular-nums shadow-sm transition-colors hover:border-emeraldAccent/50 focus:border-emeraldAccent focus:outline-none"
              />
            </div>
          </label>
        </div>

        <div className="grid grid-cols-3 gap-2.5">
          <label className="block">
            <span className="text-xs font-medium text-muted">Protein (g)</span>
            <input
              type="number"
              min={20}
              max={400}
              value={form.protein_g}
              onChange={(e) => onChange({ ...form, protein_g: Number(e.target.value) || 0 })}
              className="mt-1 w-full rounded-lg border border-border bg-white px-2.5 py-1.5 text-sm font-medium tabular-nums shadow-sm hover:border-emeraldAccent/50 focus:border-emeraldAccent focus:outline-none"
            />
          </label>
          <label className="block">
            <span className="text-xs font-medium text-muted">Carbs (g)</span>
            <input
              type="number"
              min={0}
              max={600}
              value={form.carbs_g}
              onChange={(e) => onChange({ ...form, carbs_g: Number(e.target.value) || 0 })}
              className="mt-1 w-full rounded-lg border border-border bg-white px-2.5 py-1.5 text-sm font-medium tabular-nums shadow-sm hover:border-emeraldAccent/50 focus:border-emeraldAccent focus:outline-none"
            />
          </label>
          <label className="block">
            <span className="text-xs font-medium text-muted">Fat (g)</span>
            <input
              type="number"
              min={0}
              max={300}
              value={form.fat_g}
              onChange={(e) => onChange({ ...form, fat_g: Number(e.target.value) || 0 })}
              className="mt-1 w-full rounded-lg border border-border bg-white px-2.5 py-1.5 text-sm font-medium tabular-nums shadow-sm hover:border-emeraldAccent/50 focus:border-emeraldAccent focus:outline-none"
            />
          </label>
        </div>

        {/* Plan Duration 1-7 Days */}
        <div>
          <div className="flex items-center justify-between text-xs mb-1.5">
            <span className="font-semibold text-ink">Plan Duration</span>
            <span className="rounded-md bg-emeraldSoft px-2 py-0.5 font-semibold text-emeraldAccent tabular-nums">
              {form.plan_days} {form.plan_days === 1 ? "day" : "days"}
            </span>
          </div>
          <div className="grid grid-cols-7 gap-1.5 rounded-xl bg-sageTint p-1 border border-border/70">
            {[1, 2, 3, 4, 5, 6, 7].map((day) => {
              const selected = form.plan_days === day;
              return (
                <button
                  key={day}
                  type="button"
                  aria-pressed={selected}
                  onClick={() => onChange({ ...form, plan_days: day })}
                  className={`py-1.5 rounded-lg text-xs font-semibold tabular-nums transition-all ${
                    selected
                      ? "bg-emeraldAccent text-white shadow-sm"
                      : "text-muted hover:text-ink hover:bg-white/70"
                  }`}
                >
                  {day}d
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Section 2: Diet & Exclusions */}
      <div className="space-y-3 border-t border-border pt-4">
        <div>
          <h3 className="text-sm font-bold text-ink">Dietary Preferences &amp; Allergies</h3>
          <p className="text-xs text-muted">
            Selected exclusions are enforced across meals and store SKUs.
          </p>
        </div>

        <div className="space-y-1.5">
          <span className="block text-xs font-medium text-muted">Dietary Style</span>
          <div className="flex flex-wrap gap-1.5">
            {DIET_PRESETS.map((pref) => {
              const active = form.dietary_preferences.includes(pref);
              return (
                <button
                  key={pref}
                  type="button"
                  aria-pressed={active}
                  onClick={() =>
                    onChange({
                      ...form,
                      dietary_preferences: toggleInList(form.dietary_preferences, pref),
                    })
                  }
                  className={`px-2.5 py-1 rounded-full text-xs border transition-all ${
                    active
                      ? "bg-emeraldAccent text-white border-emeraldAccent font-semibold shadow-sm"
                      : "bg-white text-muted border-border hover:border-emeraldAccent/50 hover:text-ink"
                  }`}
                >
                  {pref.replace("_", " ")}
                </button>
              );
            })}
          </div>
        </div>

        <div className="space-y-2">
          <span className="block text-xs font-medium text-muted">Blocked Allergens</span>
          <div className="flex flex-wrap gap-1.5">
            {Array.from(new Set([...COMMON_ALLERGENS, ...form.allergies])).map((allergen) => {
              const active = form.allergies.includes(allergen);
              return (
                <button
                  key={allergen}
                  type="button"
                  aria-pressed={active}
                  onClick={() =>
                    onChange({ ...form, allergies: toggleInList(form.allergies, allergen) })
                  }
                  className={`px-2.5 py-1 rounded-full text-xs border transition-all ${
                    active
                      ? "bg-red-600 text-white border-red-600 font-semibold shadow-sm"
                      : "bg-white text-muted border-border hover:border-red-300 hover:text-ink"
                  }`}
                >
                  {active ? "× " : ""}
                  {allergen.replace("_", " ")}
                </button>
              );
            })}
          </div>

          <div className="flex gap-1.5">
            <input
              type="text"
              placeholder="Add custom allergen (e.g. sesame)"
              value={customAllergy}
              onChange={(e) => setCustomAllergy(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && (e.preventDefault(), handleAddCustomAllergy())}
              className="flex-1 rounded-lg border border-border bg-white px-2.5 py-1.5 text-xs focus:border-emeraldAccent focus:outline-none"
            />
            <button
              type="button"
              onClick={handleAddCustomAllergy}
              className="px-3 py-1.5 rounded-lg border border-border bg-sageTint text-xs font-semibold text-ink hover:bg-emeraldSoft transition-colors"
            >
              Add
            </button>
          </div>
        </div>

        <label className="block">
          <span className="text-xs font-medium text-muted">
            Excluded Ingredients (comma-separated)
          </span>
          <input
            type="text"
            value={excludedText}
            onChange={(e) => setExcludedText(e.target.value)}
            onBlur={handleExcludedBlur}
            placeholder="cilantro, mushrooms"
            className="mt-1 w-full rounded-lg border border-border bg-white px-2.5 py-1.5 text-xs focus:border-emeraldAccent focus:outline-none"
          />
        </label>
      </div>

      {/* Section 3: Pantry Inventory */}
      <div className="space-y-2.5 border-t border-border pt-4">
        <div className="flex items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-bold text-ink">Pantry on Hand</h3>
            <p className="text-xs text-muted tabular-nums">
              {form.pantry_items.length} active items deducted automatically
            </p>
          </div>
          <input
            type="search"
            value={pantrySearch}
            onChange={(e) => setPantrySearch(e.target.value)}
            placeholder="Search..."
            className="w-28 rounded-lg border border-border bg-white px-2.5 py-1 text-xs focus:border-emeraldAccent focus:outline-none"
          />
        </div>

        <div className="max-h-56 overflow-y-auto border border-border rounded-xl divide-y divide-border bg-white/90">
          {filteredIngredients.map((option) => {
            const current = pantryById.get(option.ingredient_id);
            const checked = Boolean(current);
            return (
              <div
                key={option.ingredient_id}
                className={`flex items-center justify-between gap-2 px-3 py-2 text-xs transition-colors ${
                  checked ? "bg-emeraldSoft/45" : "hover:bg-sageTint/50"
                }`}
              >
                <label className="flex items-center gap-2.5 min-w-0 cursor-pointer flex-1">
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => togglePantryItem(option)}
                    className="h-4 w-4 rounded border-border accent-emeraldAccent cursor-pointer"
                  />
                  <span className="truncate font-medium text-ink">{option.name}</span>
                </label>
                {checked && current && (
                  <div className="flex items-center gap-1 shrink-0">
                    <input
                      type="number"
                      min={1}
                      step="any"
                      value={current.quantity}
                      onChange={(e) =>
                        updatePantryField(
                          option.ingredient_id,
                          Math.max(0, Number(e.target.value) || 0),
                          current.unit
                        )
                      }
                      className="w-16 rounded-md border border-border bg-white px-1.5 py-1 text-right font-medium tabular-nums"
                    />
                    <select
                      value={current.unit}
                      onChange={(e) =>
                        updatePantryField(
                          option.ingredient_id,
                          current.quantity,
                          e.target.value as UnitType
                        )
                      }
                      className="rounded-md border border-border bg-white px-1.5 py-1 text-xs font-medium"
                    >
                      {UNITS.map((u) => (
                        <option key={u} value={u}>
                          {u}
                        </option>
                      ))}
                    </select>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      <button
        type="button"
        disabled={isLoading}
        onClick={onSubmit}
        className="w-full rounded-xl bg-emeraldAccent px-4 py-3 text-sm font-semibold text-white shadow-sm hover:bg-emeraldHover active:scale-[0.99] disabled:opacity-60 transition-all flex items-center justify-center gap-2"
      >
        {isLoading && (
          <span
            className="inline-block h-4 w-4 rounded-full border-2 border-white/40 border-t-white animate-spin"
            aria-hidden="true"
          />
        )}
        {isLoading ? "Generating Meal Plan & Cart..." : "Generate Meal Plan & Cart"}
      </button>
    </aside>
  );
}
