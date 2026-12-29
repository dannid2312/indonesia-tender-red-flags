"""Check whether the flags carry real information or are just noise.

If a flag were noise, departments with many in 2014 to 2018 would be no more likely than others to
have many from 2019 onwards. Two tests:

1. Score: the rank correlation between the two periods, after allowing for what each department
   buys and when. It is compared with the same score for flags dealt out at random.
2. Repeats: of the departments with the flag in the first period, how many had it again?
"""

from pathlib import Path

import numpy as np
import pandas as pd

from flags import FLAGS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "app_data" / "persistence.csv"
MIN_CONTRACTS = 20  # in each period, for a department to be compared
SPLIT_YEAR = 2019
SHUFFLES = 50


class Departments:
    """Contracts grouped by department and period, ready to score many flags quickly."""

    def __init__(self, data):
        units, names = pd.factorize(data["unit_key"])
        self.cell = data.groupby(["category", "year"]).ngroup().to_numpy()
        self.group = units * 2 + (data["year"] >= SPLIT_YEAR).to_numpy()
        self.count = len(names)
        self.size = self._sum(np.ones(len(data)))
        self.kept = (self.size >= MIN_CONTRACTS).all(axis=1)

    def _sum(self, values):
        return np.bincount(self.group, values, 2 * self.count).reshape(-1, 2)

    def score(self, flag):
        """Rank correlation between the periods of the flag rate above what is normal."""
        flag = np.asarray(flag, dtype=float)
        normal = np.bincount(self.cell, flag) / np.bincount(self.cell)
        extra = (self._sum(flag) - self._sum(normal[self.cell]))[self.kept] / self.size[self.kept]
        return pd.Series(extra[:, 0]).corr(pd.Series(extra[:, 1]), method="spearman")

    def repeats(self, flag):
        """Return departments with the flag early, how many repeated, and the rate for the rest."""
        early, late = (self._sum(np.asarray(flag, dtype=float))[self.kept] > 0).T
        return int(early.sum()), int((early & late).sum()), float(late[~early].mean())

    def shuffles(self, times, seed=0):
        """Yield random orders that only swap contracts of the same category and year."""
        rng = np.random.default_rng(seed)
        position = np.lexsort((np.arange(len(self.cell)), self.cell))
        for _ in range(times):
            order = np.empty(len(self.cell), dtype=np.int64)
            order[position] = np.lexsort((rng.random(len(self.cell)), self.cell))
            yield order


def compare(data):
    """Score every flag against random flags."""
    known = data[data["unit_known"]].reset_index(drop=True)
    departments = Departments(known)
    flags = {column: known[column].to_numpy() for column in FLAGS}
    random = {column: [] for column in FLAGS}
    for order in departments.shuffles(SHUFFLES):
        for column, flag in flags.items():
            random[column].append(departments.score(flag[order]))
    rows = []
    for column, label in FLAGS.items():
        early, repeated, others = departments.repeats(flags[column])
        rows.append(
            {
                "flag": label,
                "score": round(departments.score(flags[column]), 2),
                "random": round(np.mean(random[column]), 2),
                "random_high": round(max(random[column]), 2),
                "had_it": early,
                "had_it_again": repeated,
                "others_later": round(others, 3),
                "departments": int(departments.kept.sum()),
            }
        )
    return pd.DataFrame(rows)


def main():
    result = compare(pd.read_parquet(ROOT / "data" / "flagged.parquet"))
    result.to_csv(OUT, index=False)
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
