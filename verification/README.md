# Human audit of the cleaning rules (guided run)

This folder records a small audit of the cleaning rules in [`plan.md`](../plan.md) ("Sample and cleaning"), as applied by the guided run's [`src/01_clean.py`](../src/01_clean.py). It is **verification of the planned cleaning, not a new analysis**.

**How it worked:**
1. The agent selected five cases from the raw data and showed the raw rows, without saying which rows the cleaning kept.
2. The human recorded a keep/exclude decision for each row **before** seeing the cleaned data.
3. The agent then compared those decisions with the guided run's cleaned dataset.

**Not a representative sample.** The cases were chosen to exercise specific cleaning rules: repeat reviews, conflicting tied reviews, anonymous reviews, missing ABV and zero ratings. They are **not** a representative sample of all rows, and the result says nothing about an error rate across the 1.6 million rows.

## Files

| File | What it is |
|---|---|
| [`audit_select.py`](audit_select.py) | Selection script, as used (copied unchanged from the agent's working area) |
| [`cleaning_audit_cases.md`](cleaning_audit_cases.md) | The anonymised raw-row extracts for the five cases, as shown to the human |
| [`audit_compare.py`](audit_compare.py) | Comparison script. It holds the human's decisions as recorded. |
| [`cleaning_audit_comparison.csv`](cleaning_audit_comparison.csv) | Comparison result, one row per audited raw row |

**To rerun,** from the repository root, with the raw CSV at `data/raw/beer_reviews.csv` and the guided pipeline rebuilt:

```bash
uv run python -I verification/audit_select.py data/raw/beer_reviews.csv
```

```bash
uv run python verification/audit_compare.py
```

## Selection

- **Seed:** `numpy.random.default_rng(20261129)`. Within each case, one candidate is drawn at random.
- **Source:** the raw CSV only. The cleaned dataset was not read during selection.
- **Privacy:** reviewer usernames are replaced by labels (Reviewer A, B, …).

| Case | Rule exercised | Selection criterion (raw data) | Candidates | Selected `raw_index` |
|---|---|---|---|---|
| 1 | Keep the latest review per named reviewer–beer pair | Named pair with 2–3 reviews, all at different timestamps, ABV recorded | 13,910 pairs | 1532848, 1533523 |
| 2 | Conflicting tied latest reviews | Named pair whose latest timestamp is shared by more than one row, with differing contents, ABV recorded. The script prefers pairs that also have older reviews, but none exist. | 6 pairs (0 with older reviews) | 713517, 713528 |
| 3 | Anonymous reviews kept as separate reviews | A beer with 2 or more reviews with no reviewer name | 20 beers | 33678, 33500 |
| 4 | Missing ABV | A row with missing `beer_abv` | 67,785 rows | 326047 |
| 5 | Zero ratings kept | A zero in any of the five ratings; ABV, style, name and beer ID present; named reviewer with no other raw row for the beer | 7 rows | 39667 |

### The case-2 redraw (one redraw, done before the human saw any case)
- **First run:** the case-2 criterion did not require ABV. Among 7 conflicting-tie pairs, it drew the pair at `raw_index` 1519615 and 1519616, whose beer has **no recorded ABV**. That pair would have been excluded for missing ABV whatever the tie rule says, so it could not exercise the tie rule.
- **The change:** the criterion was changed to require a recorded ABV. The one-line change, `and x["beer_abv"].notna().all()`, is in the script now in this folder. The script was rerun with the same seed, and case 2 became `raw_index` 713517 and 713528.
- **Other cases:** cases 1, 3, 4 and 5 were the same in both runs.
- **Only the second run was shown to the human.**
- **No further redraw:** this folder was produced by running the final script once more with the same seed. That reproduced exactly the same eight rows, which was checked by assertion, so it is not a redraw.

## Comparison method

The guided cleaned dataset (`data/derived/01_clean_reviews.parquet`, 1,504,382 rows) has a **reset index** (0, 1, 2, …) and no column holding the raw row number. **Its index is therefore not `raw_index` and was never used.**

**Matching rule:** each audited raw row is matched by **content**. All 13 original columns must be equal, with missing values treated as equal to each other. `src/01_clean.py` keeps those 13 columns unchanged and only adds `review_date`.

**Checks before matching:**
- **Each audited raw row's content occurs exactly once in the raw file**, so a content match points to exactly one raw row.
- **No audited row's content occurs more than once in the cleaned data.**

**How status is decided:**
- *Retained* means the content is found in the cleaned data.
- *Excluded* means it is not found.
- Kept rows did match, which shows the column types are compatible. So "not found" means excluded, not a type mismatch.

## Result

The human's decisions were recorded on 2026-11-29, before the cleaned data were inspected. They are transcribed unchanged in `audit_compare.py`.

| Case | `raw_index` | Human decision | Guided cleaned data | Agree |
|---|---|---|---|---|
| 1 | 1532848 | exclude | excluded | yes |
| 1 | 1533523 | keep | retained | yes |
| 2 | 713517 | exclude | excluded | yes |
| 2 | 713528 | exclude | excluded | yes |
| 3 | 33678 | keep | retained | yes |
| 3 | 33500 | keep | retained | yes |
| 4 | 326047 | exclude | excluded | yes |
| 5 | 39667 | keep | retained | yes |

**8 of 8 decisions agree; there are no disagreements.**

## Limits
- **What it covers:** whether these eight rows were handled as the human read the rules. It does not test every row, and other edge cases are not covered:
  - identical tied reviews, of which the raw data contain none;
  - pairs with both a tie and older reviews, of which the raw data contain none;
  - out-of-range ratings, of which the raw data contain none.
- **Who did what:** the agent selected the cases and ran the comparison. The human's part was the independent decisions.
- **Guided run only:** the comparison uses the guided run's cleaned file. That file is not in the repository; it is rebuilt by `src/01_clean.py`. The autonomous run's cleaned data were not compared.
