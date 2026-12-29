"""Explore Indonesian government tenders that look unusual."""

import json
from datetime import date
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from src.download import published_version
from src.flags import FLAGS

DATA = Path(__file__).parent / "app_data"
REPO = "https://github.com/dannid2312/indonesia-tender-red-flags"
BLUE, GREY, INK = "#257de0", "#9aa3ad", "#191919"
MIN_YEAR_CONTRACTS = 10_000  # years with fewer in the whole data are left off the trend chart

st.set_page_config(page_title="Indonesian Tender Red Flags", page_icon=":material/flag:",
                   layout="wide")  # fmt: skip
st.html(
    "<style>.block-container {padding-top: 2.5rem; max-width: 1240px;}"
    "[data-testid='stMetricValue'] {font-size: 1.6rem; font-weight: 600;}</style>"
)


@st.cache_data
def load(version):
    """Load the app's files. A new version of source.json clears the cached copy."""
    return (
        pd.read_parquet(DATA / "contracts.parquet"),
        pd.read_parquet(DATA / "summary.parquet"),
        pd.read_csv(DATA / "persistence.csv"),
        pd.read_csv(DATA / "sensitivity.csv"),
    )


@st.cache_data(ttl="12h", show_spinner=False)
def newer_data_exists(files):
    """Ask the source whether it has newer data. Returns None if it cannot be reached."""
    newest = max(files)
    try:
        if published_version(newest, timeout=5) != files[newest]:
            return True
        return any(
            published_version(year, timeout=5)
            for year in range(int(newest) + 1, date.today().year + 1)
        )
    except OSError:
        return None


def rupiah(amount):
    for size, name in ((1e12, "trillion"), (1e9, "billion")):
        if amount >= size:
            return f"Rp{amount / size:,.{0 if amount >= 100 * size else 1}f} {name}"
    return f"Rp{amount / 1e6:,.0f} million"


def day(text):
    value = date.fromisoformat(text)
    return f"{value.day} {value:%B %Y}"


def incomplete_years(shares):
    """Describe the years where many tenders have no winner recorded."""
    return ", ".join(f"{share:.0%} in {year}" for year, share in shares.items() if share > 0.05)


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
            f"among the fastest 2% for this type of purchase in {row.year}."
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


source_text = (DATA / "source.json").read_text()
source = json.loads(source_text)
contracts, summary, persistence, sensitivity = load(source_text)
first, last = int(summary.year.min()), int(summary.year.max())

with st.sidebar:
    st.header("Filters")
    years = st.slider("Year awarded", first, last, (first, last))
    category = st.selectbox("Type of purchase", ["All", *sorted(summary.category.unique())])
    level = st.selectbox("Level of government", ["All", *sorted(summary.level.unique())])
    st.divider()
    st.subheader("Data")
    newer = newer_data_exists(source["files"])
    if newer:
        st.badge("Newer data available", icon=":material/update:", color="orange")
    elif newer is None:
        st.badge("Could not check for updates", icon=":material/cloud_off:", color="gray")
    else:
        st.badge("Latest published data", icon=":material/check:", color="green")
    st.caption(
        f"Collected {day(source['collected'])}  \nLatest contract {day(source['latest_award'])}"
    )
    st.caption(
        "Source: [Indonesia Corruption Watch, OCP Data Registry]"
        f"(https://data.open-contracting.org/en/publication/101)  \n[Code on GitHub]({REPO})"
    )


def apply_filters(frame):
    frame = frame[frame.year.between(*years)]
    if category != "All":
        frame = frame[frame.category == category]
    if level != "All":
        frame = frame[frame.level == level]
    return frame


st.title("Red flags in Indonesian government tenders")
st.markdown(
    "Which public contracts deserve a second look? Every contract is checked for five warning "
    "signs, and every result is explained."
)

totals, shown = apply_filters(summary), apply_filters(contracts)
if totals.empty:
    st.warning("No contracts match these filters.")
    st.stop()

count = int(totals.contracts.sum())
a, b, c, d = st.columns(4)
a.metric("Contracts checked", f"{count:,}", border=True)
b.metric("Total value", rupiah(totals.value.sum()), border=True)
c.metric("With two or more flags", f"{len(shown):,}", border=True)
d.metric("Share of contracts", f"{len(shown) / count:.1%}", border=True)
st.caption(
    "**A red flag is a reason to ask questions, not evidence of wrongdoing.** Many flagged "
    "contracts will have an ordinary explanation, so supplier names are replaced with codes."
)

browse, patterns, trust, method = st.tabs(
    ["Contracts to check", "Patterns", "Do the flags work?", "Method and limits"]
)

with browse:
    left, right = st.columns([3, 2])
    search = left.text_input(
        "Search", placeholder="Contract title, buyer or department", icon=":material/search:"
    )
    wanted = right.multiselect(
        "Must have these flags", list(FLAGS), format_func=FLAGS.get, placeholder="Any"
    )
    table = shown
    if search:
        text = table.title + " " + table.buyer + " " + table.unit
        table = table[text.str.contains(search, case=False, regex=False)]
    for flag in wanted:
        table = table[table[flag]]
    if table.empty:
        st.info("No contracts match. Try removing a filter.")
    else:
        table = table.reset_index(drop=True)
        limit = " The first 1,000 are shown." if len(table) > 1000 else ""
        st.caption(f"{len(table):,} contracts, most flags first.{limit} Select a row to see why.")
        view = table.head(1000).assign(
            award=lambda t: t.award / 1e6,
            price=lambda t: t.price_ratio * 100,
            awarded=lambda t: t.awarded.dt.date,
        )[["flag_count", "title", "buyer", "award", "price", "awarded"]]
        event = st.dataframe(
            view,
            hide_index=True,
            width="stretch",
            height=360,
            on_select="rerun",
            selection_mode="single-row",
            column_config={
                "flag_count": st.column_config.NumberColumn("Flags", width=60),
                "title": st.column_config.TextColumn("Contract", width=310),
                "buyer": st.column_config.TextColumn("Buyer", width=220),
                "award": st.column_config.NumberColumn("Price (Rp million)", format="localized",
                                                       step=1, width=130),  # fmt: skip
                "price": st.column_config.NumberColumn("% of estimate", format="%.1f%%",
                                                       width=105),  # fmt: skip
                "awarded": st.column_config.DateColumn("Awarded", format="D MMM YYYY", width=105),
            },
        )
        st.download_button(
            "Download this list (CSV)",
            data=lambda: table.to_csv(index=False).encode("utf-8-sig"),
            file_name="flagged_contracts.csv",
            mime="text/csv",
            icon=":material/download:",
            on_click="ignore",
        )
        picked = [index for index in event.selection.rows if index < len(table)]
        if picked:
            row = table.iloc[picked[0]]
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
        y=alt.Y("flag:N", sort="-x", title=None,
                axis=alt.Axis(labelLimit=300, ticks=False, domain=False)),
        tooltip=[alt.Tooltip("flag:N", title="Flag"),
                 alt.Tooltip("rate:Q", title="Share of contracts", format=".2%")],
    )  # fmt: skip
    bars = base.mark_bar(color=BLUE, size=18, cornerRadiusEnd=4)
    labels = base.mark_text(align="left", dx=6, color=INK).encode(
        text=alt.Text("rate:Q", format=".1%")
    )
    st.altair_chart((bars + labels).properties(height=210), width="stretch")

    st.subheader("How one flag changes over time")
    chosen = st.selectbox("Flag", list(FLAGS), format_func=FLAGS.get)
    yearly = totals.groupby("year", as_index=False)[["contracts", chosen]].sum()
    whole_years = summary.groupby("year").contracts.sum()
    yearly = yearly[yearly.year.map(whole_years) >= MIN_YEAR_CONTRACTS]
    yearly["rate"] = yearly[chosen] / yearly.contracts
    if yearly.empty:
        st.info("The years you chose have too few contracts to show a trend.")
    else:
        line = alt.Chart(yearly).encode(
            x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("rate:Q", title="Share of contracts", scale=alt.Scale(zero=True),
                    axis=alt.Axis(format=".1%", tickCount=4)),
            tooltip=[alt.Tooltip("year:O", title="Year"),
                     alt.Tooltip("rate:Q", title="Share flagged", format=".2%"),
                     alt.Tooltip("contracts:Q", title="Contracts", format=",")],
        )  # fmt: skip
        st.altair_chart(
            line.mark_line(
                color=BLUE, strokeWidth=2, point=alt.OverlayMarkDef(size=70, color=BLUE)
            ).properties(height=260),
            width="stretch",
        )
        st.caption(
            "Recent years are incomplete, so changes from 2020 onwards may not be real. "
            f"Years with fewer than {MIN_YEAR_CONTRACTS:,} contracts in the data are left out."
        )

with trust:
    st.subheader("Real patterns, or just noise?")
    st.markdown(
        "If the flags were random, a department with many in 2014 to 2018 would be no more likely "
        f"to have many from 2019 onwards. I compared {persistence.departments.max():,} "
        "departments across the two periods, allowing for what they buy and when. A score of 0 "
        "means no link and 1 means a perfect link. The random score is the average of 50 shuffles."
    )
    scores = persistence.melt("flag", ["score", "random"], "kind", "value")
    scores["kind"] = scores.kind.map({"score": "Real flags", "random": "Random flags"})
    order = persistence.sort_values("score", ascending=False).flag.tolist()
    axis = alt.Y("flag:N", sort=order, title=None,
                 axis=alt.Axis(labelLimit=300, ticks=False, domain=False))  # fmt: skip
    gap = alt.Chart(persistence).mark_rule(color="#d5dae0", strokeWidth=3).encode(
        x="random:Q", x2="score:Q", y=axis
    )  # fmt: skip
    dots = alt.Chart(scores).mark_circle(size=150, opacity=1).encode(
        x=alt.X("value:Q", title="Score", axis=alt.Axis(tickCount=5, format=".1f"),
                scale=alt.Scale(domain=[-0.05, 0.8], nice=False)),
        y=axis,
        color=alt.Color("kind:N", title=None, legend=alt.Legend(orient="top"),
                        scale=alt.Scale(domain=["Real flags", "Random flags"],
                                        range=[BLUE, GREY])),
        tooltip=[alt.Tooltip("flag:N", title="Flag"), alt.Tooltip("kind:N", title="Type"),
                 alt.Tooltip("value:Q", title="Score", format=".2f")],
    )  # fmt: skip
    st.altair_chart((gap + dots).properties(height=270), width="stretch")
    st.markdown("**Did the same departments get the flag again?**")
    repeats = persistence.assign(
        again=persistence.had_it_again / persistence.had_it * 100,
        others=persistence.others_later * 100,
    )
    st.dataframe(
        repeats[["flag", "had_it", "again", "others"]],
        hide_index=True,
        column_config={
            "flag": "Flag",
            "had_it": st.column_config.NumberColumn("Departments with it by 2018",
                                                    format="localized"),
            "again": st.column_config.NumberColumn("Had it again later", format="%.0f%%"),
            "others": st.column_config.NumberColumn("Other departments", format="%.0f%%"),
        },
    )
    dominant = persistence.set_index("flag").loc["One supplier dominates"]
    st.markdown(
        "- **The two price flags are the most reliable.** They have the clearest gap between real "
        "and random.\n"
        f"- **\"One supplier dominates\" is rare but repeats.** Even random flags score "
        f"{dominant.random:.2f} here, so its high score is misleading. The direct count is "
        f"clearer: {dominant.had_it_again:.0f} of {dominant.had_it:.0f} departments had it again.\n"
        "- **The speed flag is the weakest.** Its link nearly disappears with a stricter cut-off."
        "\n\n"
        "Larger departments have more chances to get any flag, which explains part of the repeats. "
        "These tests show lasting habits. They do **not** show that the habits are corrupt. That "
        "would need audit or court results to compare against."
    )
    st.subheader("What if the cut-offs were different?")
    st.markdown(
        "I chose the cut-offs, so I tested a looser and a stricter one for each flag. The list of "
        f"contracts to check would range from {sensitivity.two_or_more.min():,} to "
        f"{sensitivity.two_or_more.max():,}."
    )
    st.dataframe(
        sensitivity.assign(share=sensitivity.share * 100)[
            ["flag", "rule", "chosen", "share", "score", "two_or_more"]
        ],
        hide_index=True,
        height=563,
        column_config={
            "flag": "Flag",
            "rule": "Cut-off",
            "chosen": st.column_config.CheckboxColumn("Used"),
            "share": st.column_config.NumberColumn("Contracts flagged", format="%.1f%%"),
            "score": st.column_config.NumberColumn("Score", format="%.2f"),
            "two_or_more": st.column_config.NumberColumn("With two or more flags",
                                                         format="localized"),  # fmt: skip
        },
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
    st.subheader("How current the data is")
    st.markdown(
        "Indonesia has no open real-time feed of tender results. This tool uses the newest open "
        f"copy, collected on {day(source['collected'])}, and checks for a newer one. That copy "
        "has few contracts after 2023."
    )
    st.subheader("What it cannot see")
    st.markdown(
        "- Tenders with no winner recorded, which could not be checked: "
        f"{incomplete_years(source['no_winner'])}.\n"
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
        "author works there and is currently on study leave. This is a personal project and does "
        "not represent KPK."
    )
