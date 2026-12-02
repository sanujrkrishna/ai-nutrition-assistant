# AI Nutrition & Smart Shopping Assistant

A full-stack personal nutrition planner and smart grocery shopping agent built with **Python**, **FastAPI**, **React (TypeScript + Tailwind CSS)**, and **Google Gemini**.

## Features
- **Personalized Meal Planning:** Generates multi-day meal plans aligned with target calories and macronutrients (protein, carbs, fats).
- **Pantry & Allergen Awareness:** Deducts existing pantry stock automatically (`g`, `kg`, `ml`, `l`, `piece`) and filters out dietary exclusions or allergen conflicts.
- **Budget-Aware Shopping Cart:** Matches ingredients to store catalog items by unit price and nutrition density while flagging over-budget items or allergen-conflicted SKUs.
- **Interactive Web Dashboard:** Adjust targets, toggle pantry inventory, inspect daily breakdowns, and export shopping carts (CSV) or meal plans (Markdown).

## Architecture

```mermaid
flowchart TD
    UI["React Web Dashboard (frontend)"] -->|"GET /api/defaults & POST /api/plan"| API["FastAPI Server (src/api/server.py)"]
    CLI["CLI Runner (python -m src.agent.cli)"] --> ORCH["NutritionShoppingAgent (src/agent/orchestrator.py)"]
    API --> ORCH
    ORCH --> T1["1. Profile & Constraint Engine"]
    ORCH --> T2["2. Pantry & Nutrition Lookup"]
    ORCH -.->|"Optional Gemini Reranker (.env)"| LLM["Google Gemini"]
    ORCH --> T3["3. Meal & Grocery Generator"]
    ORCH --> T4["4. Smart Shopping & Budget Optimizer"]
```

## Tech Stack
- **Backend:** Python, FastAPI, Pydantic, Uvicorn, Google GenAI SDK
- **Frontend:** React, TypeScript, Vite, Tailwind CSS
- **Testing:** Pytest (`29` automated unit, workflow, CLI, and API tests)

## Project Structure
```text
├── data/               # Sample user profile, pantry inventory, nutrition DB, and store catalog
├── frontend/           # React + Vite + TypeScript + Tailwind CSS web dashboard
├── src/
│   ├── agent/          # Core agent orchestration and CLI runner
│   ├── api/            # FastAPI REST endpoints
│   ├── schemas/        # Strict Pydantic v2 data models
│   └── tools/          # Nutrition, pantry, meal planning, and shopping optimizer tools
├── tests/              # Automated unit, workflow, CLI, and API test suite
├── .env.example        # Backend environment variable template
├── Procfile            # Production start command (0.0.0.0:$PORT)
├── pyproject.toml
└── requirements.txt
```

## Local Setup

### 1. Clone and Configure Environment
```bash
git clone https://github.com/sanujrkrishna/ai-nutrition-assistant.git
cd ai-nutrition-assistant
cp .env.example .env
```
Add your optional `GEMINI_API_KEY` inside `.env` (never commit `.env`).

### 2. Run the Backend
```bash
pip install -r requirements.txt
uvicorn src.api.server:app --reload --port 8000
```

### 3. Run the Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

### 4. Run CLI or Tests
```bash
python -m src.agent.cli
python -m pytest -v
```

## Deployment Configuration
- **Backend (`Procfile`):** `web: uvicorn src.api.server:app --host 0.0.0.0 --port $PORT`
- **CORS (`ALLOWED_ORIGINS`):** Comma-separated list of allowed frontend origins (defaults to `http://localhost:5173,http://127.0.0.1:5173`)
- **Frontend (`VITE_API_URL`):** Set in `frontend/.env` (see `frontend/.env.example`) to point to your deployed FastAPI URL
