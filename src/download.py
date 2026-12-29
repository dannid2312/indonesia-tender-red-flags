"""Download the Indonesian tender data (2014 to 2023) from the OCP Data Registry."""

import shutil
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
URL = "https://data.open-contracting.org/en/publication/101/download?name={year}.jsonl.gz"
YEARS = range(2014, 2024)


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for year in YEARS:
        target = RAW / f"{year}.jsonl.gz"
        if target.exists():
            print(f"{year}: already downloaded")
            continue
        partial = target.with_suffix(".part")
        with urllib.request.urlopen(URL.format(year=year), timeout=120) as response:
            with open(partial, "wb") as file:
                shutil.copyfileobj(response, file)
        partial.rename(target)
        print(f"{year}: {target.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
