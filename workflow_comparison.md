# Guided versus autonomous analysis

## How the runs differed

In the first run, I supervised the analysis step by step. In the
second, I asked the agent to implement the same analysis in a fresh
session, using the existing plan and project instructions.

According to the autonomous run log, the second session started
with the analysis scripts and generated outputs removed. It completed
the implementation without further human guidance.

Both runs used the same dataset and analysis plan. This compares
two implementations and workflows, rather than two different
statistical approaches.

## Comparison of saved results

| Item | Guided run | Autonomous run |
|---|---|---|
| Cleaned reviews | 1,504,382 | 1,504,382 |
| Prediction training reviews | 1,162,069 | 1,162,069 |
| Prediction test reviews | 277,596 | 277,596 |
| Beer train/test assignments | All 17,173 assignments match | All 17,173 assignments match |
| Primary association verdict | Inconclusive | Inconclusive |
| Four exploratory rating verdicts | Increasing under the planned rules | Increasing under the planned rules |
| Sensitivity result for overall rating | Supports inverted U | Supports inverted U |

The association coefficients agree to numerical precision: the
largest absolute difference across the five main models is about
1.24 × 10⁻¹⁴. The two ABV coefficients in the prediction model
also agree to numerical precision.

These comparisons use the cleaning logs, prediction sample and
split tables, association coefficients, association verdicts,
exploratory sensitivity tables, and prediction coefficients
from each run.

## A small implementation difference

The guided association script removes style effects by demeaning
the variables within each style, then fits two predictors.

The autonomous script includes the 104 style indicators explicitly,
alongside the two predictors.

These approaches produce the same slope estimates. However, the
default finite-sample adjustment to the clustered standard errors
counts different numbers of fitted parameters: 2 versus 106.

Consequently, the autonomous run’s main-model standard errors are
approximately 0.00346% larger. This explains the small differences
in confidence intervals. No reported classification changes.

The agreement of the coefficients therefore does not mean every
implementation detail was identical.

## What the agreement establishes

The same detailed plan produced closely matching results through
two separately written implementations. This provides evidence
that the main calculations can be reproduced across these workflows.

The autonomous run also produced additional verification scripts.
These are checks performed by the agent. My own checks are recorded
separately in `by_hand_checks.ipynb` and indexed in `user_checks.md`.

## Limits of the comparison

The autonomous run was a fresh implementation, but it was not
blind to earlier results. Its log states that retained documentation
contained previous sample counts and findings.

Agreement therefore provides limited evidence against anchoring
on earlier findings. Both implementations could also share an
incorrect assumption inherited from the same plan.

The comparison does not establish that autonomy is generally
more accurate, or quantify time saved. It shows what happened
in this project under a detailed, previously agreed plan.