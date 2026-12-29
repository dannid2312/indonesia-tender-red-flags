"""Check how much the results depend on the cut-offs chosen for each flag."""

from pathlib import Path

import pandas as pd

import flags
from validate import Departments

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "app_data" / "sensitivity.csv"


def variants(data):
    """Yield each flag with a looser, the chosen and a stricter cut-off."""
    for limit in (0.99, flags.NEAR_ESTIMATE, 0.999):
        yield "near_estimate", f"At least {limit:.1%} of the estimate", data["price_ratio"] >= limit
    for limit in (0.90, flags.LOW_PRICE, 0.70):
        yield "low_price", f"Under {limit:.0%} of the estimate", data["price_ratio"] < limit
    days = data.groupby(["category", "year"])["days_to_award"]
    for limit in (0.05, flags.FAST_SHARE, 0.01):
        cutoff = days.transform("quantile", limit)
        yield "fast_award", f"Fastest {limit:.0%}", data["days_to_award"] < cutoff
    eligible = (
        data["unit_known"]
        & (data["unit_contracts"] >= flags.DOMINANT_MIN_UNIT)
        & (data["supplier_wins"] >= flags.DOMINANT_MIN_WINS)
    )
    for limit in (0.40, flags.DOMINANT_SHARE, 0.60):
        flag = eligible & (data["supplier_share"] > limit)
        yield "dominant_supplier", f"Over {limit:.0%} of yearly spending", flag
    for limit in (3, flags.CLUSTER_MIN, 5):
        flag = data["unit_known"] & (data["cluster_size"] >= limit)
        yield "award_cluster", f"At least {limit} within {flags.CLUSTER_DAYS} days", flag


def compare(data):
    known = data["unit_known"].to_numpy()
    departments = Departments(data[known])
    rows = []
    for column, rule, flag in variants(data):
        flagged = data["flag_count"] - data[column] + flag
        rows.append(
            {
                "flag": flags.FLAGS[column],
                "rule": rule,
                "chosen": bool((flag == data[column]).all()),
                "share": round(flag.mean(), 4),
                "score": round(departments.score(flag[known]), 2),
                "two_or_more": int((flagged >= 2).sum()),
            }
        )
    return pd.DataFrame(rows)


def main():
    result = compare(pd.read_parquet(flags.OUT))
    result.to_csv(OUT, index=False)
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
