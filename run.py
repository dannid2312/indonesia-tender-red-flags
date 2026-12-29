"""Get the latest data, then open the app."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent


def main():
    print("Checking for new data...")
    if subprocess.run([sys.executable, str(ROOT / "src" / "update.py")]).returncode:
        print("The update did not finish, so the app will use the data it already has.")
    subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py"], cwd=ROOT)


if __name__ == "__main__":
    main()
