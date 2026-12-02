import { useEffect, useState } from "react";
import type { DailyMealPlan, MealSlot } from "../types/api";

interface MealPlanTabsProps {
  days: DailyMealPlan[];
  ingredientNames: Record<string, { name: string }>;
}

const SLOT_BADGE_STYLES: Record<MealSlot, string> = {
  breakfast: "bg-amber-50 text-amber-800 border-amber-200",
  lunch: "bg-emeraldSoft text-emeraldAccent border-emeraldAccent/25",
  dinner: "bg-teal-50 text-teal-800 border-teal-200",
  snack: "bg-slate-100 text-slate-700 border-slate-200",
};

export function MealPlanTabs({ days, ingredientNames }: MealPlanTabsProps) {
  const [selectedDay, setSelectedDay] = useState<number>(days[0]?.day ?? 1);

  useEffect(() => {
    if (!days.some((d) => d.day === selectedDay)) {
      setSelectedDay(days[0]?.day ?? 1);
    }
  }, [days, selectedDay]);

  const activeDay = days.find((d) => d.day === selectedDay) ?? days[0];
  if (!activeDay) {
    return null;
  }

  return (
    <section className="frost-panel border border-border rounded-2xl shadow-card overflow-hidden">
      <div className="border-b border-border px-5 pt-4 pb-3.5 flex flex-wrap items-center justify-between gap-3 bg-white/75">
        <div>
          <h3 className="text-base font-bold text-ink">Daily Meal Plan</h3>
          <p className="text-xs text-muted">
            Portion-scaled meals filtered against your allergies and exclusions.
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Meal plan days">
          {days.map((day) => {
            const isActive = day.day === activeDay.day;
            return (
              <button
                key={day.day}
                type="button"
                role="tab"
                aria-selected={isActive}
                onClick={() => setSelectedDay(day.day)}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold tabular-nums border transition-all ${
                  isActive
                    ? "bg-emeraldAccent text-white border-emeraldAccent shadow-sm"
                    : "bg-white text-ink border-border hover:bg-emeraldSoft/60"
                }`}
              >
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    day.within_target_tolerance
                      ? isActive
                        ? "bg-emerald-200"
                        : "bg-emeraldAccent"
                      : "bg-amber-400"
                  }`}
                />
                Day {day.day}
              </button>
            );
          })}
        </div>
      </div>

      {/* Selected Day Macro Summary Bar */}
      <div className="px-5 py-3 bg-sageTint/75 border-b border-border flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex flex-wrap items-center gap-4 tabular-nums">
          <span className="font-bold text-ink text-sm">
            Day {activeDay.day}: {activeDay.total_macros.calories.toFixed(0)} kcal
          </span>
          <span className="text-muted">
            Protein <strong className="text-ink">{activeDay.total_macros.protein_g.toFixed(1)}g</strong>
          </span>
          <span className="text-muted">
            Carbs <strong className="text-ink">{activeDay.total_macros.carbs_g.toFixed(1)}g</strong>
          </span>
          <span className="text-muted">
            Fat <strong className="text-ink">{activeDay.total_macros.fat_g.toFixed(1)}g</strong>
          </span>
        </div>
        <span
          className={`px-2.5 py-0.5 rounded-full font-semibold ${
            activeDay.within_target_tolerance
              ? "bg-emeraldSoft text-emeraldAccent"
              : "bg-amber-100 text-amber-900"
          }`}
        >
          {activeDay.within_target_tolerance ? "Within target tolerance" : "Outside target tolerance"}
        </span>
      </div>

      <div className="divide-y divide-border bg-white/85">
        {activeDay.meals.map((meal, index) => (
          <div
            key={`${meal.template_id}-${index}`}
            className="p-4 sm:px-5 flex flex-col gap-2.5 hover:bg-sageTint/30 transition-colors"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className={`px-2.5 py-0.5 rounded-md border text-xs font-semibold capitalize ${
                    SLOT_BADGE_STYLES[meal.slot]
                  }`}
                >
                  {meal.slot}
                </span>
                <h4 className="text-sm font-bold text-ink">{meal.name}</h4>
                <span className="text-xs text-muted tabular-nums">
                  portion ×{meal.scale_factor.toFixed(2)}
                </span>
              </div>
              <div className="text-xs text-muted tabular-nums flex items-center gap-3 bg-sageTint/70 px-2.5 py-1 rounded-lg">
                <span className="font-bold text-ink">{meal.macros.calories.toFixed(0)} kcal</span>
                <span>P {meal.macros.protein_g.toFixed(1)}g</span>
                <span>C {meal.macros.carbs_g.toFixed(1)}g</span>
                <span>F {meal.macros.fat_g.toFixed(1)}g</span>
              </div>
            </div>

            <div className="flex flex-wrap gap-1.5">
              {meal.ingredients.map((spec) => (
                <span
                  key={spec.ingredient_id}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-white px-2.5 py-1 text-xs text-muted border border-border shadow-2xs tabular-nums"
                >
                  <span className="font-medium text-ink">
                    {ingredientNames[spec.ingredient_id]?.name ?? spec.ingredient_id}
                  </span>
                  <span className="text-emeraldAccent font-semibold">{spec.grams.toFixed(0)}g</span>
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
