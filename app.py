"""Explore Indonesian government tenders that look unusual."""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA = Path(__file__).parent / "app_data"
BLUE = "#257de0"
FLAGS = {
    "near_estimate": "Price almost equal to the estimate",
    "low_price": "Price far below the estimate",
    "fast_award": "Awarded unusually fast",
    "dominant_supplier": "One supplier dominates",
    "award_cluster": "Several awards to one supplier at once",
}

st.set_page_config(page_title="Indonesian tender red flags", page_icon="🔎", layout="wide")


@st.cache_data
def load():
    return (
        pd.read_parquet(DATA / "contracts.parquet"),
        pd.read_parquet(DATA / "summary.parquet"),
        pd.read_csv(DATA / "persistence.csv"),
    )


def rupiah(amount):
    if amount >= 1e12:
        return f"Rp{amount / 1e12:,.1f} trillion"
    if amount >= 1e9:
        return f"Rp{amount / 1e9:,.1f} billion"
    return f"Rp{amount / 1e6:,.0f} million"


def reasons(row):
    """Explain each flag on a contract in plain words."""
    found = []
    if row.near_estimate:
        found.append(
            f"The price was **{row.price_ratio:.2%} of the government's own estimate**. "
            "Bidders who compete usually come in lower."
        )
    if row.low_price:
        found.append(
            f"The price was only **{row.price_ratio:.0%} of the estimate**. "
            "The estimate may have been too high, or the work may be hard to deliver at that price."
        )
    if row.fast_award:
        found.append(
            f"The winner was chosen **{row.days_to_award} days** after the tender was published, "
            f"among the fastest 2% for {row.category.lower()} in {row.year}."
        )
    if row.dominant_supplier:
        found.append(
            f"This supplier won **{row.supplier_wins} of the department's {row.unit_contracts} "
            f"contracts** in {row.year}, worth {row.supplier_share:.0%} of its spending."
        )
    if row.award_cluster:
        found.append(
            f"The same supplier got **{row.cluster_size} contracts from this department "
            "within two weeks**. One large job may have been split up."
        )
    return found


contracts, summary, persistence = load()

st.title("Red flags in Indonesian government tenders")
st.markdown(
    "Which public contracts deserve a second look? This tool checks tenders from **2014 to 2023** "
    "for five warning signs and explains every result."
)
st.info(
    "A red flag is a reason to ask questions, **not evidence of wrongdoing**. Most flagged "
    "contracts will have an ordinary explanation. Supplier names are hidden for this reason.",
    icon="ℹ️",
)

one, two, three = st.columns(3)
first, last = int(summary.year.min()), int(summary.year.max())
years = one.slider("Year awarded", first, last, (first, last))
category = two.selectbox("Type of purchase", ["All", *sorted(summary.category.unique())])
level = three.selectbox("Level of government", ["All", *sorted(summary.level.unique())])


def apply_filters(frame):
    frame = frame[frame.year.between(*years)]
    if category != "All":
        frame = frame[frame.category == category]
    if level != "All":
        frame = frame[frame.level == level]
    return frame


totals, shown = apply_filters(summary), apply_filters(contracts)
if totals.empty:
    st.warning("No contracts match these filters.")
    st.stop()

count = int(totals.contracts.sum())
a, b, c = st.columns(3)
a.metric("Contracts checked", f"{count:,}")
b.metric("Total value", rupiah(totals.value.sum()))
c.metric("With two or more flags", f"{len(shown):,}", f"{len(shown) / count:.1%} of contracts",
         delta_color="off", delta_arrow="off")  # fmt: skip

browse, patterns, trust, method = st.tabs(
    ["Contracts to check", "Patterns", "Do the flags work?", "How it works"]
)

with browse:
    left, right = st.columns([2, 1])
    search = left.text_input("Search by title, buyer or department")
    wanted = right.multiselect("Must have these flags", list(FLAGS), format_func=FLAGS.get)
    table = shown
    if search:
        text = table.title + " " + table.buyer + " " + table.unit
        table = table[text.str.contains(search, case=False, regex=False)]
    for flag in wanted:
        table = table[table[flag]]
    if table.empty:
        st.write("No contracts match. Try removing a filter.")
    else:
        st.caption(f"{len(table):,} contracts, most flags first. Select a row to see why.")
        table = table.reset_index(drop=True)
        view = table.assign(
            award=table.award / 1e6, price=table.price_ratio * 100, awarded=table.awarded.dt.date
        )[["flag_count", "title", "buyer", "unit", "award", "price", "awarded"]]
        event = st.dataframe(
            view.head(1000),
            hide_index=True,
            width="stretch",
            height=360,
            on_select="rerun",
            selection_mode="single-row",
            column_config={
                "flag_count": st.column_config.NumberColumn("Flags", width="small"),
                "title": st.column_config.TextColumn("Contract", width=300),
                "buyer": st.column_config.TextColumn("Buyer", width=210),
                "unit": st.column_config.TextColumn("Department", width=165),
                "award": st.column_config.NumberColumn("Price (Rp million)", format="localized",
                                                       step=1),  # fmt: skip
                "price": st.column_config.NumberColumn("% of estimate", format="%.1f%%"),
                "awarded": "Awarded",
            },
        )
        if len(table) > 1000:
            st.caption("Showing the first 1,000. Use the filters to narrow the list.")
        picked = event.selection.rows if event else []
        row = table.iloc[picked[0] if picked else 0]
        with st.container(border=True):
            st.subheader(row.title)
            st.caption(f"{row.buyer} · {row.unit} · {row.supplier} · Tender ID {row.tender_id}")
            x, y, z = st.columns(3)
            x.metric("Estimate", rupiah(row.estimate))
            y.metric("Price", rupiah(row.award))
            z.metric("Published to awarded", f"{row.days_to_award} days")
            st.markdown("**Why it was flagged**")
            st.markdown("\n".join(f"- {reason}" for reason in reasons(row)))

with patterns:
    rates = pd.DataFrame(
        {"flag": list(FLAGS.values()), "rate": [totals[f].sum() / count for f in FLAGS]}
    )
    st.subheader("How often each flag appears")
    base = alt.Chart(rates).encode(
        x=alt.X("rate:Q", axis=None),
        y=alt.Y("flag:N", sort="-x", title=None, axis=alt.Axis(labelLimit=300, ticks=False)),
        tooltip=[alt.Tooltip("flag:N", title="Flag"),
                 alt.Tooltip("rate:Q", title="Share of contracts", format=".2%")],
    )  # fmt: skip
    bars = base.mark_bar(color=BLUE, size=18, cornerRadiusEnd=4)
    labels = base.mark_text(align="left", dx=6, color="#191919").encode(
        text=alt.Text("rate:Q", format=".1%")
    )
    st.altair_chart((bars + labels).properties(height=210), width="stretch")

    st.subheader("How one flag changes over time")
    chosen = st.selectbox("Flag", list(FLAGS), format_func=FLAGS.get)
    yearly = totals.groupby("year", as_index=False)[["contracts", chosen]].sum()
    yearly["rate"] = yearly[chosen] / yearly.contracts
    line = alt.Chart(yearly).encode(
        x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("rate:Q", title="Share of contracts", axis=alt.Axis(format=".1%", tickCount=4),
                scale=alt.Scale(zero=True)),
        tooltip=[alt.Tooltip("year:O", title="Year"),
                 alt.Tooltip("rate:Q", title="Share flagged", format=".2%"),
                 alt.Tooltip("contracts:Q", title="Contracts", format=",")],
    )  # fmt: skip
    if years[1] >= 2020:
        st.caption(
            "Many records from 2020 onwards are incomplete, so changes in those years may not be real."
        )
    st.altair_chart(
        line.mark_line(color=BLUE, strokeWidth=2, point=alt.OverlayMarkDef(size=70, color=BLUE))
        .properties(height=260),
        width="stretch",
    )  # fmt: skip

with trust:
    st.subheader("Real patterns, or just noise?")
    st.markdown(
        "If the flags were random, a department with many in 2014 to 2018 would be no more likely "
        f"to have many in 2019 to 2023. I compared {persistence.departments.max():,} departments across the two periods, "
        "allowing for what they buy and when. A score of 0 means no link and 1 means a "
        "perfect link."
    )
    st.dataframe(
        persistence[["flag", "score", "random"]],
        hide_index=True,
        column_config={
            "flag": "Flag",
            "score": st.column_config.NumberColumn("Score", format="%.2f"),
            "random": st.column_config.NumberColumn("Score if flags were random", format="%.2f"),
        },
    )
    dominant = persistence.set_index("flag").random["One supplier dominates"]
    st.markdown(
        "- **The two price flags are the most reliable.** Departments keep the same pricing "
        "pattern for years, far beyond chance.\n"
        "- **The speed and clustering flags are weaker**, but still better than random.\n"
        "- **Be careful with \"one supplier dominates\".** It is so rare that even random flags "
        f"score {dominant:.2f}, so much of its high score means nothing.\n\n"
        "This shows the flags find lasting habits. It does **not** show that those habits are "
        "corrupt. That would need audit or court results to compare against."
    )

with method:
    st.subheader("The five flags")
    st.markdown(
        "| Flag | Rule |\n|---|---|\n"
        "| Price almost equal to the estimate | Price is at least 99.5% of the estimate |\n"
        "| Price far below the estimate | Price is under 80% of the estimate |\n"
        "| Awarded unusually fast | Fastest 2% for the same type of purchase and year |\n"
        "| One supplier dominates | Won over half of a department's spending in a year, with at "
        "least 4 of 8 or more contracts |\n"
        "| Several awards to one supplier at once | At least 4 contracts from one department "
        "within 14 days |\n"
    )
    st.subheader("What it cannot see")
    st.markdown(
        "- Tenders with no winner recorded: about 10% from 2020 and 45% from 2021 to 2023. "
        "Be careful when comparing these years with earlier ones.\n"
        "- How many companies bid, or how the winner was chosen. The data does not include it.\n"
        "- What happened after the award, such as price increases or unfinished work.\n"
        "- Direct purchases and e-catalogue orders that never went to tender.\n"
        "- The department, for many tenders before 2017. Those cannot get the last two flags.\n"
        "- The estimate is read from a field the source does not describe clearly. Winning prices "
        "almost never go above it, which fits the official estimate (HPS)."
    )
    st.subheader("Data and fairness")
    st.markdown(
        "Tender data from [Indonesia Corruption Watch, through the OCP Data Registry]"
        "(https://data.open-contracting.org/en/publication/101), under the "
        "[ODbL licence](https://opendatacommons.org/licenses/odbl/1-0/). Supplier names are "
        "replaced with codes, and contracts won by private individuals are left out. Contracts "
        "from Indonesia's Corruption Eradication Commission (KPK) are also left out, because the "
        "author has worked there. This is a personal project and does not represent KPK."
    )
