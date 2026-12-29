"""Make the small files the app uses. Supplier names are replaced with codes."""

import json
from email.utils import parsedate_to_datetime
from pathlib import Path

import numpy as np
import pandas as pd

from download import VERSIONS
from flags import FLAGS

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app_data"
LEVELS = {
    "KABUPATEN": "Regency",
    "KOTA": "City",
    "PROVINSI": "Province",
    "KEMENTERIAN": "Ministry",
    "LEMBAGA": "National agency",
}
MIN_FLAGS = 2


def save_source(data):
    """Record which data the app was built from, so it can tell when newer data is out."""
    tenders = pd.read_parquet(ROOT / "data" / "tenders.parquet", columns=["file_year", "award"])
    no_winner = tenders["award"].isna().groupby(tenders["file_year"]).mean()
    versions = json.loads(VERSIONS.read_text())
    collected = max(parsedate_to_datetime(version["modified"]) for version in versions.values())
    source = {
        "collected": collected.date().isoformat(),
        "latest_award": data["awarded"].max().date().isoformat(),
        "contracts": len(data),
        "no_winner": {str(year): round(share, 3) for year, share in no_winner.items()},
        "files": versions,
    }
    (APP / "source.json").write_text(json.dumps(source, indent=1) + "\n")


def main():
    APP.mkdir(exist_ok=True)
    data = pd.read_parquet(ROOT / "data" / "flagged.parquet")
    data["level"] = data["buyer_level"].map(LEVELS).fillna("Other or not recorded")
    data["buyer"] = data["buyer"].str.strip().replace("", "Not recorded")
    data["unit"] = data["unit"].str.strip().replace("", "Not recorded")

    columns = list(FLAGS)
    summary = data.groupby(["year", "category", "level"], as_index=False).agg(
        contracts=("ocid", "size"),
        value=("award", "sum"),
        flagged=("flag_count", lambda count: int((count >= MIN_FLAGS).sum())),
        **{column: (column, "sum") for column in columns},
    )
    summary.to_parquet(APP / "summary.parquet", index=False)

    flagged = data[data["flag_count"] >= MIN_FLAGS].copy()
    keys = flagged["supplier_key"].unique()
    np.random.default_rng().shuffle(keys)  # random order, so codes cannot be worked back
    codes = {key: f"Supplier {number:05d}" for number, key in enumerate(keys, 1)}
    flagged["supplier"] = flagged["supplier_key"].map(codes)
    flagged["title"] = flagged["title"].str.strip(" -\t\n").str.replace(r"\s+", " ", regex=True)
    flagged["tender_id"] = flagged["ocid"].str.replace("ocds-20h3g7-", "", regex=False)
    keep = [
        "tender_id", "title", "year", "category", "level", "buyer", "unit", "supplier",
        "estimate", "award", "price_ratio", "published", "awarded", "days_to_award",
        "supplier_wins", "unit_contracts", "supplier_share", "cluster_size", "flag_count",
        *columns,
    ]  # fmt: skip
    flagged = flagged[keep].sort_values(["flag_count", "award"], ascending=False)
    flagged.to_parquet(APP / "contracts.parquet", index=False)
    save_source(data)
    print(f"Saved {len(flagged):,} contracts with {MIN_FLAGS}+ flags, out of {len(data):,}")


if __name__ == "__main__":
    main()
