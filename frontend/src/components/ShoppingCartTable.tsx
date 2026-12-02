import type { AgentRunResult, OptimizedCartItem } from "../types/api";

interface ShoppingCartTableProps {
  result: AgentRunResult;
}

export function ShoppingCartTable({ result }: ShoppingCartTableProps) {
  const { shopping, meal_plan } = result;
  const shoppingById = new Map(
    meal_plan.shopping_list.map((item) => [item.ingredient_id, item])
  );

  const grouped = new Map<string, OptimizedCartItem[]>();
  for (const item of shopping.cart_items) {
    const existing = grouped.get(item.category) ?? [];
    existing.push(item);
    grouped.set(item.category, existing);
  }
  const categories = Array.from(grouped.keys()).sort();

  const pantryEntries = Object.entries(meal_plan.pantry_used_grams).sort(([a], [b]) =>
    a.localeCompare(b)
  );

  return (
    <div className="space-y-4">
      <section className="frost-panel border border-border rounded-2xl shadow-card overflow-hidden">
        <div className="px-5 py-4 border-b border-border flex flex-wrap items-center justify-between gap-2 bg-white/75">
          <div>
            <h3 className="text-base font-bold text-ink">Categorized Shopping Cart</h3>
            <p className="text-xs text-muted">
              Store products matched by unit price, nutrition density, and budget fit after pantry
              deductions.
            </p>
          </div>
          <span className="rounded-lg bg-emeraldSoft px-3 py-1 text-sm font-bold text-emeraldAccent tabular-nums">
            Total: ${shopping.total_estimated_cost.toFixed(2)}
          </span>
        </div>

        <div className="overflow-x-auto bg-white/90">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-sageTint/80 border-b border-border text-ink font-semibold">
                <th className="py-3 px-4">Category</th>
                <th className="py-3 px-4">Store Product</th>
                <th className="py-3 px-4 text-right">Need / Pantry</th>
                <th className="py-3 px-4 text-right">Cart Qty</th>
                <th className="py-3 px-4 text-right">Unit Price</th>
                <th className="py-3 px-4 text-right">Cost</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {categories.flatMap((category) =>
                (grouped.get(category) ?? []).map((item) => {
                  const req = shoppingById.get(item.ingredient_id);
                  const deducted = req?.pantry_deducted_grams ?? 0;
                  return (
                    <tr key={item.sku} className="hover:bg-sageTint/40 transition-colors">
                      <td className="py-3 px-4">
                        <span className="inline-block rounded-md bg-sageTint px-2 py-0.5 capitalize font-semibold text-ink">
                          {item.category}
                        </span>
                      </td>
                      <td className="py-3 px-4">
                        <div className="font-semibold text-ink text-sm">{item.product_name}</div>
                        <div className="text-muted mt-0.5">
                          <span className="font-medium text-ink">{item.store}</span> · {item.sku} ·{" "}
                          {item.selection_reason}
                        </div>
                      </td>
                      <td className="py-3 px-4 text-right tabular-nums">
                        <div className="font-medium text-ink">
                          {item.required_grams.toFixed(0)}g to buy
                        </div>
                        {deducted > 0 && (
                          <div className="text-emeraldAccent font-medium">
                            -{deducted.toFixed(0)}g pantry
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-4 text-right tabular-nums">
                        <div className="text-ink font-semibold">
                          {item.packs_to_buy} × {item.pack_grams.toFixed(0)}g
                        </div>
                        <div className="text-muted">{item.total_grams.toFixed(0)}g total</div>
                      </td>
                      <td className="py-3 px-4 text-right tabular-nums text-muted">
                        ${item.unit_price_per_100g.toFixed(2)}/100g
                      </td>
                      <td className="py-3 px-4 text-right tabular-nums font-bold text-ink text-sm">
                        ${item.total_cost.toFixed(2)}
                      </td>
                    </tr>
                  );
                })
              )}
              {shopping.cart_items.length === 0 && (
                <tr>
                  <td colSpan={6} className="py-8 px-4 text-center text-muted text-sm">
                    No store purchases required — your pantry covers the entire meal plan.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Pantry Deductions + Flagged Warnings */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <section className="frost-panel border border-border rounded-2xl p-4 shadow-card">
          <h4 className="text-sm font-bold text-ink mb-2.5">Pantry Stock Consumed</h4>
          {pantryEntries.length === 0 ? (
            <p className="text-xs text-muted">No active pantry items were deducted.</p>
          ) : (
            <ul className="space-y-1.5 text-xs">
              {pantryEntries.map(([ingId, grams]) => (
                <li
                  key={ingId}
                  className="flex items-center justify-between py-1.5 border-b border-border/60 last:border-b-0"
                >
                  <span className="text-ink font-medium">
                    {result.pantry_nutrition.catalog_by_id[ingId]?.name ?? ingId}
                  </span>
                  <span className="rounded-md bg-emeraldSoft px-2 py-0.5 text-emeraldAccent font-semibold tabular-nums">
                    -{grams.toFixed(1)}g
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="frost-panel border border-border rounded-2xl p-4 shadow-card">
          <h4 className="text-sm font-bold text-ink mb-2.5">Excluded &amp; Flagged Items</h4>
          {shopping.flagged_items.length === 0 ? (
            <p className="text-xs text-muted">
              No allergen conflicts, unavailable ingredients, or budget overruns detected.
            </p>
          ) : (
            <ul className="space-y-2 text-xs">
              {shopping.flagged_items.map((flag, idx) => (
                <li
                  key={`${flag.ingredient_id}-${flag.sku ?? idx}`}
                  className={`rounded-xl border p-3 ${
                    flag.flag_type === "ALLERGEN_CONFLICT"
                      ? "bg-red-50/90 border-red-200 text-red-900"
                      : flag.flag_type === "OVER_BUDGET"
                        ? "bg-amber-50/90 border-amber-200 text-amber-900"
                        : "bg-slate-50 border-slate-200 text-slate-800"
                  }`}
                >
                  <div className="font-bold">{flag.flag_type.replace("_", " ")}</div>
                  <div className="mt-0.5 leading-relaxed">{flag.detail}</div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
