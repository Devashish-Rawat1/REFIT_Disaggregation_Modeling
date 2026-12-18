# REFIT Washing-Machine Disaggregation

An end-to-end study of smart-home energy data: clean the public REFIT dataset, understand how washing machines are used across UK households, and estimate a washing machine's power from the **whole-house (aggregate) power alone** at 1-minute resolution. Results, limits and practical advice for a utility are presented in an interactive, read-only Streamlit report.

<!-- After deploying, add: **Live Demo:** [your-app-name.streamlit.app](https://your-app-name.streamlit.app) -->

---

## Overview

A utility that only has a whole-house smart-meter signal cannot see which appliance is running. Non-intrusive load monitoring (NILM, or disaggregation) tries to recover appliance-level behaviour from that one signal, which could support tariff advice such as "run your washing machine in the cheap period".

This project builds the pipeline for one appliance: it finds and fixes the problems in the raw sensor data, studies washing-machine usage in six households, trains and compares several models on House 1, and states honestly where they work and where they fail.

The dataset is REFIT: 20 UK households recorded in 2013 to 2015, with an aggregate sensor and 9 appliance monitors per house, polled every 6 to 8 seconds.

| Document | Content |
|---|---|
| [DATA.md](DATA.md) | Raw-data coverage and quality findings, cleaning steps, decisions about gaps and outliers, remaining concerns |
| [RESULTS.md](RESULTS.md) | Washing-machine EDA, plots, model results, validation approach, failure analysis, interpretation |
| [Recommendation.md](Recommendation.md) | One-page utility-facing summary (suitable uses and limits) and the practical-implications questions |

---

## Model Performance

House 1, scored once on the untouched test period (2015-03-25 to 2015-07-10). Models are chosen on a separate validation period.

| Model | RMSE (W) | MAE (W) | F1 (active) | Energy error | Type |
|-------|------|------|------|------|------|
| **Random Forest (tuned)** | **93.91** | 12.71 | 0.30 | +14.8% | Tree ensemble |
| XGBoost | 98.91 | 14.78 | 0.29 | +26.7% | Gradient boosted tree |
| LightGBM | 99.11 | 13.99 | 0.27 | +17.4% | Gradient boosted tree |
| BiLSTM (past only, 40 min) | 111.59 | 14.64 | 0.19 | -17.8% | Deep learning |
| BiLSTM (centred, ±20 min)* | 116.97 | 21.28 | 0.17 | +37.9% | Deep learning |
| Ridge | 131.75 | 17.48 | 0.21 | -27.2% | Linear |
| Always off (baseline) | 134.62 | **10.71** | 0.00 | -100% | Baseline |

*The centred BiLSTM also sees the 20 minutes after each minute, so it is not real-time.

The tuned Random Forest is the best model on RMSE, but it is not a precise meter:

- **Always-off keeps the lowest MAE.** The machine is off about 98% of the time, so every small wrong prediction adds error. No model beats the baseline on MAE, so RMSE, F1 and energy error are read together.
- **Many false alarms.** Precision is 0.18 (recall 0.89): other loads of about 2.5 kW look like the washing-machine heater.
- **Bursts are found, not reconstructed.** 68 of 75 heating bursts are detected, but the median prediction inside a burst is about 1,073 W against about 2.3 kW actual.
- **The BiLSTMs did not beat the trees.** The network was small, untuned and trained with one seed, so this is a first comparison, not a verdict on deep learning.

**Suitable use:** an approximate customer-insight pilot (when and how often the machine runs). **Not suitable** for billing or per-cycle energy accounting. See [Recommendation.md](Recommendation.md).

---

## What I Built

Four notebooks, run in order. All numbers in the documents come from these notebooks.

| Notebook | What it does |
|---|---|
| `01_understanding_data.ipynb` | Reads the **raw** House 1 files and finds the problems: unsorted rows, duplicates, overlapping parts, gaps, missing values, glitch values, frozen readings. It never changes a file. |
| `02_cleaning.ipynb` | Turns the two raw House 1 files into one clean 1-minute table with before/after plots. |
| `03_washing_machine_eda.ipynb` | Washing-machine EDA on the **official cleaned** data of six households: cycle rule, usage by hour and weekday, cycle characteristics, three plots. |
| `04_washing_machine_disaggregation.ipynb` | Estimates washing-machine power from the aggregate for House 1: always-off baseline, Ridge, Random Forest, XGBoost and LightGBM, a BiLSTM deep-learning comparison, chronological train/validation/test split, failure analysis. |

### Key findings

- **The raw data needs real cleaning.** House 1 had 14.7% repeated timestamps, two overlapping files, sensor glitches (for example 32,767 W) and loggers that froze for hours. About 13% of its minutes have no usable reading.
- **Usage differs a lot between homes.** 3.5 to 10.8 cycles per week, median cycle 34 to 102 minutes and 249 to 703 Wh. Six households show no reliable weekday or hour-of-day pattern.
- **Features are past-only.** Seven features from the aggregate (current value, three lags, a 15-minute mean, a 30-minute minimum and the one-minute change) keep the model usable in a live service.

---

## Streamlit Report

`app/streamlit_app.py` is a read-only web app that walks through the project. It has **no prediction feature**; it only presents what was done and found. It needs only the committed files (documents, `results/` plots, `models/` logs), not the REFIT data.

| Page | Content |
|---|---|
| **Overview** | The question, the four steps, headline numbers and findings |
| **Data & cleaning** | Raw versus cleaned data, problems found in House 1, the cleaning pipeline, before/after plots, remaining concerns |
| **Washing-machine usage (EDA)** | Household selection, the cycle rule and its sensitivity, per-household comparison, usage by hour and weekday |
| **The model** | Features, chronological split and leakage checks, hyper-parameter tuning, the BiLSTM comparison |
| **Results** | Test metrics with a metric switcher, actual versus predicted plots, failure analysis for every model |
| **Recommendation & limits** | Suitable uses, a load-shifting pilot design, limitations, 15 and 30-minute data, next steps |
| **View notebooks** | The four executed notebooks, viewable in the app, with download and GitHub links |
| **Reproduce & credits** | How to re-run the analysis, key analytical choices, dataset citation |

---

## Repository Structure

```
REFIT_Disaggregation_Modeling/
│
├── README.md                          # This file
├── DATA.md                            # Data quality findings and cleaning decisions
├── RESULTS.md                         # EDA, model results, failure analysis
├── Recommendation.md                  # Utility-facing summary and limits
├── requirements.txt                   # Dependencies for the notebooks
│
├── app/                               # Streamlit report (read-only, no prediction feature)
│   ├── streamlit_app.py               # App entry point
│   ├── requirements.txt               # Light dependencies for the app only
│   ├── build_notebook_html.py         # Rebuilds the notebook views after a notebook changes
│   └── notebooks_html/                # Executed notebooks as HTML (shown in the app)
│
├── notebooks/                         # The analysis
│   ├── 01_understanding_data.ipynb
│   ├── 02_cleaning.ipynb
│   ├── 03_washing_machine_eda.ipynb
│   └── 04_washing_machine_disaggregation.ipynb
│
├── results/                           # Plots exported from the executed notebooks
├── models/                            # Saved BiLSTM weights and training logs
├── docs/                              # Readme of the cleaned REFIT data
└── data/                              # NOT in the repository (see below)
```

---

## Data Preparation

All thresholds are my own analytical choices, not standards. The reasoning and the numbers are in [DATA.md](DATA.md) and [RESULTS.md](RESULTS.md).

| Choice | Value | Why (short) |
|---|---|---|
| Washing-machine channel | readme appliance list (House 1: `Appliance5`) | Washer-dryer channels are different machines and are never used; Houses 4, 8, 12 and 13 are excluded (two machines, unverifiable mapping, no channel, machine replaced) |
| Resolution | 1-minute **mean** power; energy in Wh = sum of the minute values / 60 | Chosen as the common resolution of all notebooks |
| Overlap of the raw parts | Part 1 up to its last timestamp, Part 2 after it | Both record the same house for about 3 months; stacking would double count |
| Duplicates | exact copies dropped; same timestamp with different values: keep the last | Simple, stated rule |
| Implausible appliance readings | above 4,000 W set to missing (appliances only) | Mostly powers of two (sensor glitch); the aggregate is not capped because a house can really use more |
| Missing values | gaps of 5 minutes or less filled with the last value; longer gaps stay missing | A short fill cannot invent a cycle; a long outage is never filled |
| Suspected frozen readings | 30+ minutes with every channel exactly unchanged: flagged in notebook 2, excluded in notebooks 3 and 4 | The official files are forward-filled, so a stalled logger looks like real data |
| Cycle rule (heuristic) | active above 10 W; periods up to 15 minutes apart are merged; must reach 1,000 W | Chosen from the data (two histograms); a detected cycle is not a confirmed programme |
| Household selection (notebook 3) | at least 400 valid days, 200 cycles, at most 5% `Issues`-flagged minutes; then the six with the least missing data | Reproducible rule, not hand-picked |
| `Issues` flag | kept, not removed | Most heating minutes are flagged; removing them removes most of the washes |
| Clock | `Time` used as given | See the limitation in DATA.md; the hour-of-day plot uses winter months only |

---

## Validation Design (notebook 4)

- **Chronological split**, 70% / 15% / 15% of the usable minutes, cut at timestamps. No minute is shared between parts, and nothing is shuffled.
- **Train** fits the models, **validation** chooses the settings, the model and whether an extra feature is kept, and **test** is scored once at the end. The test targets are not looked at before that.
- **No future information.** Every feature uses the current and earlier aggregate readings only. In a separate check (a script outside the notebooks) I rebuilt every feature from the history up to each minute for 404 sampled timestamps and found 0 differences; the notebook itself asserts that the lag and `delta` columns are aligned.
- **Missing values are never used** as targets or inputs, and are never treated as 0 W.
- **Baseline and metrics.** An always-off baseline (0 W for every minute), MAE and RMSE in watts, F1 for the active state (above 10 W, the same threshold for actual and predicted power) and the relative energy error over the test period. Negative predictions are clipped to 0 W.

---

## Running Locally

### The Streamlit report

```bash
# Clone the repository
git clone https://github.com/Devashish-Rawat1/REFIT_Disaggregation_Assignment.git
cd REFIT_Disaggregation_Assignment

# Install the light app dependencies and run
pip install -r app/requirements.txt
streamlit run app/streamlit_app.py
```

To deploy on Streamlit Community Cloud, push the repository to GitHub and create an app with main file `app/streamlit_app.py`. It picks up `app/requirements.txt`, which is much lighter than the root `requirements.txt`.

### The notebooks

1. **Python and dependencies.** Python 3.11 or newer is required (the pinned numpy needs it); the notebooks were tested on Python 3.13.9. A virtual environment is recommended:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # Windows
   source .venv/bin/activate       # macOS / Linux
   pip install -r requirements.txt
   ```

2. **Data.** The datasets are large and are not committed (`data/` is in `.gitignore`). Place the supplied folders like this:

   ```text
   data/
   ├── REFIT_RAW_081116/
   │   ├── RAW_House1_Part1.csv
   │   ├── RAW_House1_Part2.csv
   │   └── ...
   └── CLEAN_REFIT_081116/
       ├── CLEAN_House1.csv
       └── ... CLEAN_House21.csv
   ```

   Files actually read: notebooks 1 and 2 use the two raw House 1 files; notebook 3 uses the cleaned files of Houses 1, 2, 3, 5, 6, 7, 9, 10, 11, 15, 16, 17, 18, 19, 20 and 21; notebook 4 uses `CLEAN_House1.csv` and, for one check, the raw House 1 files.

3. **Run the notebooks.** From the repository root start JupyterLab (`jupyter lab`), open `notebooks/` and run notebooks 1 to 4 with **Run All**. Each notebook also runs on its own: none reads another notebook's output. They must run with `notebooks/` as the working directory (their paths start with `../data`); JupyterLab does this automatically, and in other tools such as VS Code you may need to set it. Start Jupyter from the environment where the dependencies were installed.

4. **Runtime and memory.** Notebook 3 takes about 3 minutes (the first run reads 16 large files and caches the prepared tables) and notebook 4 about 3 minutes (the Random Forest fits are the slowest part; the BiLSTM weights in `models/` are loaded, not retrained). A complete clean run took about 9 minutes. The two raw House 1 tables alone take about 0.8 GB in memory, so allow several GB of RAM.

5. **Generated files.** The notebooks create `data/processed/` themselves and write nothing elsewhere. Notebook 3 caches one table per house in `data/processed/wm_eda/`; delete that folder if you change the preparation code.

The raw and official cleaned dataset files are read-only inputs; the notebooks never modify them. If you edit a notebook, rebuild the app's notebook views with `python app/build_notebook_html.py`.

---

## Tech Stack

| Layer | Tools |
|-------|-------|
| Data processing | Pandas, NumPy |
| Modeling | scikit-learn (Ridge, Random Forest), XGBoost, LightGBM, PyTorch (BiLSTM) |
| Analysis and plots | Jupyter, Matplotlib, Seaborn |
| Report | Streamlit, Plotly |
| Deployment | Streamlit Community Cloud |

---

## Trade-offs

- **Simple and explainable over complex.** Small feature set and standard models. The tuning is a modest random search (16 to 60 candidates per model) selected on one validation period; it lowered validation RMSE by 1 to 3%, but only the random forest clearly improved on the test period, so a wider search or rolling-window validation might change the results.
- **MAE against RMSE.** The models are trained to minimise squared error, so they predict small non-zero power when the machine is off. Always-off therefore keeps the lower MAE, while the Random Forest has the lower RMSE and the higher F1. I report all three and do not rank the models on one metric.
- **One household for the model.** This keeps the validation clean and easy to explain, but it shows nothing about other houses. The EDA covers six houses.
- **Heuristic cycles.** There are no programme labels, so cycles are defined by a rule and described as detected events.
- **Past-only features** are realistic for a live service. Letting a model see the following minutes (a centred BiLSTM, which is not real-time) did not help in my first untuned test.

---

## Possible Improvements

- Test across households (train on some houses, test on unseen ones) and add confidence intervals.
- Evaluate at cycle level (detected cycles against true cycles), which the utility use case needs.
- A tuned deep-learning model (the first untuned BiLSTM was behind the tree models) and a wider, validation-only search for XGBoost and LightGBM.
- Study why the `Issues` flag is so frequent during cycles and fix the clock question in the raw files.
- Test the approach on non-UK data and on 15 and 30-minute data (see Recommendation.md).

---

## Dataset

REFIT, the Electrical Load Measurements dataset: 20 UK households (Houses 1 to 21, no House 14), 2013 to 2015, aggregate and 9 appliance channels per house in watts. The raw files (`REFIT_RAW_081116`) and the official cleaned files (`CLEAN_REFIT_081116`) are both used; see [DATA.md](DATA.md) for how they differ.

The only reference used is the dataset citation required by the REFIT readme: D. Murray, J. Liao, L. Stankovic, V. Stankovic, R. Hauxwell-Baldwin, C. Wilson, M. Coleman, T. Kane and S. Firth (2015), *A data management platform for personalised real-time energy feedback*, 8th International Conference on Energy Efficiency in Domestic Appliances and Lighting. No other article was used for the method; the approach (1-minute resampling, event rule, chronological split, tree models) is my own and kept simple.

## AI Tools Used

I write the initial code and ideas myself, then use Claude Code (Anthropic, a Claude Sonnet model) to improve them: to refine and refactor the notebook code, to run checks (for example the independent metric and leakage checks above), to build the Streamlit report, and to help draft and tidy these documents.
