import type { AgentRunResult, DefaultsResponse, PlanRequest } from "../types/api";

export const API_BASE_URL = (
  import.meta.env.VITE_API_URL ||
  import.meta.env.VITE_API_BASE_URL ||
  "http://localhost:8000"
).replace(/\/$/, "");

async function parseErrorDetail(response: Response): Promise<string> {
  try {
    const payload = (await response.json()) as { detail?: unknown };
    if (typeof payload.detail === "string") {
      return payload.detail;
    }
    if (Array.isArray(payload.detail)) {
      return payload.detail
        .map((item) =>
          typeof item === "object" && item && "msg" in item
            ? String((item as { msg: unknown }).msg)
            : JSON.stringify(item)
        )
        .join("; ");
    }
  } catch {
    // Fall back to HTTP status text below.
  }
  return `Request failed with status ${response.status} (${response.statusText}).`;
}

export async function fetchDefaults(): Promise<DefaultsResponse> {
  const response = await fetch(`${API_BASE_URL}/api/defaults`);
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }
  return (await response.json()) as DefaultsResponse;
}

export async function generatePlan(payload: PlanRequest): Promise<AgentRunResult> {
  const response = await fetch(`${API_BASE_URL}/api/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }
  return (await response.json()) as AgentRunResult;
}
