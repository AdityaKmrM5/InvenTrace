# InvenTrace

**Multi-echelon inventory optimization for retail supply chains.**

InvenTrace models a 3-tier inventory network — **Store → State → National** — on top of the M5 Walmart sales dataset. It estimates demand and cost parameters at each echelon, computes safety stock and reorder points, and solves for optimal echelon base-stock levels using [`stockpyl`](https://github.com/LarrySnyder/stockpyl). The result is a direct, quantified comparison between a naive (independently-set) reorder-point policy and a jointly-optimized multi-echelon policy.

## What it does

1. **Builds the echelon hierarchy** — aggregates raw SKU-store-day sales into store, state, and national-level demand series.
2. **Estimates demand statistics** — mean (μ) and standard deviation (σ) of demand at each echelon.
3. **Derives cost parameters** — holding cost and stockout penalty cost per echelon, from item sell price.
4. **Computes safety stock \& reorder points** — using the critical-ratio / newsvendor approach.
5. **Optimizes echelon base-stock levels** — via `stockpyl`'s serial-system solver.
6. **Benchmarks naive vs. optimized policies** — reports the expected cost reduction from coordinating inventory across echelons.
7. **Scales the comparison** — runs the naive-vs-optimized evaluation across the top 200 highest-volume SKU/store combinations.

## Results

On a 20-combination run of `examples/run_pipeline.py`, the optimized policy lowered model-expected cost against the naive baseline by a median of 12.2% (mean 16.7%, range 8.7% to 71.5%).

## Data

Built on the [M5 Forecasting - Accuracy](https://www.kaggle.com/competitions/m5-forecasting-accuracy) dataset (Walmart). You'll need:

* `calendar.csv`
* `sales\_train\_validation.csv`
* `sell\_prices.csv`

Download these from Kaggle and place them in a `data/` folder at the repo root (or point `MEIO\_DATA\_DIR` at wherever they live — see below).

## Project structure

```
InvenTrace/
├── InvenTrace.ipynb        # exploratory notebook (same pipeline, cell by cell)
├── inventrace/              # reusable Python package
│   ├── data.py               # load calendar/sales/prices
│   ├── echelons.py           # build the store/state/national hierarchy
│   ├── costs.py              # per-echelon holding \& penalty costs
│   ├── policy.py             # safety stock \& reorder points
│   ├── optimize.py           # stockpyl optimization, naive comparison, batch eval
│   └── config.py             # lead times \& cost-model constants
├── api/                      # FastAPI service wrapping the package
│   ├── main.py                # endpoints: /policy, /skus/top, /run-batch
│   └── schemas.py              # request/response models
├── examples/run\_pipeline.py  # end-to-end example using the package
├── tests/test\_pipeline.py    # unit tests (data/echelons/costs/policy)
├── requirements.txt
└── setup.py
```

The notebook and the package implement the same logic — the notebook is for exploration, the package is for reuse in a script, API, or app.

## Running it

On Windows Command Prompt, use `set MEIO_DATA_DIR=C:\path\to\data` instead of `export`.
**Notebook, in Google Colab:** open `InvenTrace.ipynb`, mount your Drive, and it'll auto-detect the Colab environment and load data from `MyDrive/MEIO/`.

**Notebook, locally:**

```bash
pip install -r requirements.txt
mkdir data
# place calendar.csv, sales\_train\_validation.csv, sell\_prices.csv into ./data
jupyter notebook InvenTrace.ipynb
```

Or point at a custom data location:

```bash
export MEIO\_DATA\_DIR=/path/to/your/data
jupyter notebook InvenTrace.ipynb
```

**Package, as a script:**

```bash
pip install -e .
export MEIO\_DATA\_DIR=/path/to/your/data
python examples/run\_pipeline.py
```

**As an API (FastAPI):**

```bash
pip install -r requirements.txt
export MEIO\_DATA\_DIR=/path/to/your/data
uvicorn api.main:app --reload
```

Then open http://127.0.0.1:8000/docs for interactive Swagger docs. Endpoints:

|Endpoint|Description|
|-|-|
|`GET /health`|Check the API is up and data has loaded|
|`GET /policy/{store}/{sku}`|Optimal vs. naive base-stock policy + cost reduction for one SKU/store|
|`GET /skus/top?n=20`|Top-N SKU/store combos by total units sold|
|`POST /run-batch`|Kick off a background batch evaluation across N SKUs, returns a `job\_id`|
|`GET /run-batch/{job\_id}`|Poll the status/results of a batch job|

Note: data loads once at startup (can take a minute for large sample sizes), so the first request after starting the server may be slow while `/health` becomes `data\_loaded: true`.

**Running tests:**

```bash
pip install -r requirements.txt
pytest tests/
```

## Notes

* `stockpyl` calls a NumPy API (`copy=False`) that was removed in NumPy 2.0. The package and notebook include a compatibility patch that fixes this automatically in-place — no manual intervention needed.
- NumPy is pinned below 2.4 for `stockpyl` compatibility.
* The demand model assumes normally-distributed daily demand per SKU; this is a simplifying assumption reasonable for the newsvendor-style safety-stock calculation but could be swapped for a fitted distribution.

## Tech stack

`pandas` · `numpy` · `scipy` · `stockpyl`

## License

MIT

