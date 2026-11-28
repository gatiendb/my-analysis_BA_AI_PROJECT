# Guided run: analysis write-up

This is the final write-up of the **guided run**, the analysis supervised step by step from 5 to 13 November 2026, at the repository root.

- Every number comes from the guided run's saved results in [`results/`](results/), made by the scripts in [`src/`](src/).
- No new analysis was run for this write-up. The only arithmetic added is the fitted rating differences in the association section, computed from the saved coefficients and labelled as such.
- The autonomous run's results are reported separately in [`autonomous_run/autonomous_analysis.md`](autonomous_run/autonomous_analysis.md) and are not used here.

## Question and expectation

From [`plan.md`](plan.md):

1. Is a beer's alcohol by volume (ABV) associated with each of its five ratings (overall, aroma, appearance, palate, taste)? Overall rating is the primary hypothesis; the other four are exploratory.
2. How accurately can the overall rating be predicted from ABV and beer style?

**Expectation, stated before results:**
- Moderate-ABV beers score higher than both low- and high-ABV beers, an "inverted U".
- ABV and style are not expected to predict ratings well.

## Data and cleaning

**Data:** `Kaggle_Beer_Reviews` (Hugging Face), 1,586,614 reviews and 13 columns. See [`data/README.md`](data/README.md) and [`results/00_exploratory_data_report.md`](results/00_exploratory_data_report.md). That report was regenerated on 28 November 2026 to remove reviewer usernames. Its counts are unchanged, and no analysis below uses it.

**Cleaning** follows `plan.md`; full log in [`results/01_clean_log.csv`](results/01_clean_log.csv), made by [`src/01_clean.py`](src/01_clean.py).

| Step | Removed | Rows left |
|---|---|---|
| Missing ABV, style, name or beer ID (all were missing ABV) | 67,785 | 1,518,829 |
| Same reviewer and beer: older reviews dropped | 14,435 | 1,504,394 |
| Tied latest reviews that conflict: all dropped (6 pairs) | 12 | 1,504,382 |
| Identical ties, anonymous reviews, invalid ratings | 0 | 1,504,382 |

- The final sample is **1,504,382 reviews**, covering 49,012 beers, 104 styles, 32,908 named reviewers and 336 anonymous reviews ([`results/03_association_coverage.csv`](results/03_association_coverage.csv)).
- The 7 zero scores are kept, as the plan states.
- 116 beers with unusual ABV (≤ 0.5% or > 20%) are flagged and kept ([`results/01_clean_abv_flags.csv`](results/01_clean_abv_flags.csv)).
- A rerun of the cleaning into a temporary folder gave an identical dataset, log and flag list ([`results/02_check_clean_reproducible.csv`](results/02_check_clean_reproducible.csv), 6/6 PASS, from [`src/02_check_clean_reproducible.py`](src/02_check_clean_reproducible.py)). This shows determinism, not correctness.

## Methods

### Association
Script: [`src/03_association.py`](src/03_association.py).

- **Centred ABV (cABV):** a beer's ABV minus its style's mean ABV, with the mean taken over distinct beers.
- **Model:** for each rating, rating = style effect + b1·cABV + b2·cABV², fitted by least squares. Style effects are absorbed by within-style demeaning.
- **Uncertainty:** standard errors clustered two ways, by beer and by reviewer. 95% intervals use the normal approximation.
- **Peak:** −b1/(2·b2), with a delta-method interval.
- **Verdict rules,** fixed in `plan.md` before results (change log, 13 November). Support for an inverted U needs all three of:
  - b2 < 0 with its interval excluding 0;
  - the peak's interval inside the 1st–99th percentile of cABV;
  - at least 5% of reviews on each side of the peak.
- **Exploratory sensitivity check:** the same models without the 116 flagged beers, both the lowest and the highest ABV.

### Prediction
Script: [`src/04_prediction.py`](src/04_prediction.py).

- **Eligibility:** beers with more than 5 reviews, then styles with more than 10 such beers.
- **Split:** beers are split 80/20 within each style, with seed 20261113. The split is saved per beer in [`results/04_prediction_split.csv`](results/04_prediction_split.csv).
- **Model:** style indicators + cABV + cABV², with style means from training beers only. This is a modelling choice and can differ from using raw ABV.
- **Baselines:** the training mean, and each style's training mean.
- **Metric:** test MAE, in rating points.
- **Uncertainty:** a paired, review-weighted bootstrap over test beers, with 2,000 repetitions and 95% percentile intervals.

## Findings

### Primary: ABV and overall rating, **inconclusive**

| | Estimate | 95% interval |
|---|---|---|
| b1 (cABV) | 0.0199 | 0.0097 to 0.0300 |
| b2 (cABV²) | −0.00262 | −0.00412 to −0.00113 |
| Peak (ABV points above style mean) | +3.78 | +1.58 to +5.99 |

Sources: [`results/03_association_coefficients.csv`](results/03_association_coefficients.csv), [`results/03_association_peaks.csv`](results/03_association_peaks.csv).

Of the three conditions:
- **Met:** the curve bends downward.
- **Not met:** the peak's interval runs past the 99th percentile of cABV (+5.30).
- **Not met:** only 2.07% of reviews lie above the peak, against the 5% required.

Under the pre-set rules the primary result is **inconclusive**: the data neither support nor contradict the inverted U.

**Effect size** (arithmetic on the saved coefficients, fitted value = b1·c + b2·c²):

- **Relative to cABV = 0** (a beer at its style's mean ABV): the fitted overall rating is 0.063 points lower at the 1st percentile of cABV (P1 = −2.41) and 0.038 points higher at the peak (+3.78).
- **Endpoint to endpoint:** the fitted difference from P1 to P99 (+5.30) is 0.095 points.

These are differences of hundredths of a rating point on a 0–5 scale.

### Exploratory: the other four ratings, **"contradicts: increasing"**
- For aroma, appearance, palate and taste, b2 is also negative, but the peaks lie far to the right (+7.7 to +9.1), beyond the observed range.
- The fitted slope's interval is above 0 at both ends of the observed range.
- Under the rules each is classified as **increasing**: within a style, stronger beers get higher ratings on these four dimensions across the observed range ([`results/03_association_peaks.csv`](results/03_association_peaks.csv)).
- **Effect size** (arithmetic on the saved coefficients): the fitted differences from P1 to P99 are larger than for overall rating:

  | Rating | P1 to P99 | At P1, relative to cABV = 0 | At P99, relative to cABV = 0 |
  |---|---|---|---|
  | Aroma | 0.397 | −0.167 | +0.230 |
  | Appearance | 0.205 | −0.092 | +0.114 |
  | Palate | 0.356 | −0.158 | +0.199 |
  | Taste | 0.371 | −0.164 | +0.208 |

  These ratings are exploratory.

### Exploratory sensitivity check: without the 116 flagged beers
Source: [`results/03_association_exploratory_sensitivity.csv`](results/03_association_exploratory_sensitivity.csv).

- **Overall rating meets the inverted-U rules:** the peak is at +2.15 (95% interval +1.51 to +2.79), with 5.63% of reviews above it.
- **The other four ratings become inconclusive.**
- **What this can and can't say:**
  - The check removes 1,762 reviews (0.1%).
  - It removes the low-ABV and high-ABV flagged beers together, so it can't say which group, or the combination, drives the change. See [`mistakes.md`](mistakes.md) for an earlier wrong attribution.
  - It is exploratory and doesn't replace the primary verdict.

### Prediction
Sources: [`results/04_prediction_sample.csv`](results/04_prediction_sample.csv), [`results/04_prediction_mae.csv`](results/04_prediction_mae.csv), [`results/04_prediction_coefficients.csv`](results/04_prediction_coefficients.csv).

- **Sample:**
  - 17,173 eligible beers in 102 styles.
  - Training set: 13,740 beers, 1,162,069 reviews.
  - Test set: 3,433 beers, 277,596 reviews.

| Method | Test MAE | 95% interval |
|---|---|---|
| Model: style + cABV + cABV² | 0.5049 | 0.4949 to 0.5154 |
| Baseline: training mean | 0.5486 | 0.5358 to 0.5636 |
| Baseline: style training mean | 0.5049 | 0.4952 to 0.5153 |

- **Accuracy:**
  - The measured MAE is 0.5049, which is above 0.5, so the verdict is **limited accuracy**, in line with the expectation.
  - The interval includes 0.5, so this classification is **uncertain**.
- **Against the training-mean baseline:** the improvement is **+0.0437** rating points (+0.0351 to +0.0529). This supports improvement by the model.
- **Against the style-mean baseline:** the improvement is **+0.00004** rating points (−0.0009 to +0.0009). The difference is **uncertain**. It is not evidence that the two perform equally well, but no added value from ABV is shown.
- **Other facts:**
  - No test prediction fell outside 0–5.
  - The training fit gives b1 = 0.0183 and b2 = −0.0036.

## Uncertainty and limitations

- **Association, not causation.** The models describe how ratings vary with ABV within a style; they don't show that ABV causes ratings.
- **Primary versus exploratory.** Only the overall-rating association is the primary test. The four other ratings and the sensitivity check are exploratory.
- **Extreme values matter.** The primary verdict changes when 116 beers (0.1% of reviews) are removed, and the check can't attribute the change to either ABV group.
- **The bootstrap intervals** reflect resampling of test beers with a fixed fitted model. They don't include retraining variability, and they don't fully account for the same reviewers rating many beers, including reviewers who appear in both training and testing.
- **Implementation conventions not fixed by the plan:** the finite-sample correction for clustered standard errors, and the normal (not t) critical value. A separately written implementation, in the autonomous run, gave standard errors 0.0035% larger, with no change in any verdict ([`workflow_comparison.md`](workflow_comparison.md)).
- **Saved verification records.**
  - The guided run's correctness checks are assertions inside `src/01_clean.py`, `src/03_association.py` and `src/04_prediction.py`. They stop the script on failure, but leave no saved table apart from the cleaning rerun check.
  - Human checks of selected numbers are in [`user_checks.md`](user_checks.md) and [`by_hand_checks.ipynb`](by_hand_checks.ipynb).
  - Errors and their handling are in [`mistakes.md`](mistakes.md) and [`error_analysis.md`](error_analysis.md).
- **Data.** The rating scale's documented minimum is unconfirmed, and the 7 zero scores were kept. ABV is missing for 4.27% of raw rows, which were excluded.
