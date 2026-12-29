import numpy as np
import pandas as pd
import pytest

from validate import Departments


@pytest.fixture
def contracts():
    """200 departments, each with 30 contracts in both periods."""
    rows = [
        {"unit_key": f"unit {unit}", "year": year, "category": "Goods"}
        for unit in range(200)
        for year in (2016, 2021)
        for _ in range(30)
    ]
    return pd.DataFrame(rows)


def test_lasting_habits_score_high_and_noise_does_not(contracts):
    rng = np.random.default_rng(1)
    habit = contracts["unit_key"].map(dict(zip(contracts["unit_key"].unique(), rng.random(200))))
    departments = Departments(contracts)
    assert departments.score(rng.random(len(contracts)) < habit) > 0.8
    assert abs(departments.score(rng.random(len(contracts)) < 0.3)) < 0.25


def test_shuffles_keep_the_flag_rate_of_each_year(contracts):
    flag = (contracts["year"] == 2021).to_numpy()
    order = next(Departments(contracts).shuffles(1))
    assert (flag[order] == flag).all()
    assert sorted(order) == list(range(len(contracts)))


def test_repeats_counts_departments(contracts):
    flag = contracts["unit_key"].isin(["unit 1", "unit 2"]) & (contracts["year"] == 2016)
    flag |= contracts["unit_key"].eq("unit 1") & (contracts["year"] == 2021)
    had_it, again, others = Departments(contracts).repeats(flag)
    assert (had_it, again, others) == (2, 1, 0.0)


def test_small_departments_are_left_out(contracts):
    small = pd.DataFrame({"unit_key": "small", "year": [2016, 2021], "category": "Goods"})
    departments = Departments(pd.concat([contracts, small], ignore_index=True))
    assert departments.kept.sum() == 200
