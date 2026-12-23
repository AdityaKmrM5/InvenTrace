"""Shared configuration: lead times and cost-model multipliers."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LeadTimes:
    """Shipment lead time (in days) at each echelon."""
    echelon1_national: int = 21   # Central DC — longest lead time
    echelon2_state: int = 14      # Regional DC
    echelon3_store: int = 7       # Store — shortest lead time


DEFAULT_LEAD_TIMES = LeadTimes()

# Holding-cost model: annual holding rate as a fraction of unit price,
# scaled down per echelon, plus a stockout penalty multiple of holding cost.
HOLDING_COST_ANNUAL_RATE = 0.20     # 20% of unit price per year
STOCKOUT_PENALTY_MULTIPLE = 5.0     # penalty_cost = holding_cost * multiple
DEFAULT_UNIT_PRICE_FALLBACK = 2.50  # used when an item has no price data

# Each echelon's per-unit annual holding cost is (price * HOLDING_COST_ANNUAL_RATE / 365),
# scaled by the multiplier below. Echelon 2 carries a small markup versus echelon 3/1
# to reflect additional regional-DC handling overhead.
ECHELON3_HOLDING_COST_SCALE = 1.0
ECHELON2_HOLDING_COST_SCALE = 1.2
ECHELON1_HOLDING_COST_SCALE = 1.0
