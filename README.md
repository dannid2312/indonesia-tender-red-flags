# Red flags in Indonesian government tenders

A tool that checks **1.07 million Indonesian government contracts (2014 to 2023)** for five warning signs and explains why
each one was flagged, so that reviewers know where to look first.

![The app, showing how often each flag appears and how it changes over time](docs/app.png)

> A red flag is a reason to ask questions, not evidence of wrongdoing. Supplier names are hidden in the app and its data.

## What I found

- **About 1 in 100 contracts has two or more flags.** That turns 1.07 million contracts into a list of 10,913 to check.
- **13% of contracts were priced at 99.5% or more of the government's own estimate.** The share rose from 12% in 2021 to 17%
  in 2023, but that rise may not be real, because many recent records are incomplete (see [Limits](#limits)).
- **Pricing habits last.** Departments with unusual prices in 2014 to 2018 usually had them again in 2019 to 2023
  (correlation 0.54 to 0.59, against about 0 when the flags are shuffled at random).
- **One flag is weaker than it looks.** "One supplier dominates" scores 0.71, but random flags also score 0.41, because it is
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

## Run the app

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app's data is included. To rebuild it from the source (about 180 MB to download):

```bash
python src/download.py           # Get the raw data
python src/parse.py              # Turn it into one table
python src/flags.py              # Clean it and add the flags
python src/export_app_data.py    # Make the app's files
python src/validate.py           # Test the flags against random ones
```

To run the tests: `pip install -r requirements-dev.txt`, then `pytest`.

## Limits

- Recent years are incomplete. About 10% of tenders from 2020 and 45% from 2021 to 2023 have no winner recorded, so they
  could not be checked. Be careful when comparing these years with earlier ones.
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

Contracts won by private individuals are left out. So are 309 contracts from Indonesia's Corruption Eradication Commission
(KPK), because I have worked there. This is a personal project, uses only public data, and does not represent KPK.
