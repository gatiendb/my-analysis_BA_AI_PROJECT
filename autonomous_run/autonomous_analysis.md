# ABV and beer ratings: autonomous analysis

_Written by the agent (Claude Code, model `claude-opus-5-5`) on 2026-11-24 from its own computations in this copy of the project. At the time of writing, no result here had been checked by the human. How the run went is described in [`autonomous_run_log.md`](autonomous_run_log.md)._

> **Update, 2026-11-28 (after the run).**
> - **Human check:** the human checked the MAE arithmetic of the prediction results. The three test MAEs and both improvements in [`results/04_prediction_mae.csv`](results/04_prediction_mae.csv) were recomputed from the saved test predictions in [`by_hand_checks.ipynb`](by_hand_checks.ipynb), section "Autonomous Run - MAE Check". All five values matched to eight decimal places. The record is in [`../user_checks.md`](../user_checks.md). This check covers the error arithmetic only, not the model fit, the train/test split or the confidence intervals. No other result in this report has been checked by the human.
> - **Reporting corrections:** on the same date, effect-size wording was added or revised in sections 4, 5 and 8. These are arithmetic on the reported coefficients. No estimate, sample or verdict changed.

## 1. Question and prior expectation

From [`plan.md`](plan.md):

- **Question.** Is a beer's alcohol by volume (ABV) associated with each of its five ratings (overall, aroma, appearance, palate, taste)? How accurately can the overall rating be predicted from ABV and beer style?
- **Primary hypothesis.** The overall rating. The other four ratings are exploratory comparisons.
- **Expectation, stated before results.** Within a style, moderate-ABV beers score higher than both lower- and higher-ABV beers (an inverted U). ABV and style are not expected to predict ratings well (test MAE above 0.5 rating points).

All results are **associations** in observational review data. They say nothing about what would happen to a beer's ratings if its ABV were changed.

## 2. Data, cleaning and final samples

**Data.** `data/raw/beer_reviews.csv` (Kaggle_Beer_Reviews, Hugging Face), 1,586,614 reviews, 13 columns. Its SHA-256 matches the value in `data/README.md`. Raw description: [`results/00_exploratory_data_report.md`](results/00_exploratory_data_report.md) (made by `src/00_exploratory_data_report.py`).

**Cleaning** (`src/01_clean.py`, log in [`results/01_clean_log.csv`](results/01_clean_log.csv)):

| Step (plan.md rule) | Removed | Remaining |
|---|---:|---:|
| Raw file | | 1,586,614 |
| Missing ABV | 67,785 | 1,518,829 |
| Missing style / beer name / beer ID | 0 / 0 / 0 | 1,518,829 |
| A rating missing or outside 0–5 | 0 | 1,518,829 |
| Unusual ABV (≤ 0.5% or > 20%): flagged, not removed | 0 | 1,518,829 |
| Older review of a named reviewer–beer pair | 14,435 | 1,504,394 |
| Tied latest reviews that are identical (keep one) | 0 (0 pairs) | 1,504,394 |
| Tied latest reviews that conflict (all excluded, no older substitute) | 12 (6 pairs) | **1,504,382** |

- 7 reviews with a rating of 0 are kept, as the plan says.
- 336 reviews with no reviewer name are kept. Each one is treated as a separate anonymous reviewer.
- The cleaned sample has 49,012 beers, 104 styles and 32,908 named reviewers.
- 116 beers have unusual ABV: 98 at ≤ 0.5% and 18 above 20%. They are listed in [`results/01_clean_abv_flags.csv`](results/01_clean_abv_flags.csv) and kept. No ABV value is ≤ 0 or ≥ 100%, so none was treated as impossible.

**Association sample.** All 1,504,382 cleaned reviews, 49,012 beers, 104 styles and 33,244 reviewer clusters (32,908 named reviewers + 336 anonymous). Every style has at least two beers, so no style has a centred ABV of exactly 0 for all its reviews. ([`results/03_association_coverage.csv`](results/03_association_coverage.csv))

**Prediction sample** ([`results/04_prediction_sample.csv`](results/04_prediction_sample.csv)):

- Beers with more than five reviews: 17,189 beers, 1,440,766 reviews.
- Then styles with more than ten such beers: 17,173 beers, 1,439,665 reviews, 102 styles. Two styles drop out, each with 8 eligible beers.
- Training set: 13,740 beers, 1,162,069 reviews.
- Test set: 3,433 beers, 277,596 reviews.
- Both sets cover all 102 styles.

## 3. Methods and uncertainty

**Association** (`src/03_association.py`):

- **Centred ABV.** c = a beer's ABV minus the mean ABV of the distinct beers in its style, with each beer counted once.
- **Model.** For each rating y, an OLS fit of y = style intercepts + b1·c + b2·c² across all reviews.
- **Uncertainty.** Standard errors are two-way clustered by beer and by reviewer (Cameron–Gelbach–Miller, as implemented in statsmodels 0.15.0, with its small-sample factors). Each anonymous review is its own reviewer cluster. 95% intervals use ±1.96 SE.
- **Peak** = −b1/(2·b2). Its interval comes from the delta method.
- **Observed range** = the 1st to 99th percentile of c across reviews: −2.41 to +5.30 ABV points.
- **Verdict rules.** These are the 2026-11-13 rules in `plan.md`. They are applied mechanically, and each condition is written out as a column in [`results/03_association_peaks.csv`](results/03_association_peaks.csv).
- **Exploratory sensitivity check.** The same five models are refitted without the 116 flagged beers, with style means recomputed. Output: [`results/03_association_exploratory_sensitivity.csv`](results/03_association_exploratory_sensitivity.csv).

**Prediction** (`src/04_prediction.py`):

- **Split.** Stratified by style at the beer level: n_test = floor(0.2n + 0.5) per style.
- **Seed.** `SeedSequence(20261113).spawn(2)`. Stream 1 drives the split and stream 2 the bootstrap. The split is saved in [`results/04_prediction_split.csv`](results/04_prediction_split.csv).
- **Model.** OLS of overall rating on c, c² and style indicators. Style mean ABV comes from distinct training beers only. The fitted coefficients are in [`results/04_prediction_coefficients.csv`](results/04_prediction_coefficients.csv).
- **Baselines.** The training-set mean overall rating, and each style's training-set mean overall rating.
- **Accuracy and uncertainty.** MAE is review-weighted. The 95% intervals come from a paired percentile bootstrap that resamples test beers 2,000 times, with the model and baselines held fixed.
- **What the intervals leave out.** As `plan.md` says, they do not include retraining variability. They also do not fully account for different beers being reviewed by the same people.

## 4. Primary association finding: overall rating

From [`results/03_association_coefficients.csv`](results/03_association_coefficients.csv) and [`results/03_association_peaks.csv`](results/03_association_peaks.csv):

| Quantity | Estimate | 95% CI |
|---|---:|---:|
| b1 (slope at the style mean) | 0.0199 | 0.0097 to 0.0300 |
| b2 (curvature) | −0.00262 | −0.00412 to −0.00113 |
| Peak (centred ABV) | +3.78 | +1.58 to +5.99 |
| Slope at P1 (c = −2.41) | 0.0325 | 0.0178 to 0.0472 |
| Slope at P99 (c = +5.30) | −0.0079 | −0.0227 to +0.0068 |
| Share of reviews below / above the peak | 97.9% / 2.1% | |

How the 2026-11-13 rules apply:

- b2 is negative and its interval excludes 0. This condition is **met**.
- The peak's interval (+1.58 to +5.99) does **not** lie inside the observed range: its upper end is above P99 (+5.30). This condition is **not met**.
- Only 2.1% of reviews lie above the peak, below the 5% required. This condition is **not met**.
- The curve is not U-shaped (b2 is not positive).
- The curve is not clearly increasing, because the slope at P99 has an interval that includes 0.
- It is not clearly decreasing either.

**Verdict: inconclusive** under the pre-set rules.

The estimated curve does bend downward. Within a style, ratings rise with ABV above the style average and level off towards the top of the observed range. But the estimated peak sits close to the upper edge of the data, too few reviews lie beyond it, and its uncertainty runs past that edge. So the data do not establish the specific pattern the plan requires: a peak inside the range with a decline after it.

**The effect is small.** From the fitted b1 and b2 over the observed range:

- At P1 (−2.41), the fitted overall rating is about 0.06 points below a style-average-ABV beer.
- At the peak, it is about 0.04 points above.
- _Added 2026-11-28:_ from P1 to P99 (endpoint to endpoint), the fitted difference is 0.095 points.

That is small next to the rating's standard deviation of 0.72 ([`results/00_exploratory_data_report.md`](results/00_exploratory_data_report.md)). These differences are arithmetic on the reported coefficients, not a separate analysis.

## 5. Exploratory outcomes and sensitivity

**The four other ratings (exploratory, full sample).** All four have b2 < 0 with intervals excluding 0, and peaks far to the right: +7.7 to +9.1 ABV points, beyond P99. Fewer than 0.6% of reviews lie above each peak. For all four, the slope's interval is above 0 at both P1 and P99. Under the plan's rules each is therefore classified **"contradicts: increasing"**: within the observed range, stronger-than-style beers get higher aroma, appearance, palate and taste ratings, flattening somewhat at the high end.

| Rating | b1 [95% CI] | b2 [95% CI] | Peak [95% CI] | Slope at P99 [95% CI] | Verdict |
|---|---|---|---|---|---|
| aroma | 0.061 [0.052, 0.071] | −0.0034 [−0.0047, −0.0020] | 9.06 [5.87, 12.25] | 0.025 [0.013, 0.038] | contradicts: increasing |
| appearance | 0.033 [0.025, 0.040] | −0.0021 [−0.0031, −0.0011] | 7.65 [4.72, 10.59] | 0.010 [0.001, 0.019] | contradicts: increasing |
| palate | 0.057 [0.047, 0.066] | −0.0036 [−0.0050, −0.0022] | 7.80 [5.24, 10.36] | 0.018 [0.006, 0.031] | contradicts: increasing |
| taste | 0.059 [0.048, 0.070] | −0.0037 [−0.0053, −0.0022] | 7.92 [5.08, 10.76] | 0.020 [0.005, 0.034] | contradicts: increasing |

_Added 2026-11-28._ The fitted differences from P1 to P99, endpoint to endpoint, are arithmetic on the coefficients above:

| Rating | P1 to P99 |
|---|---|
| aroma | 0.397 |
| appearance | 0.205 |
| palate | 0.356 |
| taste | 0.371 |

These are several times the overall-rating difference (0.095).

The fitted curves for all five ratings, with 95% bands over the P1–P99 range, are in [`results/03_association_curves.png`](results/03_association_curves.png).

**Sensitivity check without the 116 flagged beers (exploratory).** This removes 1,762 reviews and leaves 1,502,620 reviews in 48,896 beers. The observed range becomes −2.35 to +5.13.

| Rating | b2 [95% CI] | Peak [95% CI] | Share above peak | Verdict |
|---|---|---|---:|---|
| overall | −0.0081 [−0.0111, −0.0050] | 2.15 [1.51, 2.79] | 5.6% | supports inverted U |
| aroma | −0.0075 [−0.0101, −0.0050] | 4.86 [3.57, 6.15] | 1.2% | inconclusive |
| appearance | −0.0053 [−0.0076, −0.0031] | 3.93 [2.70, 5.17] | 2.0% | inconclusive |
| palate | −0.0082 [−0.0108, −0.0056] | 4.25 [3.22, 5.28] | 1.7% | inconclusive |
| taste | −0.0087 [−0.0117, −0.0058] | 4.18 [3.10, 5.26] | 1.7% | inconclusive |

Without the flagged beers, the curvature for every rating is about 2.2 to 3.1 times stronger and the peaks move left. For the overall rating, all three support conditions are then met. The share of reviews above the peak (5.6%) clears the 5% threshold by a small margin.

This is an **exploratory** result. It does not replace the primary verdict, which is inconclusive. It shows that the primary classification depends on a small number of beers at the extremes of ABV: 116 of 49,012 beers, about 0.12% of reviews. The check removes the lowest-ABV and highest-ABV flagged beers together, so it cannot say which group, or the combination, drives the change.

## 6. Prediction accuracy and improvement over baselines

From [`results/04_prediction_mae.csv`](results/04_prediction_mae.csv) (figure: [`results/04_prediction_mae.png`](results/04_prediction_mae.png)):

| Quantity (test set) | Estimate | 95% bootstrap CI |
|---|---:|---:|
| MAE, model (centred ABV + ABV² + style) | 0.5049 | 0.4949 to 0.5154 |
| MAE, baseline: training mean (3.826) | 0.5486 | 0.5358 to 0.5636 |
| MAE, baseline: training style mean | 0.5049 | 0.4952 to 0.5153 |
| Improvement over training mean | +0.0437 | +0.0351 to +0.0529 |
| Improvement over training style mean | +0.00004 | −0.00092 to +0.00089 |

- **Accuracy verdict.** Test MAE is 0.505, above 0.5, so the model has **limited accuracy** under the plan's threshold. This is in line with the prior expectation. But the 95% interval (0.495–0.515) includes 0.5, so, as the plan specifies, this classification is **uncertain**.
- **Against the training mean.** The model is better. The interval for the improvement lies entirely above 0, so this supports improvement by the model.
- **Against the style mean.** The difference is about 0.00004 rating points and its interval includes 0, so the difference is **uncertain**. This is not evidence that the two perform equally well. It does mean the model has **not demonstrated added predictive value** over predicting each style's average.
- **Where the model's gain comes from.** Practically all of its gain over the grand mean comes from the style indicators. Adding ABV within style contributes no detectable improvement in MAE.
- **Out-of-range predictions.** None of the model's test predictions falls outside 0–5. They range from 0.90 to 4.13.

## 7. Are the prespecified decision criteria met?

| Criterion (plan.md) | Outcome |
|---|---|
| Inverted U in overall rating (primary) | **Not met: inconclusive.** b2 < 0 is met. The peak's interval inside P1–P99 is not met, and neither is the requirement of ≥ 5% of reviews on each side. Not U-shaped, not clearly increasing or decreasing. |
| Other four ratings (exploratory) | All four: "contradicts: increasing" |
| Sensitivity without flagged ABV beers (exploratory) | Overall: supports inverted U. Other four: inconclusive. Does not change the primary verdict. |
| Test MAE ≤ 0.5 acceptable / > 0.5 limited | 0.505: **limited accuracy**, uncertain classification (the interval includes 0.5) |
| Improvement over training mean | Supported (interval above 0) |
| Improvement over training style mean | Uncertain (interval includes 0). The model has not shown added value over this baseline. |

## 8. Limitations and scope

- **Association, not causation.** ABV goes together with many other features of a beer (brewery, price, ageing, hype, who chooses to review it). The within-style design removes average style differences, not these.
- **Who reviews what.** Reviewers choose which beers to review. Strong beers may be reviewed mostly by enthusiasts who rate generously, so the curves describe this platform's reviewers, not drinkers in general.
- **Sensitivity to extremes.** The primary verdict depends on the beers at the extremes of ABV within their styles: removing 0.12% of reviews moves the overall-rating verdict from inconclusive to supporting. A quadratic is a rigid shape, and a few far-out points can pull its curvature.
- **Effect size** (revised 2026-11-28). For overall rating, the fitted differences are in the hundredths of a rating point: 0.095 from P1 to P99. For the four exploratory ratings, the P1-to-P99 differences are larger: 0.205 (appearance) to 0.397 (aroma). The original wording, "a few hundredths to about a tenth", understated these exploratory differences.
- **Uncertainty assumptions.** Clustered standard errors assume many clusters, which holds here (49,012 beers and 33,244 reviewer clusters). The two-way clustering does not model any other dependence, for example over time. The prediction intervals ignore retraining variability and dependence through shared reviewers (`plan.md`).
- **Choices fixed by the plan.** Zero ratings are kept, although the platform's rating scale is unconfirmed (7 reviews). The ABV values are as recorded; one flagged beer at 0.01% looks doubtful (see `data/README.md`) and is kept.
- **A single split.** The prediction result is for one random split at a fixed seed. With 3,433 test beers, the bootstrap intervals are narrow, but another split could give a slightly different MAE around the 0.5 threshold.
- **Scope.** The conclusions apply to this dataset: reviews mostly from 2008–2011, of beers with a recorded ABV. The project does not document which review platform the data come from.

## Supporting files

| Claim | Script | Result files |
|---|---|---|
| Raw description | `src/00_exploratory_data_report.py` | `results/00_exploratory_data_report.md` |
| Cleaning counts and flags | `src/01_clean.py` | `results/01_clean_log.csv`, `results/01_clean_abv_flags.csv` |
| Cleaning verified | `src/02_verify_clean.py` | `results/02_verify_clean.csv` |
| Association, verdicts, coverage, figure, sensitivity | `src/03_association.py` | `results/03_association_*.csv`, `results/03_association_curves.png` |
| Prediction | `src/04_prediction.py` | `results/04_prediction_*.csv`, `results/04_prediction_mae.png` |
| Association verified | `src/05_verify_association.py` | `results/05_verify_association.csv` |
| Prediction verified | `src/06_verify_prediction.py` | `results/06_verify_prediction.csv` |
| Outputs reproduce on rerun | `src/07_check_reproducible.py` | `results/07_check_reproducible.csv` |
