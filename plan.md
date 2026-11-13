# Plan

_Written before looking at the results. Changes after that point are logged at the bottom with a date and reason._

## Question

Is alcohol by volume (ABV) associated with each of a beer’s five ratings (overall, aroma, appearance, palate, taste), and how accurately can overall ratings be predicted using ABV and beer style? The overall rating remains the primary hypothesis; the other four are exploratory comparisons.

## Theory

First, the user expects the beer's overall rating not to be positively correlated with the ABV. Indeed, beers with a too high ABV tend to be, in the user's experience, less good than those with a moderate alcohol percentage. Therefore, it is expected that Moderate-ABV beers will score higher than both low- and high-ABV beers.. Second, the ABV and beer style aren't expected to give a good prediction of the rating, due to the variation of brewing techniques between different beers with the same ABV and style. 

## Data

<!-- What is in data/raw/, where it came from, and when you got it. -->
The data comes is the Kaggle_Beer_Reviews, from user SWilliams20. It was downloaded from Hugging face on the 5th of November 2026. Link: https://huggingface.co/datasets/SWilliams20/Kaggle_Beer_Reviews

## The test

<!-- The exact analysis you will run: outcome, predictors/groups, model or statistic, and sample restrictions. -->
### Sample and cleaning

- Use individual reviews as observations.
- Exclude rows missing ABV, beer style, beer name, or beer ID.
- Require all five ratings to be present and between 0 and 5 inclusive. Retain zero ratings as an explicit analysis choice; the platform’s documented rating scale remains to be confirmed.
- Investigate suspected invalid ABV values. Do not exclude values solely because they are unusual. Document any additional exclusion rule before applying it.
- For each named reviewer–beer pair, retain the most recent review.
- If the latest reviews share a timestamp, keep one if the records are identical. If they conflict, exclude those tied latest records without substituting an older review.
- Treat each review with a missing reviewer name as a separate anonymous review.
- Record the number of rows removed and the reason at every cleaning step.

### Association analysis

Calculate each style’s mean ABV using distinct beers, with each beer counted once. Subtract this mean from each beer’s ABV to obtain its within-style centred ABV.

Fit a separate regression for each of the five ratings using centred ABV, centred ABV squared, and beer-style indicators. These models allow a curved within-style relationship and different typical ratings across styles.

Report all five fitted relationships, their uncertainty, and the data coverage supporting them. Account for dependence between reviews sharing a beer or reviewer when estimating uncertainty. Treat the overall-rating relationship as the primary hypothesis; the other four are exploratory comparisons.

Interpret results as associations, not causal effects.

### Prediction analysis

Predict individual overall ratings using ABV, ABV squared, and beer-style indicators.

After cleaning, retain beers with more than five reviews. Then retain styles containing more than ten distinct eligible beers.

Randomly assign 80% of eligible beers to training and 20% to testing, keeping all reviews of each beer together. Ensure styles evaluated in testing are represented in training. Fix and record the random seed before splitting.

Use training data only to calculate any centring values, fit models, and construct baselines. Reserve test ratings for final evaluation.

Evaluate predictions using mean absolute error (MAE), measured in rating points. Compare the model against:

- Predicting the training-set mean overall rating for every review.
- Predicting each beer style’s training-set mean overall rating.

## What would count as support — and what would not

<!-- State in advance which result supports the theory, which contradicts it, and which is inconclusive. -->
### Association

An inverted-U relationship in overall ratings would support my expectation if its estimated peak lies within the observed ABV range, with adequate observations on both sides and uncertainty consistent with the proposed pattern.

A clearly increasing, decreasing, or U-shaped relationship would contradict the specific expectation that moderate-ABV beers score highest. An uncertain or approximately flat relationship would be inconclusive.

Report the other four rating relationships regardless of their direction. Do not select only favourable findings.

### Prediction

I consider test-set MAE of 0.5 rating points or less acceptable. MAE above 0.5 would support my expectation of limited predictive accuracy.

Acceptable error alone does not establish that ABV and style are useful predictors. Report improvement over both baselines. If a baseline performs equally well or better, the model has not demonstrated added predictive value against that baseline.

## Changes to this plan

<!-- YYYY-MM-DD — what changed, and why. -->
2026-11-12 - Creation of the plan
2026-11-12 - Added the dataset link (https://huggingface.co/datasets/SWilliams20/Kaggle_Beer_Reviews) to the Data section, so the source can be found again. No change to the question, test, or support criteria.
2026-11-12 - Question widened to ask about all five ratings, to match the association test, which already models all five. The overall rating stays the primary hypothesis and the other four stay exploratory. No change to the test or support criteria. Made before any association or prediction results were seen.
2026-11-13 - Made the association support criteria precise, and added one exploratory sensitivity check. Both agreed with the user before any association results were seen. All tests use the 95% level. Uncertainty is two-way clustered by beer and reviewer, with each anonymous review counted as its own reviewer. The peak is at centred ABV = -b1/(2*b2), and its interval comes from the delta method. "Observed range" means the 1st-99th percentile of centred ABV across reviews.
  - Supports the inverted U: b2 < 0 with its 95% interval excluding 0, AND the peak's 95% interval lies inside the observed range, AND at least 5% of reviews lie on each side of the peak.
  - Contradicts (U-shaped): b2 > 0 with its 95% interval excluding 0.
  - Contradicts (increasing / decreasing): not one of the above, and the fitted slope (b1 + 2*b2*x) is clearly positive (or clearly negative) at both ends of the observed range, meaning its 95% interval excludes 0 with the same sign at the 1st and 99th percentiles.
  - Inconclusive: anything else.
  - Sensitivity check (exploratory): rerun all five models without the 116 beers flagged for unusual ABV (ABV <= 0.5% or > 20%, listed in results/01_clean_abv_flags.csv). The style means are recomputed without them. This shows whether a few extreme beers drive the curve. The main test is unchanged.
2026-11-13 - Made the prediction analysis precise, agreed with the user before any prediction result was seen. Eligibility, beer-level split and training-only calculations are unchanged.
  - Split: stratified by style. For a style with n eligible beers, n_test = floor(0.2*n + 0.5) and the rest are training. Styles are taken in alphabetical order and beers within a style sorted by beer_beerid; one random permutation per style, and its first n_test beers are test. Seed 20261113, split into two independent streams with numpy SeedSequence(20261113).spawn(2): stream 1 for the split, stream 2 for the bootstrap. The split is saved as results/04_prediction_split.csv.
  - Predictors: within-style centred ABV and its square, with style means from distinct training beers only, plus style indicators. This is a modelling choice: it can give different predictions from raw ABV and raw ABV squared. Predictions are not clipped; any outside 0-5 are reported.
  - Accuracy verdict: measured test MAE <= 0.5 is acceptable; > 0.5 is limited accuracy. The 95% interval is reported separately. If it includes 0.5, the classification is described as uncertain. The threshold itself is not changed.
  - Improvement over each baseline = baseline MAE - model MAE, reported in rating points with its 95% interval. Interval entirely above 0: supports improvement by the model. Entirely below 0: supports better performance by the baseline. Includes 0: the difference is uncertain (not evidence that they perform equally well).
  - Uncertainty: paired bootstrap over test beers, 2,000 repetitions, resampling with replacement. The same sampled beers are used for the model and both baselines, keeping all reviews of each sampled beer and its multiplicity. MAEs are review-weighted. The model and baselines stay fixed. 95% percentile intervals (2.5th and 97.5th percentiles). These intervals do not include retraining variability and do not fully account for dependence between different beers reviewed by the same people.
