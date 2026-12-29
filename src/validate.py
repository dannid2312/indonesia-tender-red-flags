"""Check whether the flags carry real information or are just noise."""

from pathlib import Path

import numpy as np
import pandas as pd

from flags import FLAGS

ROOT = Path(__file__).resolve().parents[1]
MIN_CONTRACTS = 20


def excess(data, column):
    """Flag rate above what is normal for the same category and year."""
    normal = data.groupby(["category", "year"])[column].transform("mean")
    return data[column] - normal


def persistence(data, column):
    """Do departments with a high rate in 2014-2018 still have one in 2019-2023?"""
    known = data[data["unit_known"]]
    frame = pd.DataFrame(
        {
            "unit": known["unit_key"],
            "late": known["year"] >= 2019,
            "excess": excess(known, column),
        }
    )
    table = frame.groupby(["unit", "late"])["excess"].agg(["mean", "size"]).unstack()
    table = table[(table["size"] >= MIN_CONTRACTS).all(axis=1)]
    return table["mean"].corr(method="spearman").iloc[0, 1], len(table)


def shuffled(data, column, seed=0):
    """The same flags dealt out at random within each category and year."""
    order = np.random.default_rng(seed).random(len(data))
    cell = data.groupby(["category", "year"]).ngroup().to_numpy()
    original = np.lexsort((np.arange(len(data)), cell))
    mixed = np.lexsort((order, cell))
    values = np.empty(len(data), dtype=bool)
    values[original] = data[column].to_numpy()[mixed]
    return data.assign(**{column: values})


def lift(data, first, second):
    """How much more often two flags meet than expected within a category and year."""
    cells = data.groupby(["category", "year"])
    expected = (cells[first].mean() * cells[second].mean() * cells.size()).sum()
    actual = int((data[first] & data[second]).sum())
    return actual / expected if expected else np.nan, actual


def main():
    data = pd.read_parquet(ROOT / "data" / "flagged.parquet")
    known = data[data["unit_known"]].reset_index(drop=True)
    print("Persistence by department (rank correlation)")
    print("'Shuffled' is what the same calculation gives when the flags are random.\n")
    print(f"  {'':42}{'Real':>6}{'Shuffled':>11}")
    rows = []
    for column, label in FLAGS.items():
        real, units = persistence(known, column)
        random, _ = persistence(shuffled(known, column), column)
        print(f"  {label:42}{real:>6.2f}{random:>11.2f}")
        rows.append({"flag": label, "score": real, "random": random, "departments": units})
    pd.DataFrame(rows).round(2).to_csv(ROOT / "app_data" / "persistence.csv", index=False)
    print(f"\n  {units:,} departments with at least {MIN_CONTRACTS} contracts in each period")
    print("\nFlags that meet more often than expected (1.0 = chance)")
    for first, second in [
        ("near_estimate", "dominant_supplier"),
        ("near_estimate", "fast_award"),
        ("near_estimate", "award_cluster"),
        ("low_price", "fast_award"),
        ("low_price", "dominant_supplier"),
        ("low_price", "award_cluster"),
    ]:
        value, count = lift(data, first, second)
        print(f"  {FLAGS[first]} + {FLAGS[second].lower()}: {value:.2f}  ({count:,} contracts)")


if __name__ == "__main__":
    main()
