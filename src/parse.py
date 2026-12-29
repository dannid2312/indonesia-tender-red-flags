"""Turn the raw OCDS files into one flat table with one row per tender."""

import gzip
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "tenders.parquet"


def _amount(value):
    return (value or {}).get("amount")


def flatten(record):
    """Return the fields we use from one OCDS record."""
    tender = record.get("tender") or {}
    awards = record.get("awards") or [{}]
    award = awards[0]
    suppliers = award.get("suppliers") or [{}]
    buyer = record.get("buyer") or {}
    buyer_party = next(
        (p for p in record.get("parties") or [] if "buyer" in (p.get("roles") or [])), {}
    )
    unit = (buyer_party.get("additionalIdentifiers") or [{}])[0].get("legalName")
    details = buyer_party.get("details") or {}
    level = (details.get("classifications") or [{}])[0].get("description")
    item = (tender.get("items") or [{}])[0]
    return {
        "ocid": record.get("ocid"),
        "title": tender.get("title"),
        "status": tender.get("status"),
        "category": (item.get("classification") or {}).get("description"),
        "buyer_id": buyer.get("id"),
        "buyer": buyer.get("name"),
        "buyer_level": level,
        "unit": unit,
        "lpse": (tender.get("procuringEntity") or {}).get("name"),
        "budget": _amount(tender.get("value")),
        "estimate": _amount(tender.get("minValue")),
        "award": _amount(award.get("value")),
        "published": tender.get("datePublished"),
        "awarded": award.get("date"),
        "supplier": suppliers[0].get("name"),
        "supplier_id": suppliers[0].get("id"),
        "n_awards": len(record.get("awards") or []),
        "n_suppliers": len(award.get("suppliers") or []),
    }


def parse_file(path):
    with gzip.open(path, "rt", encoding="utf-8") as lines:
        frame = pd.DataFrame(flatten(json.loads(line)) for line in lines)
    frame["file_year"] = int(Path(path).name.split(".")[0])
    for column in ("published", "awarded"):
        dates = pd.to_datetime(frame[column].str[:10], errors="coerce", format="%Y-%m-%d")
        frame[column] = dates.astype("datetime64[s]")
    return frame


def main():
    files = sorted(RAW.glob("*.jsonl.gz"))
    if not files:
        sys.exit("No files in data/raw. Run src/download.py first.")
    with ProcessPoolExecutor() as pool:
        table = pd.concat(pool.map(parse_file, files), ignore_index=True)
    table.to_parquet(OUT, index=False)
    print(f"Saved {len(table):,} tenders to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
