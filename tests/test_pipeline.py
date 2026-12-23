"""
Unit tests for the data/echelons/costs/policy modules (no stockpyl
dependency needed — those are covered separately since they require
the stockpyl package and its NumPy compatibility patch).
"""

import numpy as np
import pandas as pd
import pytest

from inventrace.echelons import melt_to_long, compute_demand_stats
from inventrace.costs import compute_price_stats, add_cost_params
from inventrace.policy import add_safety_stock_and_reorder_point
from inventrace.config import DEFAULT_LEAD_TIMES


@pytest.fixture
def synthetic_data():
    rng = np.random.default_rng(0)
    n_items, n_stores, n_days = 5, 2, 30

    rows = []
    for s in range(n_stores):
        store_id = f"CA_{s+1}"
        for it in range(n_items):
            item_id = f"FOODS_1_{it:03d}"
            row = {
                "id": f"{item_id}_{store_id}_validation",
                "item_id": item_id, "dept_id": "FOODS_1", "cat_id": "FOODS",
                "store_id": store_id, "state_id": "CA",
            }
            for d in range(n_days):
                row[f"d_{d+1}"] = max(0, int(rng.normal(10, 3)))
            rows.append(row)
    sales_df = pd.DataFrame(rows)

    calendar_df = pd.DataFrame({
        "d": [f"d_{d+1}" for d in range(n_days)],
        "date": pd.date_range("2020-01-01", periods=n_days),
        "wm_yr_wk": [11101 + d for d in range(n_days)],
    })

    prices_df = pd.DataFrame({
        "item_id": [f"FOODS_1_{it:03d}" for it in range(n_items)],
        "store_id": ["CA_1"] * n_items,
        "wm_yr_wk": [11101] * n_items,
        "sell_price": rng.uniform(1, 5, n_items),
    })

    return sales_df, calendar_df, prices_df, n_items, n_stores, n_days


def test_melt_to_long_shape(synthetic_data):
    sales_df, calendar_df, _, n_items, n_stores, n_days = synthetic_data
    melted = melt_to_long(sales_df, calendar_df, sample_size=None)
    assert len(melted) == n_items * n_stores * n_days
    assert set(["store_id", "item_id", "sales", "date"]).issubset(melted.columns)


def test_compute_demand_stats_shapes(synthetic_data):
    sales_df, calendar_df, _, n_items, n_stores, _ = synthetic_data
    melted = melt_to_long(sales_df, calendar_df, sample_size=None)
    e1, e2, e3 = compute_demand_stats(melted)
    assert len(e1) == n_items                 # one row per item nationally
    assert len(e3) == n_items * n_stores       # one row per item-store


def test_cost_params_positive(synthetic_data):
    sales_df, calendar_df, prices_df, *_ = synthetic_data
    melted = melt_to_long(sales_df, calendar_df, sample_size=None)
    e1, e2, e3 = compute_demand_stats(melted)
    price_stats = compute_price_stats(prices_df)
    e1, e2, e3 = add_cost_params(e1, e2, e3, price_stats)

    for df, col in [(e3, "h_echelon3"), (e2, "h_echelon2"), (e1, "h_echelon1")]:
        assert (df[col] > 0).all()
        assert (df["penalty_cost"] > 0).all()


def test_safety_stock_and_reorder_point(synthetic_data):
    sales_df, calendar_df, prices_df, *_ = synthetic_data
    melted = melt_to_long(sales_df, calendar_df, sample_size=None)
    e1, e2, e3 = compute_demand_stats(melted)
    price_stats = compute_price_stats(prices_df)
    e1, e2, e3 = add_cost_params(e1, e2, e3, price_stats)

    e3 = add_safety_stock_and_reorder_point(
        e3, DEFAULT_LEAD_TIMES.echelon3_store, "h_echelon3", clip_negative=False
    )
    assert "reorder_point" in e3.columns
    # reorder point should exceed plain lead-time demand when safety stock is positive
    lead_time_demand = e3["mu_demand"] * DEFAULT_LEAD_TIMES.echelon3_store
    assert (e3["reorder_point"] >= lead_time_demand - 1e-6).any()
