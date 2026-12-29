"""Download the tender data from the OCP Data Registry, but only files that have changed."""

import json
import shutil
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
VERSIONS = RAW / "versions.json"
URL = "https://data.open-contracting.org/en/publication/101/download?name={year}.jsonl.gz"
FIRST_YEAR = 2014


def published_version(year, timeout=30):
    """Return the version of one year's file at the source, or None if there is no such file."""
    request = urllib.request.Request(URL.format(year=year), method="HEAD")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return {
                "etag": response.headers["ETag"],
                "modified": response.headers["Last-Modified"],
            }
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def published_versions(timeout=30):
    """Return the version of every yearly file, including years added since the last update."""
    years = range(FIRST_YEAR, date.today().year + 1)
    with ThreadPoolExecutor(4) as pool:
        versions = pool.map(lambda year: published_version(year, timeout), years)
        return {str(year): version for year, version in zip(years, versions) if version}


def download(versions):
    """Fetch the files that are missing or out of date."""
    RAW.mkdir(parents=True, exist_ok=True)
    saved = json.loads(VERSIONS.read_text()) if VERSIONS.exists() else {}
    for year, version in versions.items():
        target = RAW / f"{year}.jsonl.gz"
        if target.exists() and saved.get(year) == version:
            continue
        partial = target.with_suffix(".part")
        with urllib.request.urlopen(URL.format(year=year), timeout=120) as response:
            with open(partial, "wb") as file:
                shutil.copyfileobj(response, file)
        partial.replace(target)
        saved[year] = version
        VERSIONS.write_text(json.dumps(saved, indent=1))
        print(f"Downloaded {year} ({target.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    download(published_versions())
