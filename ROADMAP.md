# InvenTrace — GenAI Extension & Deployment Roadmap

A rough plan for turning the InvenTrace notebook into a deployed product with a natural-language layer on top.

---

## Phase 0 — Where you are now
- Notebook computes echelon stats, safety stock/reorder points, and optimal vs. naive base-stock policies for the M5 dataset.
- Everything runs manually, cell by cell, in Colab or locally.

**Goal of the phases below:** turn this into a small service someone (including you) can query: *"What's the optimal policy for this SKU, and why?"*

---

## Phase 1 — Extract the core logic into a Python package

Right now the logic lives in notebook cells. Pull the reusable pieces into plain functions/modules so they can be imported anywhere (API, scripts, tests) instead of copy-pasted.

```
inventrace/
├── data.py          # load_calendar(), load_sales(), load_prices()
├── echelons.py       # build_echelon1(), build_echelon2(), build_echelon3()
├── stats.py          # compute_demand_stats(), compute_cost_params()
├── policy.py         # compute_safety_stock(), compute_reorder_point()
├── optimize.py        # run_stockpyl_optimization(sku, store)
└── __init__.py
```

The notebook then becomes a thin wrapper that calls these functions — useful for exploration, while the package is what powers the API.

**Output of this phase:** given a `(sku, store)` pair, a single function call returns a dict like:
```python
{
  "sku": "FOODS_1_005", "store": "CA_1",
  "naive_policy": {...}, "optimized_policy": {...},
  "cost_reduction_pct": 18.4
}
```

---

## Phase 2 — Wrap it in an API

A small **FastAPI** service exposing the package's functionality over HTTP.

- `GET /policy/{store}/{sku}` → returns naive vs. optimized policy + cost reduction (the dict above)
- `GET /skus/top?n=200` → returns the top-N SKUs by volume (what the batch evaluation already does)
- `POST /run-batch` → kicks off a batch evaluation job (async, since it can take minutes)

This is where the "product" starts to exist independently of the notebook.

---

## Phase 3 — Add the GenAI explanation layer

This is the part where an LLM (Claude, GPT, or a self-hosted Llama model) adds value — **explaining and summarizing**, not doing the math.

- New endpoint: `GET /explain/{store}/{sku}`
  1. Calls the existing policy logic to get the numbers
  2. Passes those numbers + relevant context (demand variance, lead time, cost ratio) to the LLM with a prompt like:
     > "Given this SKU's demand stats and cost parameters, explain in plain English why its safety stock is high/low and what's driving the cost reduction from multi-echelon optimization."
  3. Returns the numbers *and* the plain-English explanation together

- A second use case: **batch insight summarization** — after `/run-batch` finishes, feed the top/bottom performing SKUs to the LLM and get a short written summary ("SKUs with high demand variance and long lead times benefit most from coordination; low-variance SKUs see minimal gains").

**Model choice note:** for this kind of structured-data-to-explanation task, a hosted API model (Claude or GPT, via API call) is simpler and cheaper to run well than self-hosting a Llama model — no GPU infra to manage. Self-hosted Llama makes more sense only if you need full data privacy/no external API calls, or want to fine-tune on your own explanation style later.

---

## Phase 4 — Frontend

Doesn't need to be fancy to be useful:
- **Streamlit** (fastest to build, good for a portfolio demo) — a search box for SKU/store, a table of naive vs. optimized policy, a chart of demand, and the LLM-generated explanation in a text box
- Or a lightweight **React** page if you want something more polished

---

## Phase 5 — Deployment

| Component | Where it could live |
|---|---|
| FastAPI backend | Render / Railway / Fly.io (all have free/cheap tiers) |
| Streamlit frontend | Streamlit Community Cloud (free) or bundled with the backend |
| LLM calls | Anthropic/OpenAI API (no separate hosting needed) |
| Data | Small enough to bundle in the repo/container, or S3 if it grows |

Rough order: get the FastAPI backend deployed and working first (test with `curl`/Postman), then point the frontend at it, then layer in the LLM explanation endpoint last — it's the part most likely to need prompt iteration.

---

## Suggested order of attack
1. Refactor notebook logic into `inventrace/` package (Phase 1)
2. Stand up FastAPI with the core `/policy` endpoint (Phase 2)
3. Add `/explain` endpoint calling an LLM API (Phase 3)
4. Build a minimal Streamlit frontend (Phase 4)
5. Deploy backend + frontend (Phase 5)
6. Push to GitHub incrementally at each phase — great commit history for a portfolio project
