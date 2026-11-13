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
uv run python src/02_check_clean_reproducible.py # rerun cleaning, check it matches
uv run python src/03_association.py              # ABV vs the five ratings
uv run python src/04_prediction.py               # predict overall rating, test MAE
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
| `user_checks.md` | Checks the human made by hand |
| `by_hand_checks.ipynb` | Notebook where the human checks the agent's statements |

## How results are checked

The code is written by an AI agent (Claude Code) following [`AGENTS.md`](AGENTS.md). To keep it honest:

- The test is fixed in `plan.md` before results are seen. Any change is dated and explained there.
- Any analysis that isn't in the plan is labelled **exploratory** in its file name.
- The agent logs its own errors in `mistakes.md` before fixing them.
- The human checks the agent's claims independently in `user_checks.md` and `by_hand_checks.ipynb`. The agent never edits these files.

## Status

- [x] Project set up
- [x] Exploratory data report (`src/00_exploratory_data_report.py`)
- [x] Plan written (`plan.md`, 12 November 2026)
- [x] Cleaning (`src/01_clean.py`): 1,586,614 → 1,504,382 reviews. See `results/01_clean_log.csv`.
- [x] Association analysis: ABV vs the five ratings (`src/03_association.py`). Primary result (overall rating): **inconclusive** under the pre-set rules. See `results/03_association_peaks.csv`.
- [x] Prediction analysis (`src/04_prediction.py`): test MAE 0.505, so **limited accuracy** (> 0.5), but the 95% interval (0.495–0.515) includes 0.5, so the classification is uncertain. The model beats the training-mean baseline; its difference from the style-mean baseline is uncertain. See `results/04_prediction_mae.csv`.
