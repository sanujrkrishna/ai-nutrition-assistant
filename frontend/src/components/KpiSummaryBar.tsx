import type { AgentRunResult } from "../types/api";

interface KpiSummaryBarProps {
  result: AgentRunResult;
}

function MacroMeter({
  label,
  actual,
  target,
  barColor,
}: {
  label: string;
  actual: number;
  target: number;
  barColor: string;
}) {
  const pct = target > 0 ? Math.min(100, Math.round((actual / target) * 100)) : 0;
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-xs tabular-nums">
        <span className="font-medium text-muted">{label}</span>
        <span className="text-ink font-semibold">
          {actual.toFixed(0)}g{" "}
          <span className="font-normal text-muted">/ {target.toFixed(0)}g</span>
        </span>
      </div>
      <div className="h-1.5 w-full rounded-full bg-sageTint overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-300 ${barColor}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

export function KpiSummaryBar({ result }: KpiSummaryBarProps) {
  const { shopping, constraints } = result;
  const { daily_nutrition_summary: summary } = shopping;
  const avg = summary.average_daily_macros;
  const tgt = summary.target_daily_macros;

  const budgetPct = Math.min(
    100,
    Math.round((shopping.total_estimated_cost / Math.max(shopping.effective_budget, 1)) * 100)
  );

  const allergenFlags = shopping.flagged_items.filter(
    (f) => f.flag_type === "ALLERGEN_CONFLICT"
  ).length;
  const budgetFlags = shopping.flagged_items.filter((f) => f.flag_type === "OVER_BUDGET").length;
  const unavailableFlags = shopping.flagged_items.filter(
    (f) => f.flag_type === "UNAVAILABLE"
  ).length;

  return (
    <section className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {/* Cart Cost vs Budget */}
      <div className="frost-panel border border-border rounded-2xl p-4 shadow-card flex flex-col justify-between">
        <div>
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold text-muted">Cart Cost vs. Budget</span>
            <span
              className={`px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                shopping.is_within_budget
                  ? "bg-emeraldSoft text-emeraldAccent"
                  : "bg-amber-100 text-amber-900"
              }`}
            >
              {shopping.is_within_budget ? "Within budget" : "Over budget"}
            </span>
          </div>

          <div className="mt-2.5 flex items-baseline gap-2 tabular-nums">
            <span className="text-3xl font-bold tracking-tight text-ink">
              ${shopping.total_estimated_cost.toFixed(2)}
            </span>
            <span className="text-sm text-muted">
              / ${shopping.effective_budget.toFixed(2)} {constraints.profile.currency}
            </span>
          </div>
        </div>

        <div className="mt-3 space-y-1.5">
          <div className="h-2 w-full rounded-full bg-sageTint overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-300 ${
                shopping.is_within_budget ? "bg-emeraldAccent" : "bg-amber-500"
              }`}
              style={{ width: `${budgetPct}%` }}
            />
          </div>
          <p className="text-xs text-muted tabular-nums">
            {shopping.budget_remaining >= 0
              ? `$${shopping.budget_remaining.toFixed(2)} remaining · ${shopping.cart_items.length} store SKUs`
              : `$${Math.abs(shopping.budget_remaining).toFixed(2)} above weekly limit`}
          </p>
        </div>
      </div>

      {/* Average Daily Nutrition */}
      <div className="frost-panel border border-border rounded-2xl p-4 shadow-card">
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-semibold text-muted">Avg Daily Nutrition</span>
          <span className="rounded-full bg-sageTint px-2.5 py-0.5 text-xs font-semibold text-ink tabular-nums">
            {summary.days_within_tolerance}/{summary.plan_days} days on target
          </span>
        </div>

        <div className="mt-2 flex items-baseline gap-2 tabular-nums">
          <span className="text-3xl font-bold tracking-tight text-ink">
            {avg.calories.toFixed(0)}
          </span>
          <span className="text-sm text-muted">
            kcal <span className="text-xs">(target {tgt.calories.toFixed(0)})</span>
          </span>
        </div>

        <div className="mt-3 space-y-2">
          <MacroMeter
            label="Protein"
            actual={avg.protein_g}
            target={tgt.protein_g}
            barColor="bg-emeraldAccent"
          />
          <div className="grid grid-cols-2 gap-3">
            <MacroMeter
              label="Carbs"
              actual={avg.carbs_g}
              target={tgt.carbs_g}
              barColor="bg-teal-600"
            />
            <MacroMeter
              label="Fat"
              actual={avg.fat_g}
              target={tgt.fat_g}
              barColor="bg-amber-500"
            />
          </div>
        </div>
      </div>

      {/* Flagged Warnings */}
      <div className="frost-panel border border-border rounded-2xl p-4 shadow-card flex flex-col justify-between">
        <div>
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold text-muted">Safety &amp; Budget Flags</span>
            <span
              className={`px-2.5 py-0.5 rounded-full text-xs font-semibold tabular-nums ${
                shopping.flagged_items.length === 0
                  ? "bg-emeraldSoft text-emeraldAccent"
                  : "bg-red-50 text-red-700 border border-red-200"
              }`}
            >
              {shopping.flagged_items.length} flagged
            </span>
          </div>

          <div className="mt-3 grid grid-cols-2 gap-2 text-xs tabular-nums">
            <div className="rounded-xl bg-red-50/80 border border-red-200 px-3 py-2">
              <div className="text-red-700 font-medium">Allergen blocks</div>
              <div className="text-lg font-bold text-red-800 mt-0.5">{allergenFlags}</div>
            </div>
            <div className="rounded-xl bg-amber-50/80 border border-amber-200 px-3 py-2">
              <div className="text-amber-800 font-medium">Budget flags</div>
              <div className="text-lg font-bold text-amber-900 mt-0.5">{budgetFlags}</div>
            </div>
          </div>

          {unavailableFlags > 0 && (
            <div className="mt-2 rounded-lg bg-slate-100 border border-slate-200 px-2.5 py-1 text-xs text-slate-700 tabular-nums">
              Unavailable SKUs: <strong>{unavailableFlags}</strong>
            </div>
          )}
        </div>

        <p className="mt-3 text-xs text-muted">
          Screened allergens:{" "}
          <span className="font-medium text-ink">
            {constraints.blocked_allergens.length > 0
              ? constraints.blocked_allergens.join(", ")
              : "None"}
          </span>
        </p>
      </div>
    </section>
  );
}
