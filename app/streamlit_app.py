"""Streamlit report for the REFIT washing-machine disaggregation project.

A read-only walk-through of the project: data, cleaning, EDA, model, results, limits.
There is deliberately NO prediction feature. Everything shown comes from the committed
documents (README, DATA, RESULTS, Recommendation), the exported plots in results/ and the
small training logs in models/. The large REFIT data files are not needed.
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
MODELS = ROOT / "models"
NB_HTML = Path(__file__).resolve().parent / "notebooks_html"
NB_DIR = ROOT / "notebooks"
REPO_URL = "https://github.com/Devashish-Rawat1/REFIT_Disaggregation_Assignment"

st.set_page_config(page_title="REFIT washing-machine disaggregation", page_icon="🧺", layout="wide")

TEAL, ORANGE, GREY = "#0A6E68", "#E8833A", "#8A8F98"


def show_image(name: str, caption: str | None = None) -> None:
    path = RES / name
    if path.exists():
        st.image(str(path), caption=caption, width="stretch")
    else:
        st.warning(f"Plot not found: results/{name}")


def table(rows: list[dict], index: str | None = None) -> None:
    df = pd.DataFrame(rows)
    if index:
        df = df.set_index(index)
    st.dataframe(df, width="stretch")


# --------------------------------------------------------------------------- pages
def page_overview() -> None:
    st.title("🧺 REFIT washing-machine disaggregation")
    st.markdown(
        "Can we tell **when a washing machine runs, and how much power it draws, from the "
        "whole-house (aggregate) power alone** at 1-minute resolution? This project cleans "
        "the public REFIT smart-home data, studies how washing machines are used in six UK "
        "households, and builds and tests models that estimate the washing-machine power "
        "from the aggregate for one household (House 1)."
    )
    st.info(
        "This app is a **read-only report** of the finished analysis: what was done, why, and what "
        "came out. It has no live prediction feature."
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Households studied (EDA)", "6")
    c2.metric("Detected wash cycles", "2,277")
    c3.metric("Usable House 1 minutes", "790,334")
    c4.metric("Best test RMSE", "93.9 W", delta="vs 134.6 W always-off", delta_color="off")

    st.subheader("The project in four steps")
    table(
        [
            {"Step": "1. Understand the raw data", "Notebook": "01_understanding_data",
             "What happens": "Find the problems in the raw House 1 files: unsorted rows, duplicates, overlapping parts, gaps, glitch values, frozen readings. Nothing is changed."},
            {"Step": "2. Clean it", "Notebook": "02_cleaning",
             "What happens": "Turn the two raw files into one clean 1-minute table, with before/after plots."},
            {"Step": "3. Explore washing machines", "Notebook": "03_washing_machine_eda",
             "What happens": "Define a wash cycle by a rule, then study duration, energy, hour of day and weekday across six households."},
            {"Step": "4. Estimate power from the aggregate", "Notebook": "04_washing_machine_disaggregation",
             "What happens": "Always-off baseline, Ridge, Random Forest, XGBoost, LightGBM (and a BiLSTM comparison), chronological split, failure analysis."},
        ],
        index="Step",
    )

    st.subheader("Headline findings")
    st.markdown(
        """
- **Data needs real cleaning.** Raw House 1 had 14.7% repeated timestamps, two overlapping files, sensor glitches (e.g. a 32,767 W reading) and loggers that froze for hours. About 13% of House 1's minutes have no usable reading.
- **Washing-machine use differs a lot between homes**: 3.5 to 10.8 cycles per week, median cycle 34 to 102 minutes and 249 to 703 Wh. No reliable weekday or hour-of-day pattern emerges from six households.
- **The tuned Random Forest was the best model on RMSE** (93.9 W against 134.6 W for predicting "always off"), finds 68 of 75 heating bursts, and overestimates the test energy by about 15%.
- **But it is not a precise meter.** Always-off still has the lowest MAE; precision is only 0.18, because other loads of about 2.5 kW look like the washing-machine heater; and the power *shape* inside a cycle is not reproduced.
- **Suitable use:** an approximate customer-insight pilot (when and how often the machine runs). **Not suitable** for billing or per-cycle energy accounting.
        """
    )
    st.caption(
        "Use the sidebar to move through the report. Dataset: REFIT, 20 UK households, 2013 to 2015 "
        "(Murray et al., 2015; citation on the last page)."
    )


def page_data() -> None:
    st.title("Data: coverage, quality and cleaning")
    st.markdown(
        "REFIT has 20 UK households (Houses 1 to 21, no House 14), recorded in 2013 to 2015. Each house has an "
        "aggregate (whole-house) sensor and 9 appliance monitors measuring active power in watts every 6 to 8 seconds."
    )

    t1, t2, t3, t4 = st.tabs(["Raw vs cleaned data", "Problems found (House 1)", "Cleaning pipeline", "Decisions & concerns"])

    with t1:
        table(
            [
                {"": "Files", "RAW (REFIT_RAW_081116)": "Two per house: Part1 (unavailable sensor = 0) and Part2 (unavailable = NaN)",
                 "Official CLEAN (CLEAN_REFIT_081116)": "One file per house, plus an Issues column"},
                {"": "Corrections", "RAW (REFIT_RAW_081116)": "None",
                 "Official CLEAN (CLEAN_REFIT_081116)": "Daylight-saving fixed, NaN forward-filled, appliance readings above 4,000 W replaced by 0, columns re-aligned, Issues = 1 when appliances sum to more than the aggregate"},
                {"": "Used for", "RAW (REFIT_RAW_081116)": "Cleaning exercise on House 1 (notebooks 1 and 2)",
                 "Official CLEAN (CLEAN_REFIT_081116)": "EDA and the model (notebooks 3 and 4)"},
            ],
            index="",
        )
        st.caption("The raw and clean files are only read, never modified.")

    with t2:
        table(
            [
                {"": "Rows", "Part 1": "4,377,877", "Part 2": "4,140,886"},
                {"": "First / last timestamp", "Part 1": "2013-10-09 14:06 / 2014-10-01 01:27", "Part 2": "2014-06-27 21:57 / 2015-07-10 11:56"},
                {"": "In time order", "Part 1": "No (goes back in time twice)", "Part 2": "Yes"},
                {"": "Rows repeating an earlier timestamp", "Part 1": "645,514 (14.7%): 595,935 exact copies, 49,579 with different values", "Part 2": "0"},
                {"": "Missing values", "Part 1": "None (0 is used instead)", "Part 2": "NaN in 4.56% of aggregate rows up to 46.17% (electric heater); 12.01% for the washing machine"},
            ],
            index="",
        )
        st.markdown(
            """
- **Overlap.** The parts overlap for 95 days and record the same measurements, so stacking them would double count. One source is used per period.
- **Order.** Part 1 steps back twice (27 Oct 2013 clock change, and one row 1 s early on 15 Aug 2014). Sorting fixes both.
- **Gaps.** Most are short; the longest is about 41.6 days (2014-01-24 to 2014-03-06). One gap of exactly 1 hour per part is the clocks changing.
- **0 or NaN?** In Part 1 a `0` can mean "off" or "sensor unavailable"; the two cannot be told apart.
- **Glitch values.** 3,949 appliance readings are above 4,000 W, mostly powers of two (8192, 4096, 16384, 32767), which looks like a sensor or radio glitch (my interpretation).
- **High aggregate.** About 10,000 aggregate rows per part are above 10 kW. They look like real loads, so the aggregate is **not** capped.
- **Frozen readings.** 18 stretches of 30+ minutes on the aggregate keep exactly one value. The longest is 1,252 minutes at 227 W. On 2015-02-08 the aggregate sat at 12,505 W for almost 3 hours: the logger froze.
            """
        )

    with t3:
        table(
            [
                {"Step": "Parse and combine", "Rule": "Part 1 up to its last timestamp, Part 2 only after it", "Count": "8,518,763 rows loaded; 945,403 Part 2 rows dropped in the overlap; 3,195,483 kept"},
                {"Step": "Sort", "Rule": "By time, stable", "Count": "2 backward steps fixed"},
                {"Step": "Exact duplicates", "Rule": "Dropped", "Count": "595,935"},
                {"Step": "Same timestamp, different values", "Rule": "Keep the last row", "Count": "49,579"},
                {"Step": "Implausible appliance readings", "Rule": "Above 4,000 W set to NaN (appliances only)", "Count": "3,457 of 59.2 M readings (0.01%)"},
                {"Step": "Resample", "Rule": "1-minute mean; minute with no reading = NaN", "Count": "920,031 minutes"},
                {"Step": "Short gaps", "Rule": "Filled with the last value only if the whole gap is 5 min or less", "Count": "806 aggregate minutes (0.09%)"},
                {"Step": "Long outages", "Rule": "Not filled, flagged gap", "Count": "121,416 aggregate minutes (13.20%)"},
                {"Step": "Suspected frozen readings", "Rule": "30+ min with every channel unchanged: flagged only", "Count": "1,023 minutes (0.11%)"},
            ],
            index="Step",
        )

        gaps = pd.DataFrame(
            {"Gap length": ["1 to 5 min", "6 to 15 min", "16 to 60 min", "over 1 hour"],
             "Number of gaps": [489, 342, 43, 24],
             "Total minutes": [806, 3938, 1239, 116239]}
        )
        left, right = st.columns([1, 1])
        with left:
            st.markdown("**Gap lengths in the aggregate** (the evidence for the 5-minute choice)")
            st.dataframe(gaps.set_index("Gap length"), width="stretch")
        with right:
            fig = px.bar(gaps, x="Gap length", y="Number of gaps", text="Number of gaps", color_discrete_sequence=[TEAL])
            fig.update_layout(height=260, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, width="stretch")
        st.caption(
            "A plain `ffill(limit=5)` would be wrong: it fills the first 5 minutes of a long gap and leaves the rest empty. "
            "The code measures each missing stretch first and fills it only if the whole stretch is 5 minutes or shorter."
        )

        st.markdown("#### Before and after")
        c1, c2 = st.columns(2)
        with c1:
            show_image("02_before_after_glitch.png", "A 32,767 W washing-machine glitch is removed; the aggregate and fridge keep their shape.")
        with c2:
            show_image("02_before_after_outage.png", "A 21-hour outage stays a break in the line (not filled, flagged).")

        st.markdown("#### What the model actually uses (official cleaned data, House 1)")
        table(
            [
                {"": "Minutes in the 1-minute table", "Minutes": "920,091"},
                {"": "Excluded: no reading (outages, gaps over 5 min)", "Minutes": "115,389"},
                {"": "Excluded: suspected frozen (30+ min flat)", "Minutes": "3,019"},
                {"": "Excluded: a lag/rolling-window feature is incomplete", "Minutes": "11,349"},
                {"": "Usable minutes", "Minutes": "790,334"},
            ],
            index="",
        )

    with t4:
        st.markdown(
            """
**Decisions**
- Appliance readings above 4,000 W are invalid (appliances only); the aggregate is not capped.
- A gap of 5 minutes or less is filled with the last value; a longer gap is never filled.
- A stretch of 30+ minutes with every channel unchanged is a suspected logger stall: flagged in notebook 2, excluded in notebooks 3 and 4.
- Duplicates: exact copies dropped; the last row wins at a repeated timestamp.

**Remaining concerns**
- Thresholds (4,000 W, 5 min, 30 min) are judgement calls; other choices would change the counts a little.
- Frozen detection is conservative: a single frozen sensor or a shorter stall is not detected (372 usable minutes are constant for 10 to 29 minutes and kept).
- Part 1 zeros cannot be split into "off" and "unavailable".
- **The clock.** In the official files the `Time` column equals the UTC timestamp, so it is unclear whether summer hours match the UK clock. The hour-of-day analysis therefore uses winter months only.
- In about 5% of active minutes the washing-machine reading alone is larger than the aggregate. Which sensor is wrong cannot be told.
- The provider's own corrections (forward-fill, 4,000 W to 0) cannot be reversed; only their effect can be checked (79 of 790,334 usable minutes are touched).
            """
        )


def page_eda() -> None:
    st.title("Washing-machine usage (EDA)")
    st.markdown(
        "Before modelling, how do people actually use their washing machines? This section uses the official cleaned "
        "data of **six households**, chosen by a rule (not by hand)."
    )

    t1, t2, t3, t4 = st.tabs(["Households", "What is a cycle?", "Per-household results", "When are machines used?"])

    with t1:
        st.markdown(
            "Houses 4 (two machines), 8 (unverifiable channel), 12 (no channel) and 13 (machine replaced) were excluded; "
            "washer-dryer channels are never used. From the 16 remaining candidates, keep houses with **at least 400 valid days, "
            "200 detected cycles and at most 5% `Issues`-flagged minutes**, then take the six with the least missing data. "
            "The last place was close (House 16: 18.70% missing vs House 10: 18.86%), so the rule decided, not a clear quality gap."
        )
        houses = pd.DataFrame(
            [
                [19, "Appliance2", "2014-03-06 to 2015-06-20", 431, 7.07, 8.65, 0.73, 96.07, 3.85],
                [17, "Appliance4", "2014-03-06 to 2015-06-19", 424, 8.04, 8.65, 1.98, 97.36, 4.01],
                [1, "Appliance5", "2013-10-09 to 2015-07-10", 551, 12.87, 41.60, 0.33, 98.00, 1.81],
                [7, "Appliance5", "2013-11-01 to 2015-07-08", 524, 13.04, 41.60, 0.56, 91.49, 4.06],
                [15, "Appliance3", "2013-12-17 to 2015-07-08", 472, 14.31, 8.65, 0.82, 96.83, 1.40],
                [16, "Appliance5", "2014-01-10 to 2015-07-08", 427, 18.70, 18.32, 1.51, 96.13, 0.81],
            ],
            columns=["House", "Channel", "Period", "Valid days", "% missing", "Longest outage (days)",
                     "% frozen (excluded)", "% off", "% Issues"],
        )
        st.dataframe(houses.set_index("House"), width="stretch")
        st.caption("\"Off\" is the share of minutes with data (≤ 10 W). Frozen stretches are excluded so a filled outage cannot look like an endless cycle.")

    with t2:
        st.markdown(
            """
A minute is **active** above **10 W**; active periods up to **15 minutes** apart are merged (if no data is missing in between); a
detected cycle must reach **1,000 W** at least once. This is a *heuristic*: a "detected cycle" is an event that fits the rule,
not a confirmed washing programme. It can miss genuine cycles (e.g. a programme that never reaches 1,000 W), join two close
washes or cut one in two.
            """
        )
        c1, c2 = st.columns(2)
        with c1:
            show_image("03_power_histogram.png", "90.6% of readings are exactly 0 W; real activity forms a bump at 50 to 200 W and one near 2,000 W.")
        with c2:
            show_image("03_peak_histogram.png", "Peaks split into two groups; the 1,000 W line sits in the gap. 2,277 of 3,008 active periods qualify.")

        st.markdown("**Sensitivity of the rule** (six houses)")
        table(
            [
                {"Merge gap": "5 min", "Peak ≥ 500 W": 2484, "Peak ≥ 1,000 W": 2378, "Peak ≥ 1,500 W": 2299, "Median duration (min)": 62, "Median energy (Wh)": 460},
                {"Merge gap": "15 min (used)", "Peak ≥ 500 W": 2364, "Peak ≥ 1,000 W": 2277, "Peak ≥ 1,500 W": 2199, "Median duration (min)": 64, "Median energy (Wh)": 479},
                {"Merge gap": "30 min", "Peak ≥ 500 W": 2279, "Peak ≥ 1,000 W": 2197, "Peak ≥ 1,500 W": 2120, "Median duration (min)": 66, "Median energy (Wh)": 489},
            ],
            index="Merge gap",
        )
        st.caption("Changing one setting changes the count by at most 4.4%; both together up to +9% / −7%. The conclusions do not hinge on the exact rule, but the counts are not exact.")

    with t3:
        per = pd.DataFrame(
            [
                [1, 551, 376, 4.69, 360, 34, 2327, 322],
                [7, 524, 831, 10.77, 820, 61, 2083, 552],
                [15, 472, 255, 3.53, 246, 93, 2180, 703],
                [16, 427, 311, 4.80, 298, 75, 2051, 639],
                [17, 424, 281, 4.51, 277, 60, 2048, 385],
                [19, 431, 223, 3.51, 218, 102, 1841, 249],
            ],
            columns=["House", "Valid days", "Detected cycles", "Cycles per week", "Complete cycles",
                     "Median duration (min)", "Median peak (W)", "Median energy (Wh)"],
        )
        st.dataframe(per.set_index("House"), width="stretch")
        metric = st.selectbox("Compare households on", ["Cycles per week", "Median duration (min)", "Median energy (Wh)", "Median peak (W)"])
        fig = px.bar(per, x=per["House"].astype(str), y=metric, text=metric, color_discrete_sequence=[TEAL])
        fig.update_layout(xaxis_title="House", height=330, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig, width="stretch")
        st.markdown(
            "The median **peak** is similar everywhere (1,840 to 2,330 W), but **duration** (34 to 102 min) and **energy** (249 to 703 Wh) "
            "differ a lot. Energy does not simply follow duration: House 19 has the longest median duration but the lowest median energy."
        )

        st.markdown("#### One day, and two detected cycles")
        show_image("03_representative_day.png",
                   "House 1, 2014-04-08: two cycles (09:29 to 10:01 and 11:11 to 13:17). The aggregate rises by ≥ 2 kW at the bursts, but other appliances move it too.")
        st.warning("**The washing machine cannot be read from the aggregate by eye**: the aggregate sits at ~2.5 kW from 10:35 to 11:03 while the machine is off. That is the disaggregation problem.")
        c1, c2 = st.columns(2)
        with c1:
            show_image("03_example_cycles.png", "Cycle closest to the median in the house with the shortest (House 1) and the longest (House 19) median cycle.")
        with c2:
            show_image("03_cross_house_duration_energy.png", "Duration and energy of complete cycles by house (box = middle 50%, line = median).")

    with t4:
        st.markdown(
            "**Hour of day** uses winter months only (Nov to Feb) because of the unresolved clock offset: 731 cycles."
        )
        show_image("03_hour_of_day.png")
        st.warning(
            "**Caution:** House 7 provides 296 of the 731 winter cycles. The share starting 07:00 to 08:59 is 21% with all houses and "
            "9% without House 7, so the morning peak comes mainly from one household."
        )
        week = pd.DataFrame({"Weekday": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
                             "Cycles per valid day": [0.75, 0.74, 0.82, 0.70, 0.87, 0.93, 0.61]})
        c1, c2 = st.columns([1, 1])
        with c1:
            fig = px.bar(week, x="Weekday", y="Cycles per valid day", text="Cycles per valid day", color_discrete_sequence=[TEAL])
            fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, width="stretch")
        with c2:
            show_image("03_weekday.png")
        st.markdown(
            "Pooled, Saturday is highest and Sunday lowest, but the busiest weekday differs between houses, House 7 contributes about a third "
            "of all cycles, and no uncertainty is shown. **There is no reliable weekday or hour-of-day pattern across six households, and the result should not be generalised.**"
        )
        st.markdown(
            "**The `Issues` flag.** 25.1% of the minutes inside detected cycles are flagged, against 2.6% of all minutes; 2,169 of the 2,277 cycles contain "
            "at least one flagged minute. The flag is noted, not used to discard data: discarding would remove most of the washes."
        )


def page_model() -> None:
    st.title("The disaggregation model")
    st.markdown(
        "**Task:** estimate the washing-machine power (W) from the aggregate power (W), one value per minute, for **House 1** "
        "(Beko WMC6140). House 1 was chosen *before any model was run* because it has the longest record (551 valid days, 376 detected cycles) "
        "and a low share of `Issues` minutes (1.8%)."
    )

    t1, t2, t3, t4 = st.tabs(["Features", "Split & validation", "Tuning", "Deep-learning comparison"])

    with t1:
        st.markdown("Only **past and current** aggregate readings are used (realistic for a live service).")
        table(
            [
                {"Feature": "agg", "Meaning": "Aggregate power now (the only input of Ridge)"},
                {"Feature": "lag1, lag2, lag5", "Meaning": "Aggregate 1, 2 and 5 minutes ago"},
                {"Feature": "mean15", "Meaning": "Mean of the last 15 minutes (including now)"},
                {"Feature": "min30", "Meaning": "Lowest value of the last 30 minutes, a rough base load"},
                {"Feature": "delta", "Meaning": "agg − lag1: a sudden increase can show an appliance switching on"},
            ],
            index="Feature",
        )
        st.caption("A minute is usable only if the target and all features exist; windows touching a missing minute are missing too.")
        st.markdown("**Extra-feature check (`delta`), validation only.** The rule was fixed beforehand: keep `delta` if validation RMSE improves for the selected model and for at least two of three tree models. It improved all three.")
        table(
            [
                {"Model": "Random forest", "RMSE without delta": 123.74, "RMSE with delta (used)": 122.96},
                {"Model": "XGBoost", "RMSE without delta": 128.24, "RMSE with delta (used)": 124.99},
                {"Model": "LightGBM", "RMSE without delta": 128.78, "RMSE with delta (used)": 125.56},
            ],
            index="Model",
        )

    with t2:
        st.markdown("**Chronological split** (cut at timestamps, nothing shuffled):")
        split = pd.DataFrame(
            [
                {"Part": "Train (70%)", "From": "2013-10-09", "To": "2014-12-28", "Usable minutes": 553233},
                {"Part": "Validation (15%)", "From": "2014-12-28", "To": "2015-03-25", "Usable minutes": 118550},
                {"Part": "Test (15%)", "From": "2015-03-25", "To": "2015-07-10", "Usable minutes": 118551},
            ]
        )
        st.dataframe(split.set_index("Part"), width="stretch")
        fig = go.Figure(go.Bar(x=split["Usable minutes"], y=split["Part"], orientation="h",
                               marker_color=[TEAL, ORANGE, GREY], text=split["Usable minutes"], textposition="auto"))
        fig.update_layout(height=220, margin=dict(l=10, r=10, t=10, b=10), yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig, width="stretch")
        st.markdown(
            """
- **Train** fits the models, **validation** chooses settings, the model and whether an extra feature is kept, **test** is scored once at the end.
- **Why chronological:** neighbouring minutes are almost identical, so a random split would put near-copies in train and test.
- **No future information:** the notebook asserts lag alignment; a separate check rebuilt every feature from history for 404 sampled timestamps with **0 mismatches**.
- **Split boundaries** fall in idle minutes, so no cycle is cut in two.
- **Missing values** are never targets, inputs or zeros. **Negative predictions** are clipped to 0 W.
- **Baseline:** *always off* (0 W every minute). The machine is off about 98% of the time, so this is a hard baseline on MAE.
            """
        )
        st.markdown("**Decision on the `Issues` flag (train and validation only): keep flagged minutes.**")
        st.markdown(
            "The flag is rare overall (2.1%) but common while the machine runs (31.5% of active minutes, 64.4% of heater minutes). "
            "Removing flagged minutes deletes 1,388 of 1,963 heater minutes from training and gives a worse validation RMSE (130.3 W vs 123.0 W) "
            "with only about 1 W gain on unflagged minutes, so there is no clear benefit. Scoring only unflagged minutes would flatter the model "
            "(102.2 W vs 123.0 W), so the test is scored on all minutes."
        )

    with t3:
        st.markdown(
            "The first small grid had two values per setting and the chosen value sat at the edge for all three tree models, so a wider **random search** "
            "was run (16 candidates for the forest, 60 each for XGBoost and LightGBM). Candidates are fitted on train and scored on **validation** RMSE; the "
            "test period plays no part. Cross-validation was not used because shuffled folds would leak in a time series."
        )
        tuning = pd.DataFrame(
            [
                {"Model": "Ridge", "Best setting": "alpha=0.1 (not tuned further)", "MAE (W)": 23.56, "RMSE (W)": 150.09, "RMSE before tuning": 150.09, "F1": 0.10},
                {"Model": "Random forest", "Best setting": "n_estimators=100, min_samples_leaf=5, max_features=0.6, max_depth=12", "MAE (W)": 19.95, "RMSE (W)": 122.96, "RMSE before tuning": 124.91, "F1": 0.16},
                {"Model": "XGBoost", "Best setting": "n_estimators=600, lr=0.05, max_depth=5, min_child_weight=100, colsample=0.5, ...", "MAE (W)": 22.23, "RMSE (W)": 124.99, "RMSE before tuning": 126.68, "F1": 0.16},
                {"Model": "LightGBM", "Best setting": "n_estimators=400, lr=0.03, num_leaves=31, min_child_samples=10, ...", "MAE (W)": 21.32, "RMSE (W)": 125.56, "RMSE before tuning": 129.20, "F1": 0.15},
                {"Model": "Always off", "Best setting": "-", "MAE (W)": 12.76, "RMSE (W)": 153.89, "RMSE before tuning": None, "F1": 0.00},
            ]
        )
        st.markdown("**Validation results (used for selection)**")
        st.dataframe(tuning.set_index("Model"), width="stretch")
        show_image("04_tuning_search.png", "Random search: validation RMSE of every candidate.")
        st.caption("Tuning lowered validation RMSE by only 1.3 to 2.8%; the ranking did not change, so the Random Forest is still selected.")

    with t4:
        st.markdown(
            "A different kind of model, tried next to the trees: a **bidirectional LSTM** (2 layers, 32 units each way, ~40,000 weights) reading a short window of the "
            "aggregate and predicting the power of one minute (sequence-to-point). Two windows were tried:"
        )
        st.markdown(
            "- **Centred, ±20 min** also sees the 20 minutes *after* the predicted minute. It is **not real-time** (a prediction is 20 minutes late), so it is not the same task as the tree models.\n"
            "- **Past only, 40 min** is the like-for-like comparison with the tree models.\n\n"
            "The network was **not tuned** (first-choice sizes, one seed), trained on the CPU with early stopping on validation RMSE."
        )
        rows = []
        for label, file in (("BiLSTM centred ±20 min", "bilstm_past20_future20_log.csv"), ("BiLSTM past only, 40 min", "bilstm_past40_future0_log.csv")):
            path = MODELS / file
            if path.exists():
                log = pd.read_csv(path)
                log["Model"] = label
                rows.append(log)
        if rows:
            logs = pd.concat(rows)
            fig = px.line(logs, x="epoch", y="validation RMSE (W)", color="Model", markers=True,
                          color_discrete_sequence=[TEAL, ORANGE])
            fig.add_hline(y=122.96, line_dash="dash", line_color=GREY,
                          annotation_text="tuned Random Forest, validation 122.96 W", annotation_position="bottom right")
            fig.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, width="stretch")
            best = logs.groupby("Model")["validation RMSE (W)"].min().round(1)
            st.markdown(
                f"Best validation RMSE: **{best.get('BiLSTM centred ±20 min', float('nan'))} W** (centred) and "
                f"**{best.get('BiLSTM past only, 40 min', float('nan'))} W** (past only), against **123.0 W** for the tuned Random Forest and 153.9 W for always-off. "
                "In this first, untuned attempt the BiLSTM did not beat the tree model on validation, and the validation curves are noisy "
                "(the best epoch is early), so it should be read as a first comparison, not a verdict on deep learning."
            )
            st.markdown("**Validation, side by side** (the BiLSTM test results are on the *Results* page)")
            table(
                [
                    {"Model": "Random forest (tuned)", "MAE (W)": 19.95, "RMSE (W)": 122.96, "F1": 0.16},
                    {"Model": "XGBoost (tuned)", "MAE (W)": 22.23, "RMSE (W)": 124.99, "F1": 0.16},
                    {"Model": "LightGBM (tuned)", "MAE (W)": 21.32, "RMSE (W)": 125.56, "F1": 0.15},
                    {"Model": "BiLSTM centred ±20 min", "MAE (W)": 26.02, "RMSE (W)": 135.23, "F1": 0.10},
                    {"Model": "BiLSTM past only, 40 min", "MAE (W)": 21.09, "RMSE (W)": 137.69, "F1": 0.11},
                ],
                index="Model",
            )


def page_results() -> None:
    st.title("Results (test period)")
    st.markdown(
        "Scored **once**, after the model was chosen on validation. Test period: **2015-03-25 to 2015-07-10**, House 1. "
        "MAE and RMSE are in watts; F1 is for the active state (> 10 W); energy error = (predicted − actual) / actual energy over the whole test period."
    )

    res = pd.DataFrame(
        [
            {"Model": "Always off", "MAE (W)": 10.71, "RMSE (W)": 134.62, "F1": 0.00, "Energy error (%)": -100.00},
            {"Model": "Ridge", "MAE (W)": 17.48, "RMSE (W)": 131.75, "F1": 0.21, "Energy error (%)": -27.17},
            {"Model": "Random forest (chosen)", "MAE (W)": 12.71, "RMSE (W)": 93.91, "F1": 0.30, "Energy error (%)": 14.83},
            {"Model": "XGBoost", "MAE (W)": 14.78, "RMSE (W)": 98.91, "F1": 0.29, "Energy error (%)": 26.72},
            {"Model": "LightGBM", "MAE (W)": 13.99, "RMSE (W)": 99.11, "F1": 0.27, "Energy error (%)": 17.41},
            {"Model": "BiLSTM, past only 40 min", "MAE (W)": 14.64, "RMSE (W)": 111.59, "F1": 0.19, "Energy error (%)": -17.82},
            {"Model": "BiLSTM, centred ±20 min*", "MAE (W)": 21.28, "RMSE (W)": 116.97, "F1": 0.17, "Energy error (%)": 37.85},
        ]
    )
    st.dataframe(res.set_index("Model").style.format("{:.2f}"), width="stretch")
    st.caption("*The centred BiLSTM also sees the 20 minutes after each minute, so it is **not real-time** (a prediction arrives 20 minutes late). It is shown for information and is not the same task as the other models.")

    choice = st.radio("Metric", ["RMSE (W)", "MAE (W)", "F1", "Energy error (%)"], horizontal=True)
    colors = [ORANGE if m.startswith("Random") else (GREY if m == "Always off" else ("#7B5EA7" if m.startswith("BiLSTM") else TEAL)) for m in res["Model"]]
    fig = go.Figure(go.Bar(x=res["Model"], y=res[choice], marker_color=colors, text=res[choice].round(2), textposition="outside"))
    fig.update_layout(height=360, yaxis_title=choice, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, width="stretch")
    if choice == "MAE (W)":
        st.info("**No model beats the always-off baseline on MAE.** The machine is off ~98% of the time, so every small wrong prediction adds error.")
    elif choice == "RMSE (W)":
        st.info("RMSE punishes missed heating bursts (~2.3 kW) heavily, so it rewards models that find them. The Random Forest is best: 93.9 W vs 134.6 W.")
    elif choice == "Energy error (%)":
        st.info("Over- and under-prediction cancel over time, so a small energy error does not mean every cycle is right.")

    st.markdown(
        """
**Reading the table**
- The tuned **Random Forest** has the lowest RMSE and the smallest energy error (+15%) and an F1 of 0.30 (always-off: 0.00).
- XGBoost and LightGBM are about 5 W behind in RMSE; Ridge, seeing only the current aggregate, is barely better than always-off.
- Because MAE, RMSE and F1 disagree, they are compared **together** and no model is ranked on one metric alone.
- Tuning helped the forest on test (RMSE 97.0 → 93.9 W), left LightGBM almost unchanged and made XGBoost slightly worse, so the gaps between the tree models should not be read as reliable.
- **The BiLSTMs did not beat the tree models.** The like-for-like past-only BiLSTM has RMSE 111.6 W (forest 93.9 W) and F1 0.19, and underestimates energy by 18%. Even the centred one, which sees 20 minutes of the future, is worse (RMSE 117.0 W) and overestimates energy by 38%. Both are better than always-off on RMSE but worse on MAE. The network is small, untuned and trained with one seed, so this is a first comparison, not a verdict on deep learning.
        """
    )

    st.subheader("Actual vs predicted: a 48-hour window")
    show_image("04_actual_vs_predicted.png")
    st.caption(
        "Window chosen by a rule that does not use predictions: consecutive 48-hour blocks of the test period with every minute observed and some activity (11 blocks); "
        "the median one by actual washing-machine energy, starting 2015-05-21 (822 Wh)."
    )
    st.markdown("**The same window with the two BiLSTMs added** (random forest in orange)")
    show_image("04_actual_vs_predicted_bilstm.png",
               "The BiLSTMs follow the first morning burst only partly and reach much lower peaks than the forest in the 22 May burst.")

    st.subheader("Where the model fails (random forest, test period)")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Precision (active)", "0.18")
    c2.metric("Recall (active)", "0.89")
    c3.metric("Heating bursts found", "68 of 75")
    c4.metric("Burst peak recovered", "82%", help="Median of the highest prediction inside a burst, as a share of the actual burst peak.")
    st.markdown(
        """
1. **Another load at a similar power.** 10,601 of the 115,998 minutes with the machine off (9.1%) are predicted above 10 W, 242 of them at 500 W or more, where the median aggregate is about 2.5 kW. Some other load of that size looks like the washing-machine heater, and a model that only sees the aggregate cannot tell them apart (the appliance was not identified). This is why precision is only 0.18.
2. **Finding a burst is not reconstructing it.** 68 of 75 heating bursts are found, but in the minutes where the machine really draws 1,000 W or more, the median prediction is only 1,073 W (actual about 2.3 kW). In the plot, the 22 May burst is predicted at most 431 W against 2,276 W actual. Low-power phases are small against a ~200 W base load, so the model probably struggles there too (not measured separately).
        """
    )
    st.markdown("**The same failure measures for every model** (test period)")
    fail = pd.DataFrame(
        [
            ["Random forest", 0.18, 0.89, 9.14, 242, 68, 81.6, 1073],
            ["XGBoost", 0.17, 0.90, 9.37, 321, 70, 73.5, 901],
            ["LightGBM", 0.16, 0.86, 9.82, 267, 70, 81.1, 857],
            ["BiLSTM, centred ±20 min*", 0.10, 0.66, 13.22, 102, 48, 24.1, 429],
            ["BiLSTM, past only 40 min", 0.12, 0.50, 8.42, 247, 62, 47.8, 515],
        ],
        columns=["Model", "Precision", "Recall", "Off minutes predicted > 10 W (%)", "Off minutes predicted ≥ 500 W",
                 "Bursts reaching 500 W (of 75)", "Median burst peak (% of actual)", "Median prediction in heater minutes (W)"],
    )
    st.dataframe(fail.set_index("Model"), width="stretch")
    st.caption(
        "The tree models find almost all bursts but raise many false alarms. The BiLSTMs find fewer bursts (48 and 62 of 75) and reproduce much less of their peak "
        "(24% and 48%, against about 80% for the forest). These are observed failures on one household and one test period."
    )


def page_recommendation() -> None:
    st.title("Recommendation, limits and next steps")
    st.success(
        "**Bottom line.** The model estimates washing-machine power from the whole-house signal at 1-minute resolution. It is good enough for an "
        "approximate **customer-insight pilot** (when and how often the machine runs), but **not for billing or per-cycle energy accounting**."
    )

    st.subheader("Opportunity: load-shifting advice")
    st.markdown(
        "Tell customers on a time-of-use tariff when their washing machine runs and suggest the low-tariff period. In the six households a cycle used a median of "
        "0.25 to 0.70 kWh and households ran 3.5 to 10.8 cycles per week (House 1: about 4.7 × 0.32 kWh ≈ 1.5 kWh per week). Shifting changes *when* energy is used "
        "(cost, peak demand), not *how much*, so the benefit is modest and depends on the tariff gap. Run it as a pilot, not as a promised saving."
    )
    st.markdown(
        """
**How to measure whether it worked**
- Randomised pilot with a control group that gets no advice; compare a baseline and an advice period in the same season (difference-in-differences).
- Main metric: share of washing-machine energy used in the low-tariff window. Secondary: cost, peak-period demand, engagement. Check total washing-machine energy does not rise.
- Validate on a subset of homes with plug-level meters (cycle start-time error, detection precision and recall). Only minute-level power was evaluated here, not cycle-level detection.
        """
    )

    st.subheader("Limitations")
    st.markdown(
        """
- **Overlapping signatures:** other loads of similar size look like the washing-machine heater (see Results).
- **Missing data:** about 13% of House 1's minutes have no usable reading (longest outage 41.6 days); the `Issues` flag is set in 64% of heater minutes.
- **One household, one test period**, with no uncertainty estimate; validation is winter, test is spring to summer 2015.
- **Household differences:** median cycle duration 34 to 102 min and energy 249 to 703 Wh across six homes, so performance should not be assumed to carry over.
- **UK to India:** not tested. The model leans on the ~2 kW heating bursts of a UK machine; a machine that heats little or no water would show only low-power phases (30 to 270 W), hard to see against a ~200 W base load. Re-validation, probably retraining, is needed.
- **Modest tuning** on one validation period; a wider search or rolling-window validation might change the model choice.
- **Past-only features:** letting a model see the following minutes (a centred BiLSTM, not real-time) did not help in a first untuned test; a tuned network might do better.
        """
    )

    st.subheader("What about 15- or 30-minute smart-meter data?")
    st.markdown(
        "Heating bursts last about 3 to 12 minutes, so they fall inside one 15-minute reading: a 5-minute 2.3 kW burst adds only ~0.8 kW to a 15-minute average, "
        "similar to other household loads. A typical cycle (34 to 102 min) is only 2 to 7 readings (1 to 3 at 30 minutes). The cycle rule and the 1-minute "
        "`delta` and lag features would not work as they are, so start/stop times and cycle stages would be much harder to find. Coarser data might still support "
        "daily consumption or time-of-day patterns, but precise appliance-level disaggregation would be much harder."
    )

    st.subheader("Possible improvements")
    st.markdown(
        """
- Test across households (train on some, test on unseen ones) and add confidence intervals.
- Evaluate at cycle level (detected vs true cycles), which the utility use case needs.
- A tuned deep-learning model (the first untuned BiLSTM was behind the trees) and a wider validation-only search for XGBoost and LightGBM.
- Study why the `Issues` flag is so frequent during cycles, and resolve the clock question in the raw files.
- Test on non-UK data and on 15 and 30-minute data.
        """
    )


def page_notebooks() -> None:
    st.title("View the notebooks")
    st.markdown(
        "The four notebooks are the full analysis: every number in this report comes from them. They are shown here as they were "
        "executed (code, outputs and plots), read-only. To change or re-run them you need the REFIT data and Jupyter (see *Reproduce & credits*)."
    )
    notebooks = {
        "1. Understanding the raw data": ("01_understanding_data", "Finds the problems in the raw House 1 files. Changes nothing."),
        "2. Cleaning": ("02_cleaning", "Turns the two raw files into one clean 1-minute table, with before/after plots."),
        "3. Washing-machine EDA": ("03_washing_machine_eda", "Cycle rule, usage by hour and weekday, six households."),
        "4. Disaggregation model": ("04_washing_machine_disaggregation", "Baseline, tree models, BiLSTM, validation, test and failure analysis."),
    }
    label = st.radio("Notebook", list(notebooks), horizontal=True)
    stem, blurb = notebooks[label]
    st.caption(blurb)

    c1, c2, _ = st.columns([1, 1, 3])
    ipynb = NB_DIR / f"{stem}.ipynb"
    if ipynb.exists():
        c1.download_button("Download .ipynb", data=ipynb.read_bytes(), file_name=f"{stem}.ipynb", mime="application/x-ipynb+json")
    c2.link_button("Open on GitHub", f"{REPO_URL}/blob/main/notebooks/{stem}.ipynb")

    html_file = NB_HTML / f"{stem}.html"
    if html_file.exists():
        height = st.slider("Viewer height (px)", 500, 1600, 900, 100)
        components.html(html_file.read_text(encoding="utf-8"), height=height, scrolling=True)
    else:
        st.warning(f"Notebook view not found: {html_file.name}. Build it with `python app/build_notebook_html.py`.")


def page_reproduce() -> None:
    st.title("Reproduce it and credits")
    st.markdown(
        """
The REFIT files are large and are **not** in the repository (and not needed by this app). To re-run the analysis, install the pinned
dependencies (`requirements.txt` at the repository root, Python 3.11+), place the supplied `data/REFIT_RAW_081116` and `data/CLEAN_REFIT_081116`
folders under `data/`, start JupyterLab from the repository root and run notebooks 1 to 4 in order. The full run takes about 9 minutes.
        """
    )
    st.code(
        "python -m venv .venv\n.venv\\Scripts\\activate        # Windows\npip install -r requirements.txt\njupyter lab",
        language="bash",
    )
    st.markdown("**Repository layout**")
    st.code(
        "README.md  DATA.md  RESULTS.md  Recommendation.md  requirements.txt\n"
        "notebooks/   the four analysis notebooks\n"
        "results/     plots exported from the executed notebooks (shown in this app)\n"
        "models/      saved BiLSTM weights and training logs\n"
        "docs/        reference documents and the readme of the cleaned REFIT data\n"
        "app/         this Streamlit report (read-only, no prediction feature) and the notebook HTML views\n"
        "data/        NOT in the repository",
        language="text",
    )
    st.markdown("**Key analytical choices** (my own, not standards)")
    table(
        [
            {"Choice": "Resolution", "Value": "1-minute mean power; energy in Wh = sum of minute values / 60"},
            {"Choice": "Implausible appliance readings", "Value": "above 4,000 W set to missing (appliances only)"},
            {"Choice": "Missing values", "Value": "gaps ≤ 5 min filled with last value; longer gaps stay missing"},
            {"Choice": "Suspected frozen readings", "Value": "30+ min with every channel unchanged: excluded"},
            {"Choice": "Cycle rule", "Value": "active > 10 W; merge ≤ 15 min apart; must reach 1,000 W"},
            {"Choice": "Household selection", "Value": "≥ 400 valid days, ≥ 200 cycles, ≤ 5% Issues; six least-missing"},
            {"Choice": "`Issues` flag", "Value": "kept, not removed"},
            {"Choice": "Clock", "Value": "`Time` used as given; hour-of-day uses winter months only"},
        ],
        index="Choice",
    )
    st.subheader("Dataset citation")
    st.markdown(
        "D. Murray, J. Liao, L. Stankovic, V. Stankovic, R. Hauxwell-Baldwin, C. Wilson, M. Coleman, T. Kane and S. Firth (2015), "
        "*A data management platform for personalised real-time energy feedback*, 8th International Conference on Energy Efficiency in "
        "Domestic Appliances and Lighting."
    )


# --------------------------------------------------------------------------- navigation
PAGES = {
    "Overview": page_overview,
    "Data & cleaning": page_data,
    "Washing-machine usage (EDA)": page_eda,
    "The model": page_model,
    "Results": page_results,
    "Recommendation & limits": page_recommendation,
    "View notebooks": page_notebooks,
    "Reproduce & credits": page_reproduce,
}

with st.sidebar:
    st.header("REFIT disaggregation")
    choice = st.radio("Go to", list(PAGES), label_visibility="collapsed")
    st.divider()
    st.caption("Read-only report. Data: REFIT (UK households, 2013 to 2015).")

PAGES[choice]()
