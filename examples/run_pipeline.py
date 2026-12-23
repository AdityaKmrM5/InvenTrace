"""
End-to-end example: load data, build echelon stats, compute policies,
and compare naive vs. multi-echelon optimized cost for one SKU/store.

Usage:
    export MEIO_DATA_DIR=/path/to/m5/csvs   # or run in Colab
    python examples/run_pipeline.py
"""

from inventrace import (
    DEFAULT_LEAD_TIMES,
    load_all,
    melt_to_long,
    compute_demand_stats,
    compute_price_stats,
    add_cost_params,
    add_safety_stock_and_reorder_point,
    patch_stockpyl,
    get_optimal_policy,
    get_naive_policy,
    evaluate_combo,
    batch_evaluate,
)
from inventrace.data import resolve_data_dir


def main():
    data_dir = resolve_data_dir()
    print(f"Using DATA_DIR = {data_dir}")

    calendar_df, sales_df, prices_df = load_all(data_dir)
    print(f"Loaded: sales {sales_df.shape}, calendar {calendar_df.shape}, prices {prices_df.shape}")

    melted = melt_to_long(sales_df, calendar_df, sample_size=1000)
    echelon1_stats, echelon2_stats, echelon3_stats = compute_demand_stats(melted)

    price_stats = compute_price_stats(prices_df)
    echelon1_stats, echelon2_stats, echelon3_stats = add_cost_params(
        echelon1_stats, echelon2_stats, echelon3_stats, price_stats
    )

    echelon3_stats = add_safety_stock_and_reorder_point(
        echelon3_stats, DEFAULT_LEAD_TIMES.echelon3_store, "h_echelon3", clip_negative=False
    )
    echelon2_stats = add_safety_stock_and_reorder_point(
        echelon2_stats, DEFAULT_LEAD_TIMES.echelon2_state, "h_echelon2", clip_negative=True
    )
    echelon1_stats = add_safety_stock_and_reorder_point(
        echelon1_stats, DEFAULT_LEAD_TIMES.echelon1_national, "h_echelon1", clip_negative=True
    )

    # stockpyl needs a one-time compatibility patch for NumPy 2.0
    patch_stockpyl()

    # Single SKU/store example
    sku, store = "FOODS_1_005", "CA_1"
    optimal = get_optimal_policy(sku, store, echelon1_stats, echelon2_stats, echelon3_stats)
    naive = get_naive_policy(optimal["network"], **{
        f"row{i}": optimal["rows"][f"echelon{i}"] for i in (1, 2, 3)
    })

    improvement_pct = (naive["C_naive"] - optimal["C_star"]) / naive["C_naive"] * 100
    print(f"\n--- SKU: {sku} | Store: {store} ---")
    print(f"Optimal expected cost per period: {optimal['C_star']:.4f}")
    print(f"Naive expected cost per period:   {naive['C_naive']:.4f}")
    print(f"Cost reduction from optimization: {improvement_pct:.1f}%")

    # Batch evaluate the top 20 highest-volume combos
    combos = echelon3_stats[['store_id', 'item_id']].drop_duplicates().head(20)
    results_df = batch_evaluate(combos, echelon1_stats, echelon2_stats, echelon3_stats)
    print(f"\nBatch evaluated {len(results_df)} combos")
    print(results_df.describe())


if __name__ == "__main__":
    main()
