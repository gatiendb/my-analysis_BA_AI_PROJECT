# my-analysis: beer reviews

## What this project is

An analysis of about 1.6 million beer reviews. Each review is one person scoring one beer on five things (overall, aroma, appearance, palate, taste) from 0 to 5.

**Question:** Is a beer's alcohol by volume (ABV) linked to each of its five ratings (overall, aroma, appearance, palate, taste)? And how accurately can the overall rating be predicted from ABV and beer style?

**Expectation, stated before seeing results:** moderate-ABV beers score higher than both low- and high-ABV beers, an "inverted U". ABV and style alone are not expected to predict ratings well.

**How it is tested:**
- **Association:** within each beer style, regress each of the five ratings on centred ABV and centred ABV², with style indicators. Centred means each beer's ABV minus its style's mean ABV. Overall rating is the main test; the other four are exploratory. These are associations, not causes.
- **Prediction:** predict overall rating from ABV, ABV² and style. Beers are split 80/20 into train and test sets, with a fixed seed. Accuracy is measured by mean absolute error (MAE) and compared with two simple baselines: the overall mean and the style mean.

The full question, theory, cleaning rules, test, and what counts as support are in [`plan.md`](plan.md).

## The data

[`Kaggle_Beer_Reviews`](https://huggingface.co/datasets/SWilliams20/Kaggle_Beer_Reviews) from Hugging Face: 1,586,614 reviews in one CSV. The file is **not in git**. Download it and place it at `data/raw/beer_reviews.csv` before running anything.

See [`data/README.md`](data/README.md) for how to get and verify the file, what each column means, and known issues.

## How to rebuild everything

You need [uv](https://docs.astral.sh/uv/) and Python 3.13 (uv installs Python for you).

```bash
uv sync                                          # install dependencies
uv run python src/00_exploratory_data_report.py  # describe the raw data
uv run python src/01_clean.py                    # clean, following plan.md
uv run python src/02_verify_clean.py             # independent re-implementation of the cleaning
uv run python src/03_association.py              # ABV vs the five ratings (~7 min)
uv run python src/04_prediction.py               # predict overall rating, test MAE
uv run python src/05_verify_association.py       # independent check of the association fits
uv run python src/06_verify_prediction.py        # independent check of the prediction results
uv run python src/07_check_reproducible.py       # rerun 00-06, check outputs are byte-identical
```

Run the scripts in `src/` in number order. Every file in `data/derived/` and `results/` is made by a script, so you can delete both folders and rebuild them from scratch.

## Where things live

| Path | What it is |
|---|---|
| `plan.md` | The question, the theory, and the exact test, written **before** looking at results |
| `data/README.md` | Data source, download steps, columns, and known issues |
| `data/raw/` | The dataset exactly as downloaded. Never edited. |
| `data/derived/` | Data made by the scripts. Safe to delete and rebuild. |
| `src/` | The code, numbered in the order it runs (`00_…`, `01_…`, …) |
| `results/` | Every table and figure. Each file is named after the script that made it. |
| `AGENTS.md` | Standing rules for the AI agent that writes the code |
| `mistakes.md` | Where the agent went wrong, and how it was found |
| [`../user_checks.md`](../user_checks.md) | Checks the human made by hand, for both runs. This folder has no local `user_checks.md`. |
| [`by_hand_checks.ipynb`](by_hand_checks.ipynb) | The human's notebook in this folder. It contains the autonomous-run MAE check, in the section "Autonomous Run - MAE Check". |

## How results are checked

The code is written by an AI agent (Claude Code) following [`AGENTS.md`](AGENTS.md). To keep it honest:

- The test is fixed in `plan.md` before results are seen. Any change is dated and explained there.
- Any analysis that isn't in the plan is labelled **exploratory** in its file name.
- The agent logs its own errors in `mistakes.md` before fixing them.
- The human checks the agent's claims independently. The record is in [`../user_checks.md`](../user_checks.md), and the work is in this folder's [`by_hand_checks.ipynb`](by_hand_checks.ipynb) and the root [`../by_hand_checks.ipynb`](../by_hand_checks.ipynb). The agent never edits these files.

## Status

Status after the autonomous run of 2026-11-24 (see `autonomous_analysis.md` and `autonomous_run_log.md`). At that time, no result had been checked by the human.

_Update 2026-11-28:_ the human has since checked the three test MAEs and the two improvements in `results/04_prediction_mae.csv`, recomputing them from saved predictions in [`by_hand_checks.ipynb`](by_hand_checks.ipynb). The check is recorded in [`../user_checks.md`](../user_checks.md). It covers the MAE arithmetic only, not the model fit, the split or the intervals.

- [x] Project set up
- [x] Plan written (`plan.md`, 12 November 2026, amended 13 November 2026)
- [x] Exploratory data report (`src/00_exploratory_data_report.py`)
- [x] Cleaning (`src/01_clean.py`): 1,586,614 → 1,504,382 reviews. See `results/01_clean_log.csv`. Verified by `src/02_verify_clean.py`.
- [x] Association analysis (`src/03_association.py`). Primary result (overall rating): **inconclusive** under the pre-set rules (peak +3.78 ABV points above the style mean, 95% CI +1.58 to +5.99, extends beyond the 99th percentile; only 2.1% of reviews above the peak). Exploratory: aroma, appearance, palate and taste are classified "increasing". Exploratory sensitivity without the 116 flagged ABV beers: overall meets the inverted-U criteria. See `results/03_association_peaks.csv`. Verified by `src/05_verify_association.py`.
- [x] Prediction analysis (`src/04_prediction.py`): test MAE 0.505 (95% CI 0.495–0.515), so **limited accuracy**, with the classification uncertain because the interval includes 0.5. Beats the training-mean baseline; difference from the style-mean baseline is uncertain (no added value shown). See `results/04_prediction_mae.csv`. Verified by `src/06_verify_prediction.py`.
- [x] Reproducibility: `src/07_check_reproducible.py`.
