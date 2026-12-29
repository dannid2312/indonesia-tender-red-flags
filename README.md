# Red flags in Indonesian government tenders

A tool that checks **1.08 million Indonesian government contracts (2014 to 2024)** for five warning signs and explains why
each one was flagged, so that reviewers know where to look first.

**[Open the live app](https://indonesia-tender-red-flags-unxst634zxhbv6qdpylgbu.streamlit.app/)**

![The app, showing how often each flag appears and how it changes over time](docs/app.png)

> A red flag is a reason to ask questions, not evidence of wrongdoing. Supplier names are hidden in the app and its data.

## What I found

These figures use the data collected on 3 August 2026.

- **About 1 in 100 contracts has two or more flags.** That turns 1.08 million contracts into a list of 10,919 to check.
- **13% of contracts were priced at 99.5% or more of the government's own estimate.** The share rose from 12% in 2021 to 17%
  in 2023, but that rise may not be real, because many recent records are incomplete (see [Limits](#limits)).
- **Pricing habits last.** Departments with unusual prices in 2014 to 2018 tended to have them again from 2019 onwards
  (correlation 0.54 to 0.59, against about 0 when the flags are shuffled at random).
- **One flag is weaker than it looks.** "One supplier dominates" scores 0.70, but random flags also score 0.41, because it is
  so rare.

These are lasting habits, not proof of corruption. Testing that would need audit or court results.

## The five flags

| Flag | Rule | Contracts |
|---|---|---|
| Price almost equal to the estimate | At least 99.5% of the estimate | 13.1% |
| Price far below the estimate | Under 80% of the estimate | 6.7% |
| Several awards to one supplier at once | At least 4 from one department within 14 days | 2.3% |
| Awarded unusually fast | Fastest 2% for the same type of purchase and year | 1.2% |
| One supplier dominates | Over half of a department's yearly spending, and at least 4 of 8 or more contracts | 0.1% |

The limits are my own choices and are easy to change at the top of `src/flags.py`.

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
| `src/export_app_data.py` | Makes the small files the app uses |
| `src/update.py` | Runs all of the above when there is new data |

To run the tests: `pip install -r requirements-dev.txt`, then `pytest`.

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
