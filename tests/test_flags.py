import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from flags import add_flags, clean, normalise_name  # noqa: E402


def tender(**changes):
    row = {
        "ocid": "x",
        "title": "Pembangunan Jalan",
        "status": "complete",
        "category": "Pekerjaan Konstruksi",
        "buyer_id": "D1",
        "buyer": "Kabupaten A",
        "buyer_level": "KABUPATEN",
        "unit": "Dinas PU",
        "estimate": 1000.0,
        "award": 950.0,
        "published": pd.Timestamp("2022-03-01"),
        "awarded": pd.Timestamp("2022-03-20"),
        "supplier": "CV. Abadi Jaya",
    }
    return {**row, **changes}


def run(rows):
    data, _ = clean(pd.DataFrame(rows))
    return add_flags(data)


def test_company_names_match_across_spellings():
    names = normalise_name(pd.Series(["CV. Abadi Jaya", "ABADI JAYA, CV", "PT Abadi  Jaya"]))
    assert set(names) == {"ABADI JAYA"}


def test_clean_drops_unusable_private_and_excluded():
    rows = [
        tender(),
        tender(status="planning"),
        tender(category="Jasa Konsultansi Perorangan"),
        tender(buyer="Komisi Pemberantasan Korupsi"),
        tender(estimate=0.0),
        tender(award=5000.0),
        tender(published=pd.Timestamp("1970-01-01")),
    ]
    data, _ = clean(pd.DataFrame(rows))
    assert len(data) == 1


def test_price_flags():
    data = run([tender(award=996.0), tender(award=994.0), tender(award=799.0), tender(award=800.0)])
    assert data["near_estimate"].tolist() == [True, False, False, False]
    assert data["low_price"].tolist() == [False, False, True, False]


def test_cluster_needs_four_awards_within_two_weeks():
    days = ["2022-03-20", "2022-03-22", "2022-03-25", "2022-04-03", "2022-09-01"]
    data = run([tender(awarded=pd.Timestamp(day)) for day in days])
    assert data["cluster_size"].tolist() == [4, 4, 4, 4, 1]
    assert data["award_cluster"].tolist() == [True, True, True, True, False]


def test_cluster_does_not_mix_suppliers_or_departments():
    rows = [tender(), tender(), tender(supplier="CV Lain"), tender(unit="Dinas Kesehatan")]
    assert not run(rows)["award_cluster"].any()


def test_dominant_supplier_needs_enough_contracts():
    months = [pd.Timestamp(2022, month, 28) for month in range(4, 12)]
    big = [tender(awarded=day, estimate=2000.0, award=1900.0) for day in months[:4]]
    small = [tender(awarded=day, supplier=f"CV Lain {i}") for i, day in enumerate(months[4:])]
    assert run(big + small)["dominant_supplier"].tolist() == [True] * 4 + [False] * 4
    assert not run(big + small[:2])["dominant_supplier"].any()


def test_unknown_department_gets_no_department_flags():
    data = run([tender(unit="") for _ in range(10)])
    assert not data["dominant_supplier"].any()
    assert not data["award_cluster"].any()
