"""Clean the tenders and mark the ones that look unusual.

A flag means "worth a closer look". It is not evidence of wrongdoing.
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
IN = ROOT / "data" / "tenders.parquet"
OUT = ROOT / "data" / "flagged.parquet"

CATEGORIES = {
    "Pekerjaan Konstruksi": "Construction",
    "Pekerjaan Konstruksi Terintegrasi": "Construction",
    "Pengadaan Barang": "Goods",
    "Jasa Lainnya": "Other services",
    "Jasa Konsultansi Badan Usaha Non Konstruksi": "Consulting",
    "Jasa Konsultansi Badan Usaha Konstruksi": "Consulting",
}
# These winners are private people, so they are left out completely.
INDIVIDUALS = {"Jasa Konsultansi Perorangan", "Jasa Konsultansi Perorangan Konstruksi"}

# Left out because of a conflict of interest: the author has worked there.
EXCLUDED_BUYERS = {"Komisi Pemberantasan Korupsi"}

NEAR_ESTIMATE = 0.995  # award is at least 99.5% of the estimate
LOW_PRICE = 0.80  # award is under 80% of the estimate
FAST_SHARE = 0.02  # fastest 2% in the same category and year
DOMINANT_SHARE = 0.50  # supplier won over half of the unit's spending in a year
DOMINANT_MIN_UNIT = 8  # the unit awarded at least this many contracts that year
DOMINANT_MIN_WINS = 4  # and the supplier won at least this many of them
CLUSTER_DAYS = 14  # window for several awards to one supplier
CLUSTER_MIN = 4

FLAGS = {
    "near_estimate": "Price almost equal to the estimate",
    "low_price": "Price far below the estimate",
    "fast_award": "Awarded unusually fast",
    "dominant_supplier": "One supplier dominates",
    "award_cluster": "Several awards to one supplier at once",
}


def normalise_name(names):
    """Make company names comparable: 'CV. Abadi Jaya' and 'ABADI JAYA, CV' match."""
    text = names.fillna("").str.upper().str.replace(r"[^A-Z0-9 ]", " ", regex=True)
    text = " " + text.str.replace(r"\s+", " ", regex=True).str.strip() + " "
    text = text.str.replace(r" (?:P ?T|C ?V|UD|TBK|PERSERO|FIRMA|KOPERASI) ", " ", regex=True)
    return text.str.strip()


def clean(raw):
    """Keep completed tenders with a usable price, date, buyer and company supplier."""
    steps = {"All tenders": len(raw)}
    data = raw[raw["status"].eq("complete") & raw["award"].notna()]
    steps["With a winner"] = len(data)
    data = data[~data["category"].isin(INDIVIDUALS)]
    steps["Winner is a company"] = len(data)
    data = data[~data["buyer"].isin(EXCLUDED_BUYERS)]
    steps["Buyer is not KPK"] = len(data)
    ratio = data["award"] / data["estimate"].where(data["estimate"] > 0)
    data = data.assign(price_ratio=ratio)[ratio.between(0.10, 1.0001)]
    steps["Usable prices"] = len(data)
    days = (data["awarded"] - data["published"]).dt.days
    data = data.assign(days_to_award=days)[days.between(0, 365)]
    data = data[data["awarded"] <= pd.Timestamp.today()]
    steps["Usable dates"] = len(data)

    data = data.assign(
        category=data["category"].map(CATEGORIES).fillna("Not recorded"),
        year=data["awarded"].dt.year,
        supplier_key=normalise_name(data["supplier"]),
        unit_key=data["buyer_id"] + "|" + data["unit"].str.upper().str.strip(),
    )
    data = data[data["supplier_key"].str.len().ge(3)]
    steps["Named supplier"] = len(data)
    # Some tenders do not say which department ran them. They stay in, but cannot get the two
    # flags that compare suppliers within a department.
    data["unit_known"] = data["unit"].str.strip().ne("")
    return data.reset_index(drop=True), steps


def add_flags(data):
    """Add one true/false column per flag, and the number of flags."""
    data = data.copy()
    data["near_estimate"] = data["price_ratio"] >= NEAR_ESTIMATE
    data["low_price"] = data["price_ratio"] < LOW_PRICE

    cutoff = data.groupby(["category", "year"])["days_to_award"].transform(
        lambda days: days.quantile(FAST_SHARE)
    )
    data["fast_award"] = data["days_to_award"] < cutoff

    unit_year = data.groupby(["unit_key", "year"])["award"]
    pair_year = data.groupby(["unit_key", "year", "supplier_key"])["award"]
    data["unit_contracts"] = unit_year.transform("size")
    data["supplier_wins"] = pair_year.transform("size")
    data["supplier_share"] = pair_year.transform("sum") / unit_year.transform("sum")
    data["dominant_supplier"] = (
        data["unit_known"]
        & (data["unit_contracts"] >= DOMINANT_MIN_UNIT)
        & (data["supplier_wins"] >= DOMINANT_MIN_WINS)
        & (data["supplier_share"] > DOMINANT_SHARE)
    )

    data["cluster_size"] = cluster_sizes(data)
    data["award_cluster"] = data["unit_known"] & (data["cluster_size"] >= CLUSTER_MIN)
    data["flag_count"] = data[list(FLAGS)].sum(axis=1).astype("int8")
    return data


def cluster_sizes(data):
    """For each contract, the most awards its supplier got from the same unit in one window."""
    ordered = data.sort_values(["unit_key", "supplier_key", "awarded"])
    group = ordered.groupby(["unit_key", "supplier_key"], sort=False).ngroup().to_numpy()
    day = ordered["awarded"].to_numpy().astype("datetime64[D]").astype(np.int64)
    # One increasing number line, with groups too far apart to share a window.
    position = group.astype(np.int64) * 100_000 + (day - day.min())
    end = np.searchsorted(position, position + CLUSTER_DAYS, side="right")
    counts = end - np.arange(len(position))  # awards in the window starting at each contract
    first = np.searchsorted(position, position - CLUSTER_DAYS, side="left")
    # Largest window that contains the contract.
    best = counts.copy()
    for index in np.flatnonzero(first < np.arange(len(position))):
        best[index] = counts[first[index] : index + 1].max()
    return pd.Series(best, index=ordered.index).reindex(data.index)


def main():
    data, steps = clean(pd.read_parquet(IN))
    for name, count in steps.items():
        print(f"{name:40}{count:>10,}")
    data = add_flags(data)
    data.to_parquet(OUT, index=False)
    print()
    for column, label in FLAGS.items():
        print(f"{label:42}{data[column].mean():>8.1%}")
    print()
    print(data["flag_count"].value_counts(normalize=True).sort_index().map("{:.2%}".format).to_string())


if __name__ == "__main__":
    main()
