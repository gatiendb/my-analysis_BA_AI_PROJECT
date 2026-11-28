# Evidence: prediction-rule corrections (error 3 in `error_analysis.md`)

## Source

- **File:** the Claude Code session transcript, stored outside the repository at
  `~/.claude/projects/-Users-gatiendebiolley-my-analysis/12fca2c0-1ed4-4dff-80d0-086a2f3790ce.jsonl`. The desktop application writes this log; the agent does not edit it.
- **Session ID:** `12fca2c0-1ed4-4dff-80d0-086a2f3790ce`. This is the guided run's session, the same session that later wrote this file.
- **Extraction:** on 2026-11-28 the agent read the transcript read-only and selected the excerpts below by exact text search. They are copied character for character from the records' text content. Elided passages are marked `[…]`. Nothing was retyped or paraphrased.
- **Times** are the transcript's UTC timestamps.

**Event date:** 2026-11-13.
**Logged in `mistakes.md`:** 2026-11-28, retrospectively.

## Excerpt 1: the agent's proposal

- Transcript line 1149 (0-based), assistant message, uuid `82aeea73-5feb-4e9a-87dc-f60195a72c37`
- Timestamp 2026-11-13T14:00:21.070Z, model `claude-opus-5-5`
- From the table headed "What needs your decision first":

```
| # | Open point | Proposal |
|---|---|---|
[…]
| 3 | When MAE counts as acceptable | **Acceptable** if the upper end of the 95% bootstrap interval is ≤ 0.5. **Limited accuracy** (supports your expectation) if the lower end is > 0.5. **Borderline** if the interval contains 0.5 |
| 4 | When a baseline "performs equally well or better" | The model **adds value** over a baseline only if its improvement is > 0 and the 95% interval excludes 0. Otherwise the baseline does equally well or better |
```

## Excerpt 2: the human's correction

- Transcript line 1153 (0-based), user message, uuid `c4e4a900-ac05-4266-b504-14e0e89a0b10`
- Timestamp 2026-11-13T14:04:57.796Z
- The human submitted it as pasted text.

```
Revise your prediction proposal before executing it, keeping the eligibility rules, beer-level split, and training-only calculations.
Apply these clarifications:

1. Preserve the agreed accuracy threshold. Classify the measured test MAE as acceptable if it is ≤ 0.5 rating points, and as limited accuracy if it is > 0.5. Report the 95% confidence interval separately. If it crosses 0.5, explain that the classification is uncertain rather than replacing the original threshold with a confidence-limit rule.
2. Correct the baseline verdicts. Define improvement as baseline MAE minus model MAE:
   * An interval entirely above zero supports improvement by the model.
   * An interval entirely below zero supports better performance by the baseline.
   * An interval including zero means the difference is uncertain. Do not describe this as proof that the methods perform equally well.
Report the improvement in rating points as well as its uncertainty.
[…]
```

## Plan wording the proposal referred to

From [`plan.md`](../plan.md), "What would count as support — and what would not", Prediction, lines 70 and 72:

```
I consider test-set MAE of 0.5 rating points or less acceptable. MAE above 0.5 would support my expectation of limited predictive accuracy.
```

```
Acceptable error alone does not establish that ABV and style are useful predictors. Report improvement over both baselines. If a baseline performs equally well or better, the model has not demonstrated added predictive value against that baseline.
```

## What the excerpts establish, and what they don't

**They establish:**
- What the agent proposed for the accuracy and baseline rules.
- That the human asked for both to be changed, four and a half minutes later, before any prediction code was written. `src/04_prediction.py` was created after a further approval message.

**They don't establish:**
- Why the agent proposed these rules.
- Whether the `plan.md` phrase "performs equally well or better" was itself ambiguous enough to invite proposal 4. The plan uses that phrase, and the proposal applied it to "interval includes 0". The human's correction is what rules that reading out.
