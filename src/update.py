"""Check the source for new data and, if there is any, rebuild everything the app shows.

Use --force to rebuild even when nothing has changed.
"""

import json
import sys

import pandas as pd

import download
import export_app_data
import flags
import parse
import sensitivity
import validate

SOURCE = export_app_data.APP / "source.json"
MIN_KEPT = 0.95  # stop if the new data has lost more than 5% of the contracts


def main():
    current = json.loads(SOURCE.read_text()) if SOURCE.exists() else {}
    versions = download.published_versions()
    if not versions:
        sys.exit("The source has no files. Keeping the current data.")
    if versions == current.get("files") and "--force" not in sys.argv:
        print("Already up to date.")
        return

    print("New data found. This takes a minute or two.")
    download.download(versions)
    parse.main()
    flags.main()

    contracts = len(pd.read_parquet(flags.OUT, columns=["ocid"]))
    if contracts < MIN_KEPT * current.get("contracts", 0):
        sys.exit(
            f"Stopped: the new data has only {contracts:,} usable contracts, down from "
            f"{current['contracts']:,}. The app keeps its current data."
        )
    validate.main()
    sensitivity.main()
    export_app_data.main()


if __name__ == "__main__":
    main()
