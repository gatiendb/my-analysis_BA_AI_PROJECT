# User checks

Checks I made by hand on the data, code or results. Newest at the bottom.
This file is written by the human only. The agent never edits it.

<!--
## YYYY-MM-DD — short title

- **What I checked:** (file, script, number or claim)
- **How:** (what I did by hand)
- **Result:** (matched / did not match, and what I saw)
- **Follow-up:** (none, or what needs to change; link to mistakes.md if relevant)
-->

## Initial data and cleaning checks — by_hand_checks.ipynb

- **What I checked:** Three statements from the agent’s initial data report, followed by a check of repeated reviewer–beer pairs.
- **How:** I used pandas in my own notebook to calculate the quantities from the raw CSV and compare them with the agent’s statements.

### 1. Number of distinct beer names

→ Agent’s claim: 56,857 distinct beer names.
→ My check: `df['beer_name'].nunique() == 56857`
→ Output: True.
⇒ SAME → CHECK ✓

This checks distinct names, rather than distinct beers: different beers can share a name.

### 2. Dataset dimensions

→ Agent’s claim: 1,586,614 rows and 13 columns.
→ My check: `df.shape == (1586614, 13)`
→ Output: True.
⇒ SAME → CHECK ✓

### 3. Missing ABV values

→ Agent’s claim: 67,785 missing ABV values, approximately 4.27% of rows.
→ I counted missing values using `df['beer_abv'].isna().sum()`
and divided that count by the total number of rows.
→ The count matched exactly, and the proportion matched the
reported rounded percentage.
⇒ CHECK ✓

### 4. Repeated reviewer–beer pairs

→ I selected rows with a reviewer name and a recorded ABV.
→ I compared the number of rows with the number remaining after
`drop_duplicates(['review_profilename', 'beer_beerid'])`.
→ Difference: 14,441 rows.

At first, this looked inconsistent with the agent’s removal of
14,435 older reviews: my count was 6 higher.

The cleaning log reports a separate step removing 12 conflicting
latest reviews belonging to 6 tied pairs. A simple
`drop_duplicates` keeps one row from each pair, whereas the plan
requires removing both conflicting rows.

Therefore:
→ Simple duplicate removal: 14,441 rows.
→ Planned removal: 14,435 older reviews + 12 conflicting tied
reviews = 14,447 rows.
→ The extra 6 removals account for the remaining member of
each conflicting pair.
⇒ The counts reconcile → CHECK ✓

### Conclusion and limits

The three initial data claims matched my calculations. The
apparent cleaning-count discrepancy was explained by the
different treatment of conflicting tied reviews.

My duplicate-count calculation checks the arithmetic of this
explanation. It does not independently establish that the six
pairs were conflicting latest reviews or verify every retained row.

- **Follow-up:** No unresolved discrepancy in these checks.

## 2026-11-28 — Checking the overall-rating peak and support criteria

- **What I checked:** The estimated peak and the three conditions for supporting an inverted-U relationship in overall ratings.
- **Files used:** `plan.md`, `results/03_association_coefficients.csv` and `results/03_association_peaks.csv`.
- **How:** I recalculated the peak using a calculator, then compared the reported intervals and review shares with the rules in the plan.

### Peak calculation

→ Coefficient of cABV: b1 ≈ 0.019859
→ Coefficient of cABV²: b2 ≈ −0.00262423

Peak = −b1 / (2 × b2) ≈ 3.783799

↳ AI value ≈ 3.783799
⇒ SAME to the precision checked → CHECK ✓

This means approximately 3.78 ABV percentage points above the beer style’s mean, rather than an absolute ABV of 3.78%.

### Three criteria

1. **Curve bends downward (∩)?**
   → The 95% confidence interval for b2 is approximately
   [−0.00412, −0.00113].
   → The entire interval is below zero.
   ⇒ PASS ✓

2. **Entire peak interval inside the observed range?**
   → Peak interval: [1.58, 5.99].
   → Observed range, defined in the plan as the 1st–99th
   percentile of centred ABV: [−2.41, 5.30].
   → 5.99 goes beyond 5.30.
   ⇒ FAIL

3. **Enough reviews on both sides of the estimated peak?**
   → Required: at least 5% on each side.
   → Left: 97.93%; right: 2.07%.
   → Too few reviews are on the right.
   ⇒ FAIL

I used the guided run’s result files and recalculated the peak using a calculator.

### Conclusion and limits

Only one of the three support conditions passes. The fitted curve bends downward, but this is insufficient to establish the inverted-U pattern required by my plan. This is consistent with the agent’s inconclusive primary result.

This check verifies the peak arithmetic and the application of the support criteria. It does not independently verify the regression coefficients or confidence intervals.

- **Follow-up:** No discrepancy found in the calculations and criteria checked.

## 2026-11-28 — Autonomous run: MAE check

- **What I checked:** The three reported test MAEs and the model’s improvement over both baselines in `results/04_prediction_mae.csv`.
- **How:** In `by_hand_checks.ipynb`, section “Autonomous Run - MAE Check”, I ran a separate calculation using code supplied by ChatGPT. Starting from the saved test ratings and predictions, I calculated absolute errors and averaged them across reviews. The code and outputs are recorded in the notebook.
- **Result:**
  → Model MAE: 0.50491284
  → Training-mean baseline MAE: 0.54858523
  → Style-mean baseline MAE: 0.50494858
  → Improvement over training mean: 0.04367238
  → Improvement over style mean: 0.00003574

  All five values matched the agent’s results to eight decimal places.
  ⇒ CHECK ✓

  The checks were based on the [result table](autonomous_run/results/04_prediction_mae.csv) and conducted in the [autonomous run's notebook](autonomous_run/by_hand_checks.ipynb).  

- **Limits:** This checks the error arithmetic using saved predictions. It does not independently verify model fitting, train/test separation, or confidence intervals.
- **Follow-up:** No discrepancy found in the quantities checked.