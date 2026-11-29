# Beer reviews: ABV and ratings, in a guided and an autonomous agent run

This repository holds one pre-registered analysis of about 1.5 million beer reviews, done twice by an AI coding agent (Claude Code):

- **Guided run** (repository root, 5–13 November 2026): the human supervised each step, approved proposals and checked results.
- **Autonomous run** ([`autonomous_run/`](autonomous_run/), 24 November 2026): a fresh session implemented the same plan from scratch, without further human guidance.

Both runs follow the same [`plan.md`](plan.md).

## Question

1. Is a beer's alcohol by volume (ABV) associated with each of its five ratings (overall, aroma, appearance, palate, taste), within beer style? Overall rating is the primary test; the other four are exploratory.
2. How accurately can the overall rating be predicted from ABV and beer style?

**Expectation, stated before results:** moderate-ABV beers score highest (an "inverted U"), and ABV and style predict ratings poorly.

## Headline findings

These come from the guided run, [`analysis.md`](analysis.md). The autonomous run reached the same verdicts; see [`workflow_comparison.md`](workflow_comparison.md).

- **Primary result (overall rating): inconclusive.**
  - The fitted curve bends downward.
  - Its peak (+3.8 ABV points above the style mean) lies near the edge of the data, with only 2.1% of reviews beyond it. So the pre-set rules for an inverted U are not met.
- **Exploratory: aroma, appearance, palate and taste.** They rise with ABV across the observed range (classified "increasing").
- **Exploratory sensitivity check.** Without the 116 beers with extreme ABV (both lowest and highest), overall rating meets the inverted-U rules. The check can't say which group drives this.
- **Prediction.**
  - Test MAE is 0.505, which is **limited accuracy** under the 0.5 threshold. The 95% interval (0.495–0.515) includes 0.5, so the classification is uncertain.
  - The model beats predicting the overall mean by 0.044 points.
  - Its difference from predicting each style's mean is uncertain (+0.00004 points), so no added value from ABV is shown.
- **Effect sizes,** computed as arithmetic on the saved coefficients (see [`analysis.md`](analysis.md)):
  - **Overall rating:** differences are in the hundredths of a rating point. Compared with a beer at its style's mean ABV, the fitted rating is 0.063 lower at the 1st percentile of centred ABV (P1) and 0.038 higher at the peak. From P1 to P99 the fitted difference is 0.095.
  - **Exploratory ratings:** the fitted P1-to-P99 differences are larger: aroma 0.397, appearance 0.205, palate 0.356 and taste 0.371 points (on a 0–5 scale).
- All results are associations, not causes.

## Documents for reviewers

| Document | What it is |
|---|---|
| [`analysis.md`](analysis.md) | Guided run: final write-up |
| [`autonomous_run/autonomous_analysis.md`](autonomous_run/autonomous_analysis.md) | Autonomous run: final write-up |
| [`autonomous_run/autonomous_run_log.md`](autonomous_run/autonomous_run_log.md) | Autonomous run: prompt, steps, decisions and checks, as reported by the agent |
| [`workflow_comparison.md`](workflow_comparison.md) | Comparison of the two runs |
| [`error_analysis.md`](error_analysis.md) | Analysis of the documented errors in both runs |
| [`reflection.pdf`](reflection.pdf) | One-page reflection |
| [`user_checks.md`](user_checks.md) | The human's record of checks made by hand |
| [`by_hand_checks.ipynb`](by_hand_checks.ipynb) | Human-check notebook: data and cleaning checks |
| [`autonomous_run/by_hand_checks.ipynb`](autonomous_run/by_hand_checks.ipynb) | Human-check notebook: the same checks, plus the autonomous-run MAE check |
| [`evidence/prediction_rule_corrections.md`](evidence/prediction_rule_corrections.md) | Transcript excerpts supporting error 3 in the error analysis |
| [`verification/README.md`](verification/README.md) | Human audit of the cleaning rules: five cases chosen to exercise specific rules (not a representative sample), the human's decisions recorded before seeing the cleaned data, and the comparison with the guided run (8 of 8 agree) |
| [`mistakes.md`](mistakes.md), [`autonomous_run/mistakes.md`](autonomous_run/mistakes.md) | Agent-written mistake logs |
| [`plan.md`](plan.md) | The question, theory, test and decision rules, with dated amendments |
| [`AGENTS.md`](AGENTS.md) | Standing rules the agent followed |

## Folder structure

```
.
├── README.md, analysis.md, workflow_comparison.md, error_analysis.md, reflection.pdf
├── plan.md, AGENTS.md, mistakes.md, user_checks.md, by_hand_checks.ipynb
├── pyproject.toml, uv.lock, .python-version     guided-run environment
├── prepare_data.py        downloads and verifies the raw CSV for both runs
├── data/
│   ├── README.md          dataset source, checksum, columns, known issues
│   ├── raw/               beer_reviews.csv goes here (not in the repository)
│   └── derived/           made by the scripts (not in the repository)
├── src/                   guided-run scripts 00–04, run in number order
├── results/               guided-run tables and figures
├── evidence/              supporting evidence for error_analysis.md
├── verification/          human audit of the cleaning rules (scripts, case extracts, comparison)
└── autonomous_run/        the autonomous run, a self-contained copy of the project
    ├── autonomous_analysis.md, autonomous_run_log.md, by_hand_checks.ipynb
    ├── plan.md, AGENTS.md, README.md, mistakes.md
    ├── pyproject.toml, uv.lock, .python-version
    ├── data/              same layout: raw/ (CSV not included), derived/
    ├── src/               autonomous scripts 00–07
    └── results/           autonomous tables, figures and verification tables
```

Each run's own `README.md`, `plan.md` and `AGENTS.md` sit inside its folder. The two plans and the two `AGENTS.md` files are identical. [`autonomous_run/README.md`](autonomous_run/README.md) is that run's own working README.

## Getting the data

The raw CSV (172 MB) is not in the repository: it is too large and is excluded by `.gitignore`. [`prepare_data.py`](prepare_data.py) fetches the exact file and places it where both runs expect it.

**Source:** [`SWilliams20/Kaggle_Beer_Reviews`](https://huggingface.co/datasets/SWilliams20/Kaggle_Beer_Reviews) on Hugging Face, file `beer_reviews.csv`, pinned to dataset revision `4859277f4c62e592049b360cf1c593b11fadbc2e`. That revision was last modified on 5 March 2024, and the file was originally downloaded on 5 November 2026.

**Expected file:** 180,174,429 bytes, with SHA-256 `951e688265643b7265d62f0b522f45aae80b10cfdba4016972231a0adb9afe26`. Hugging Face's own record for the file gives the same size and SHA-256.

**From the repository root:**

```bash
python3 prepare_data.py
```

**What it does:**
- **Download:** it downloads the file once, from the pinned revision, to a temporary `.part` file.
- **Checksum:** it keeps the download only if the SHA-256 and size match. Otherwise nothing is kept.
- **Placement:** it places the file at `data/raw/beer_reviews.csv`, for the guided run, and copies it to `autonomous_run/data/raw/beer_reviews.csv`, for the autonomous run. The copy is checked again.
- **Existing files:** it **never overwrites** an existing file. A correct existing file is reported as OK. A file with the wrong checksum is left untouched, and the script stops with an error.
- **Download fallback:** the script first downloads with Python's built-in `urllib`.
  - **When it falls back:** if that request fails with a URL or connection error, it retries **once** with the system's `curl`. This includes the certificate error seen with python.org Python builds on macOS, which lack CA certificates.
  - **How `curl` is run:** `curl -fL --retry 3`, writing to the same `.part` file, which then goes through the same SHA-256 and size check.
  - **Requirements:** `curl` must be on the PATH. It is built into macOS, Windows 10 and later, and most Linux systems. If it is missing, the script stops with an error and keeps nothing.
  - **What doesn't trigger it:** errors after the transfer has started, such as a read timeout, don't trigger the fallback; just rerun the script.

To check existing files without downloading anything:

```bash
python3 prepare_data.py --check
```

To check one file by hand:

```bash
shasum -a 256 data/raw/beer_reviews.csv
```

Column meanings and known data issues are in [`data/README.md`](data/README.md).

## Rebuilding the results

**You need** [uv](https://docs.astral.sh/uv/). uv installs Python 3.13 and the locked dependencies: pandas, numpy, statsmodels, matplotlib, pyarrow. Each run has its own `pyproject.toml` and `uv.lock`.

**First, get the data** (once, from the repository root). See [Getting the data](#getting-the-data):

```bash
python3 prepare_data.py
```

### Guided run
Run these **from the repository root**:

```bash
uv sync
```

```bash
uv run python src/00_exploratory_data_report.py
```

```bash
uv run python src/01_clean.py
```

```bash
uv run python src/02_check_clean_reproducible.py
```

```bash
uv run python src/03_association.py
```

```bash
uv run python src/04_prediction.py
```

### Autonomous run
Run these **from the `autonomous_run/` folder** (`cd autonomous_run` first):

```bash
uv sync
```

```bash
uv run python src/00_exploratory_data_report.py
```

```bash
uv run python src/01_clean.py
```

```bash
uv run python src/02_verify_clean.py
```

```bash
uv run python src/03_association.py
```

```bash
uv run python src/04_prediction.py
```

```bash
uv run python src/05_verify_association.py
```

```bash
uv run python src/06_verify_prediction.py
```

```bash
uv run python src/07_check_reproducible.py
```

### Reproducibility notes and limitations
- **The scripts must run in number order.** Later scripts read files in `data/derived/` that earlier scripts make, and those files are not in the repository.
- **The human-check notebooks need local files too.** They read `data/raw/beer_reviews.csv`, and the autonomous-run MAE check reads `autonomous_run/data/derived/04_prediction_test_predictions.parquet`. So they can only be re-run after the data are downloaded and the autonomous pipeline has been rebuilt. Their saved outputs are kept as recorded.
- **Randomness** is limited to the prediction split and bootstrap, with seed 20261113.
- **Rebuild checks:** the saved results were checked for identical output on rebuild:
  - guided run: `results/02_check_clean_reproducible.csv`, plus in-session reruns reported by the agent;
  - autonomous run: `autonomous_run/results/07_check_reproducible.csv`.

  Identical reruns show determinism, not correctness.
- **Runtime:** `autonomous_run/src/03_association.py` takes about 7 minutes; the other scripts take seconds to about a minute.
- **The two runs' standard errors differ by 0.0035%,** from how a default small-sample correction counts parameters. No verdict changes ([`workflow_comparison.md`](workflow_comparison.md)).
- **The evidence for one documented error** (`evidence/prediction_rule_corrections.md`) quotes a session transcript kept outside the repository.

### Reproduction test (29 November 2026)
The agent ran this test in a temporary folder, on macOS (Apple Silicon) with uv 0.13.7.

**Tested, and it worked:**
- **A fresh clone** of the GitHub repository at commit `976ba15`, plus `prepare_data.py`, which was not yet committed.
- **`prepare_data.py`:**
  - downloaded the file from the pinned Hugging Face revision, via the `curl` fallback, because the python.org Python 3.13 lacked CA certificates;
  - verified the SHA-256 `951e6882…` and placed both copies;
  - on a second run, left both files untouched, with the same modification time and file ID;
  - with a wrong pre-existing file, stopped with an error and left that file byte-identical.
- **Both pipelines,** run with the commands above (guided `00`–`04`, autonomous `00`–`07`): all exited without error.
- **Committed results:** every committed file in `results/` and `autonomous_run/results/`, including both PNG figures, was regenerated **byte-identical**, so `git status` in the clone showed no changes.
- **Autonomous rerun check:** `07_check_reproducible.py` reported 20 of 20 files identical.
- **Cleaning audit:** `verification/audit_select.py` reselected the same 8 rows, and `verification/audit_compare.py` again reported 8 of 8 in agreement.

**Not verified:**
- Windows or Linux.
- A machine with no uv cache. The clone reused this machine's package cache and Python.
- Python's own HTTPS download path. Only the `curl` fallback ran.
- Any future change or removal of the file on Hugging Face. The script would then fail the checksum and keep nothing.
- Untracked outputs such as the parquet files. They are not committed, so they weren't compared.
- The human-check notebooks were not re-run, by rule.

### Original outputs and revised presentation files
- **Revised presentation file (guided run):** `results/00_exploratory_data_report.md` was regenerated on 28 November 2026, after removing reviewer usernames from its script (see [`mistakes.md`](mistakes.md)). It is a descriptive report that no analysis reads.
  - In the same regeneration, its "memory used" line changed from 541 MB to 278 MB with no change to that code. This figure depends on the software environment. *Inferred:* `pyarrow` was added after the first report and changes how pandas stores text.
  - No saved hash record covers this file.
- **Original outputs:** all other guided-run result files are as produced on 13 November 2026.
- **Autonomous run:** no output was regenerated. Its hash record `autonomous_run/results/07_check_reproducible.csv` still describes the files as they are.
- **Wording revisions:** on 28 November, effect-size wording and verification wording in the reports were revised. Each revision is dated in place. No estimate, sample or verdict changed.

## Compliance

The student confirms that the instructor approved the use of Claude Code for this project. No written record of that approval is included in this repository.
