# Red flags in Indonesian government tenders

[![Tests](https://github.com/dannid2312/indonesia-tender-red-flags/actions/workflows/tests.yml/badge.svg)](https://github.com/dannid2312/indonesia-tender-red-flags/actions/workflows/tests.yml)
[![Update data](https://github.com/dannid2312/indonesia-tender-red-flags/actions/workflows/update.yml/badge.svg)](https://github.com/dannid2312/indonesia-tender-red-flags/actions/workflows/update.yml)

[Baca dalam Bahasa Indonesia](README.id.md)

A tool that checks **1.08 million Indonesian government contracts (2014 to 2024)** for five warning signs and explains why
each one was flagged, so that reviewers know where to look first.

**[Open the live app](https://indonesia-tender-red-flags-unxst634zxhbv6qdpylgbu.streamlit.app/)** · **[Read the case
study](https://dannid2312.github.io/projects/tender-red-flags.html)**

![The app, showing how often each flag appears and how it changes over time](docs/app.png)

> A red flag is a reason to ask questions, not evidence of wrongdoing. Supplier names are hidden in the app and its data.

## What I found

These figures use the data collected on 3 August 2026.

- **About 1 in 100 contracts has two or more flags.** That turns 1.08 million contracts into a list of 10,919 to check.
- **13% of contracts were priced at 99.5% or more of the government's own estimate.** The share rose from 12% in 2021 to 17%
  in 2023, but that rise may not be real, because many recent records are incomplete (see [Limits](#limits)).
- **Unusual habits last.** Departments with unusual prices in 2014 to 2018 tended to have them again from 2019 onwards
  (correlation 0.54 to 0.59, against 0.00 for random flags).
- **Domination by one supplier is rare but repeats.** Of 19 departments that had it by 2018, 10 had it again later. Only 1%
  of the others did.

These are lasting habits, not proof of corruption. Testing that would need audit or court results.

## The five flags

| Flag | Rule | Contracts |
|---|---|---|
| Price almost equal to the estimate | At least 99.5% of the estimate | 13.1% |
| Price far below the estimate | Under 80% of the estimate | 6.7% |
| Several awards to one supplier at once | At least 4 from one department within 14 days | 2.3% |
| Awarded unusually fast | Fastest 2% for the same type of purchase and year | 1.2% |
| One supplier dominates | Over half of a department's yearly spending, and at least 4 of 8 or more contracts | 0.1% |

## Do the flags mean anything?

With no audit results to check against, I tested whether each flag finds lasting habits or just noise. I compared 1,891
departments before and after 2019, then repeated it with the flags shuffled at random 50 times.

| Flag | Score | Random score (highest of 50) | Had it by 2018, and again later | Other departments |
|---|---|---|---|---|
| Price far below the estimate | **0.59** | 0.00 (0.04) | 81% | 42% |
| Price almost equal to the estimate | **0.54** | 0.00 (0.06) | 87% | 48% |
| Several awards to one supplier at once | **0.29** | 0.01 (0.07) | 56% | 16% |
| Awarded unusually fast | **0.25** | 0.04 (0.08) | 39% | 20% |
| One supplier dominates | 0.70 | 0.38 (0.42) | 53% (10 of 19) | 1% |

- **A high score can mislead.** "One supplier dominates" is so rare that even random flags score 0.38. The direct count in
  the last two columns is the better evidence for it.
- **Size plays a part.** Larger departments have more chances to get any flag, which explains some of the repeats.
- **The cut-offs are my choice.** Looser or stricter ones change the list from 10,919 contracts to between 4,924 and 20,298.
  The link also changes: for "awarded unusually fast" it nearly disappears (0.03) with a stricter cut-off, so that is the
  weakest flag. The app shows every version I tried.

## Run it

```bash
pip install -r requirements.txt
python run.py
```

This checks the source for new data, rebuilds the results if there is any, and opens the app. Without new data it takes a few
seconds. A full rebuild downloads about 180 MB and takes a minute or two.

To open the app without checking, use `streamlit run app.py`.

## How it stays up to date

- **On GitHub:** a [weekly job](.github/workflows/update.yml) runs the same update and saves any new results here. You can
  also start it by hand from the Actions tab.
- **In the app:** the sidebar shows when the data was collected and whether a newer version is out.
- **Safety check:** if new data has lost more than 5% of the contracts, the update stops and the app keeps what it has.

Indonesia has no open real-time feed of tender results, so this can only be as current as its source, which is collected
about once a month and has few contracts after 2023.

| File | What it does |
|---|---|
| `src/download.py` | Downloads the yearly files that have changed |
| `src/parse.py` | Turns them into one table |
| `src/flags.py` | Cleans the table and adds the flags |
| `src/validate.py` | Tests the flags against random ones |
| `src/sensitivity.py` | Tests looser and stricter cut-offs |
| `src/export_app_data.py` | Makes the small files the app uses |
| `src/update.py` | Runs all of the above when there is new data |

To run the checks: `pip install -r requirements-dev.txt`, then `ruff check .` and `pytest`.

## Limits

- Recent years are incomplete. About 10% of tenders from 2020 and 45% from 2021 to 2023 have no winner recorded, so they
  could not be checked. Be careful when comparing these years with earlier ones. There are only about 2,500 contracts
  from 2024.
- The data does not show how many companies bid, how the winner was chosen, or what happened after the award.
- Direct purchases and e-catalogue orders are not included.
- Many tenders before 2017 do not name the department, so they cannot get the two flags that compare suppliers.
- The source does not clearly describe the estimate field. Winning prices almost never go above it, which fits the official
  estimate (HPS).

## Data and conflicts of interest

The data comes from [Indonesia Corruption Watch, through the OCP Data
Registry](https://data.open-contracting.org/en/publication/101), under the [Open Database License
(ODbL)](https://opendatacommons.org/licenses/odbl/1-0/). The files in `app_data/` are adapted from it and are shared under
the same licence.

Contracts won by private individuals are left out. So are 334 contracts from Indonesia's Corruption Eradication Commission
(KPK), because I work there and am currently on study leave. This is a personal project, uses only public data, and does
not represent KPK.
