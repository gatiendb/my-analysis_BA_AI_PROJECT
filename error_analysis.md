# Error analysis

This note analyses the errors recorded in the two runs of the beer-reviews analysis:

- **Guided run:** the project root, supervised step by step, 5–13 November 2026.
- **Autonomous run:** `autonomous_run/`, one session on 24 November 2026.

The mistake logs are left unchanged. Their original entries are preserved, and the only addition since the runs is one late entry, described under error 3.

## Kinds of evidence

Each statement below rests on one of three kinds of evidence:

- **Documented:** visible in a file or output that can be inspected now: a script, a result table, Git, or the session transcript.
- **Agent-reported:** written by the agent in `mistakes.md` or `autonomous_run_log.md`, and not otherwise checkable.
- **Inferred:** an explanation offered by this note, labelled as inference.

## Sources

| Source | What it provides |
|---|---|
| [`AGENTS.md`](AGENTS.md), [`plan.md`](plan.md) | Project rules, including rule 8 (log mistakes before fixing), and the dated plan amendments |
| [`mistakes.md`](mistakes.md) | Guided-run mistake log: 2 entries made at the time, plus 2 added on 28 November (error 3, logged retrospectively, and error 5) |
| [`autonomous_run/mistakes.md`](autonomous_run/mistakes.md) | Autonomous-run mistake log: 3 entries, of which 2 are copies of the guided-run entries |
| [`autonomous_run/autonomous_run_log.md`](autonomous_run/autonomous_run_log.md) | The agent's account of the autonomous run |
| [`workflow_comparison.md`](workflow_comparison.md) | The comparison document for the two runs |
| [`user_checks.md`](user_checks.md) | The human's record of their checks |
| [`evidence/prediction_rule_corrections.md`](evidence/prediction_rule_corrections.md) | Exact transcript excerpts for error 3 |
| The session transcript, `~/.claude/projects/-Users-gatiendebiolley-my-analysis/12fca2c0-1ed4-4dff-80d0-086a2f3790ce.jsonl` | The guided run's conversation, written by the desktop application and stored outside the repository |
| `results/02_check_clean_reproducible.csv` and `autonomous_run/results/02_`, `05_`, `06_`, `07_*.csv` | Saved verification outputs |
| The scripts in `src/` and `autonomous_run/src/` | What each check computes |

The request named `Workflow.md`. No file of that name exists in either run, so this note uses `workflow_comparison.md`.

## Summary

| # | Error | Run | Detected by | In `mistakes.md` | What it affected |
|---|---|---|---|---|---|
| 1 | Wrong number formatting in the data report | Guided | Agent, reading its output | Yes, at the time | Presentation of a saved report |
| 2 | Sensitivity result wrongly attributed to high-ABV beers | Guided | Human, reviewing the report | Yes, at the time | A chat explanation |
| 3 | Two proposed prediction rules departed from the plan | Guided | Human, reviewing the proposal | Retrospectively, 28 Nov | Proposed rules, never implemented |
| 4 | Verification script read a column from the wrong file | Autonomous | Agent, from a crash | Yes, at the time | Verification code |
| 5 | Guided data report showed real reviewer usernames | Guided | Final submission review | Yes, when found (28 Nov) | Presentation and privacy of a saved descriptive report |

No documented error changed the final numerical estimates or statistical verdicts. The formatting error affected a saved report's presentation; the other errors affected a chat explanation, proposed rules, or verification code. Error 5, found later, affected the privacy of the same descriptive report.

## The errors

### 1. Number formatting in the data report (guided run, 5 November)

- **What happened:** The data report printed years as "1,996", beer IDs with thousands separators, and scores as "1.50". Very small shares were shown as "0.00%".
- **Detection** (agent-reported, [`mistakes.md`](mistakes.md)): the agent read the generated report after its first run.
- **Cause:**
  - *Agent-reported:* one number formatter added separators to every integer.
  - *Inferred:* the formatter was written for counts, and nothing distinguished counts from labels such as years and IDs.
- **Effect:** The presentation of `results/00_exploratory_data_report.md`. The current script and report show the corrected formatting. The underlying calculations were not changed by the fix.
- **Correction:** Years and IDs are passed as text, trailing zeros are trimmed, and tiny shares are shown as "<0.01%". The report was regenerated.
- **Autonomous run:** this entry also appears in [`autonomous_run/mistakes.md`](autonomous_run/mistakes.md) with identical text and its original date. It predates that run (24 November), so it is an inherited copy, not a second occurrence.

### 2. Wrong attribution of the sensitivity result (guided run, 13 November)

- **What happened:** The exploratory sensitivity check refitted the association models without the 116 flagged-ABV beers. These were removed together: 98 at ABV ≤ 0.5% and 18 above 20% (`results/01_clean_abv_flags.csv`). Reporting in chat, the agent attributed the change to the high-ABV beers only.
- **Detection** (agent-reported in [`mistakes.md`](mistakes.md)): the human, while reviewing the report and before committing.
- **Cause:**
  - *Documented:* the check removes both groups at once, so it cannot separate their effects.
  - *Inferred:* the change appeared at the high end of the fitted curve, and the agent read the location of the change as its cause.
- **Effect:** A chat explanation. `plan.md` and the result files describe the check as removing all 116 beers.
- **Why numerical checks did not catch it:** the association script's checks test calculations, such as row counts, centring, coefficients and peak arithmetic. Whether a statement about *what drives* a result follows from the design is a question of reasoning, and the human's review answered it.
- **Correction:** The attribution was withdrawn. Separating the groups would need new exploratory checks, which have not been run.
- **Autonomous run:**
  - Inherited copy of the log entry, as for error 1.
  - Its report doesn't repeat the claim: it says the check "cannot say which group, or the combination, drives the change" ([`autonomous_analysis.md`](autonomous_run/autonomous_analysis.md), line 126).
  - It had this log entry in view, so this is not an independent test of whether the error would recur.

### 3. Prediction proposal departed from the plan (guided run; event 13 November, logged 28 November)

- **What happened** (documented, [`evidence/prediction_rule_corrections.md`](evidence/prediction_rule_corrections.md)): the agent proposed two decision rules before the prediction script was first written in the session (excerpts 1 and 5).
  - **(a) Accuracy:** classify MAE by its 95% interval ("Acceptable if the upper end of the 95% bootstrap interval is ≤ 0.5"). `plan.md` applies the 0.5 threshold to the test MAE itself.
  - **(b) Baselines:** if the improvement's interval includes 0, "the baseline does equally well or better". The plan uses that phrase, but an interval including 0 shows only that the difference is uncertain.
- **Detection** (documented): the human's message four and a half minutes later (2026-11-13T14:04:57Z). It asked to preserve the threshold "rather than replacing the original threshold with a confidence-limit rule", and to "Correct the baseline verdicts".
- **Cause:**
  - *Documented:* none; the agent recorded no cause.
  - *Inferred:*
    - (a) carried the interval-based style of the association rules over to a criterion the plan had already fixed.
    - (b) applied the plan's wording "equally well or better" to "no detected difference". The plan's phrase may have invited that reading, but the human's correction rules it out.
- **Effect:** Proposed rules only. According to the transcript excerpts, the corrected rules were appended to `plan.md` at 14:15 UTC (excerpt 4). `src/04_prediction.py` was first written at 14:20 UTC (excerpt 5), after the correction and the human's approval (excerpt 3).
- **Why numerical checks did not catch it:** there was nothing to check yet, because the prediction script had not been written in the session (excerpt 5). Even afterwards, numerical checks test that the code computes what it says. They can't test whether a decision rule matches the plan. Human review of the proposal caught it.
- **Logging:**
  - `AGENTS.md` rule 8 asks for an entry "straight away". None was made on 13 November.
  - An entry was appended to [`mistakes.md`](mistakes.md) on 28 November, after the first version of this note found the gap. It is dated with the event date and marked as logged late.
  - The account is now supported by exact transcript excerpts. The transcript is stored outside the repository, so anyone without access to this machine can't verify it.

### 4. Verification script read the wrong file (autonomous run, 24 November)

- **What happened** (agent-reported, [`autonomous_run/mistakes.md`](autonomous_run/mistakes.md), [`autonomous_run_log.md`](autonomous_run/autonomous_run_log.md)): the first version of `src/05_verify_association.py` read `b2_lo`/`b2_hi` from `results/03_association_peaks.csv`. Those columns are written to `results/03_association_coefficients.csv`.
- **Detection** (agent-reported): the run stopped with `KeyError: 'b2_hi'`.
- **Cause:**
  - *Agent-reported:* the wrong file was referenced.
  - *Inferred:* related columns are spread across several result files.
- **Effect:** Verification code. The script stopped before writing its output.
- **Correction** (documented in the current script): the interval check (lines 179–181) loops over the table loaded from `COEF`, the coefficients file (lines 35 and 165). The first, faulty version is not preserved; only the agent's account describes it.

### 5. Reviewer usernames in the guided data report (guided run; written 5 November, found 28 November)

- **What happened** (documented, by comparing the committed report with the revised one): `src/00_exploratory_data_report.py` copied real reviewer usernames into `results/00_exploratory_data_report.md`, in three places:
  - the first raw row;
  - the example value in the column table;
  - a worked example of one reviewer's repeated reviews.

  Two distinct usernames appeared.
- **Detection:** a final review of the submission flagged usernames in generated reports. The agent then searched all tracked text files for tokens equal to a username in the raw data. No other file contained real usernames, and the autonomous run's report had none.
- **Cause:**
  - *Documented:* the script printed raw rows.
  - *Inferred:* the report was designed to show "what one row is", and privacy was not considered. The autonomous run's prompt, by contrast, explicitly forbade showing usernames.
- **Effect:** Privacy and presentation of one descriptive report. No analysis reads that report, so no estimate, sample or verdict is affected.
- **Correction:** The script now prints no raw row or per-reviewer example, and reports counts only. The report was regenerated by rerunning that script alone, with the raw-data checksum confirmed unchanged. Logged in [`mistakes.md`](mistakes.md) before the fix.
- **Not changed:** the human-check notebook `autonomous_run/by_hand_checks.ipynb` also contains the two usernames in its saved outputs. It is human-owned and was not edited.

## Differences that are not errors

- **Standard errors differ slightly between the runs.**
  - Documented in [`workflow_comparison.md`](workflow_comparison.md) and the scripts. The guided script removes style effects by demeaning and fits 2 parameters. The autonomous script fits the style indicators explicitly, 106 parameters in all.
  - The default clustered-SE correction includes a factor (N − 1)/(N − K), so for the main sample the ratio of standard errors is exactly √((N − 2)/(N − 106)), with N = 1,504,382. That is approximately 1.00003457.
  - Recomputing from the two runs' coefficient files gives this ratio for all five ratings.
  - The difference is explained by how the default correction counts fitted parameters. The plan did not specify this detail, and the difference does not change any reported classification.
- **The human's duplicate count was 6 higher than the log.**
  - Documented in [`user_checks.md`](user_checks.md), check 4: 14,441 rows by simple deduplication, against 14,435 older reviews removed.
  - The human reconciled the two. The plan removes both rows of each of the 6 conflicting tied pairs, and `drop_duplicates` keeps one.
- **An edit to `02_verify_clean.py` after the first build.** Agent-reported: the edit changed how one check row stores its expected value, and its pass/fail logic was unchanged. It explains why that file's hash differs between builds.

## Checks: who did them, and where the evidence is

### Human checks
All recorded in [`user_checks.md`](user_checks.md) at the project root.

| Check | Run checked | Method recorded | Evidence available now |
|---|---|---|---|
| Three data-report figures, plus reconciliation of the repeat-review counts | Guided run (the agent's initial data report) | pandas, in `by_hand_checks.ipynb` | `user_checks.md`, and cells 0–10 of both notebook copies. These cells contain `nunique`, `shape`, `isna` and `drop_duplicates` code and a comment explaining the 14,441 vs 14,435 reconciliation. |
| Peak and the three support criteria for overall rating | **Guided run.** `user_checks.md` states: "I used the guided run’s result files" (added by the human on 28 November). | Calculator | `user_checks.md` only. The values agree with both runs to the precision shown. |
| Three test MAEs and two improvements | Autonomous run | Code in a notebook section "Autonomous Run - MAE Check", per `user_checks.md` | `user_checks.md`, and `autonomous_run/by_hand_checks.ipynb` cells 11–13. The code reads `data/derived/04_prediction_test_predictions.parquet`, a file only the autonomous run writes. Its saved output matches the five values in `user_checks.md` exactly. |

| Audit of the cleaning rules on 8 raw rows in 5 cases (29 November) | Guided run | **Human:** the keep/exclude decision for each row, applying `plan.md` to the raw rows shown, recorded before seeing the cleaned data. **Agent:** chose the cases (seed 20261129, criteria and one documented case-2 redraw), showed anonymised raw rows, then matched each raw row to the guided cleaned data by content on all 13 original columns (not by the reset cleaned-data index). | `user_checks.md` (the human's decisions and reasons) and [`verification/`](verification/README.md): the selection and comparison scripts, case extracts and comparison CSV. **8 of 8 decisions agree.** The cases were chosen to exercise specific rules, not as a representative sample. |

**In the cleaning audit, the judgment and the record matching were done by different parties.**
- **Judgment (human):** whether each row should be kept under the plan.
- **Record matching (agent):** whether the guided cleaned data actually kept it.

The agreement shows that the human's reading of the rules and the script's behaviour coincide on these eight rows. The matching itself was done by agent code, which the human did not re-run.

`autonomous_run/user_checks.md` was an empty template with no checks recorded. It is not part of the submission; all human checks are in the root `user_checks.md`.

### Agent checks
- **Guided run:** assertions inside `src/01_clean.py`, `src/03_association.py` and `src/04_prediction.py`, which stop the script on failure.
  - The code is documented.
  - That they passed is agent-reported: no saved record exists beyond the outputs being written.
- **Autonomous run:** saved check tables, each labelled by kind.
  - `02_verify_clean.csv`: 21/21 pass
  - `05_verify_association.csv`: 97/97 pass
  - `06_verify_prediction.csv`: 41/41 pass

  The pass counts are documented in the files.

### Reruns of the same code
- **Guided run:**
  - `results/02_check_clean_reproducible.csv`: 6/6 PASS (documented).
  - Byte-identical reruns of the association and prediction scripts (agent-reported in the session, with no saved file).
- **Autonomous run:**
  - `results/07_check_reproducible.csv`: 20/20 identical (documented).
  - A full rebuild from empty folders (agent-reported).

  Reruns show determinism, not correctness; the autonomous log says this itself.

### What the record shows
- **The code faults were found by the agent.** Errors 1 and 4 were found from its own output or a crash. Error 5, a privacy problem in a report, was missed by the agent's reading of that output and was found only in the final review.
- **The faults of reasoning were found by the human.** The attribution (error 2) and the proposed rules (error 3) were found in review. Numerical checks alone would not establish whether those statements followed the plan.
- **The human checks recorded no calculation discrepancies.** Each states its limits: for example, recomputing from saved predictions doesn't verify the model fit or the train/test split.
- **The cleaning audit is the only human check that tests a rule rather than a number.** The human applied `plan.md` to raw rows independently, and all 8 decisions matched the guided output. It covers eight chosen rows. It does not cover identical tied reviews, ties with older reviews, or out-of-range ratings, because none of these occur in the data.
- **The two runs are not fully independent.** As the comparison document notes, the autonomous run could see earlier findings in the retained documentation, and both runs share the same plan.

## Notebook status: read-only investigation

All checks below were read-only, on 28 November. The agent did not restore, move, open in Jupyter, edit, run or delete any notebook.

**First check:**
- In the autonomous run's own Git repository (`autonomous_run/.git`), `git status` reported **`autonomous_run/by_hand_checks.ipynb`** as deleted (`D`), and the file was not on disk.
- `autonomous_run/.git` had the same nine commits and reflog as the root repository, so it was a copy of it.
- At its HEAD, the tracked notebook was blob `89e6acf…`, identical to the root repository's committed version (commit `7bf2152`). The deletion therefore concerned only the copied working folder; no commit in the autonomous run ever recorded a notebook change.
- The only copy found then was the root notebook. It had 11 cells, no MAE section, and a modification time of 16 November.

**Second check, later the same day:**
- **Both copies now exist and were saved at 18:46**, one second apart:
  - the root copy at 18:46:04 (11 cells)
  - the autonomous-run copy at 18:46:03 (14 cells)

  Git in `autonomous_run/` then showed the notebook as *modified* (`M`), no longer as deleted.
- **Later, when preparing the submission:** the nested repository `autonomous_run/.git` was copied to `~/my-analysis_backups/autonomous_run_git_metadata_2026-11-28/.git`, outside the submission. It was then removed, so `autonomous_run/` is an ordinary folder tracked by the main repository. The backup is byte-identical to the original and still works as a Git repository.
- Cells 0–10 are identical in both copies, in both code and saved outputs.
- **`autonomous_run/by_hand_checks.ipynb` holds the MAE check that `user_checks.md` cites:**
  - Cell 11 is the heading "Autonomous Run - MAE Check".
  - Cell 12 is code reading `data/derived/04_prediction_test_predictions.parquet`, with one saved output.
  - Cell 13 is the interpretation.
- The saved output reports the following, matching `user_checks.md` exactly:

  | Quantity | Value |
  |---|---|
  | Model MAE | 0.50491284 |
  | Training-mean baseline MAE | 0.54858523 |
  | Style-mean baseline MAE | 0.50494858 |
  | Improvement over training mean | 0.04367238 |
  | Improvement over style mean | 0.00003574 |

- The parquet file it reads is written only by the autonomous run's `src/04_prediction.py`, which confirms which run was checked.

**What remains uncertain:**
- Why the autonomous-run copy was absent at the first check. The files don't show whether it was being saved elsewhere, moved, or restored.
- Its saved output was not re-executed, as the notebook rules require. So the output shows what the code returned when the human ran it, not that it would return the same today.
- The autonomous log's statement that Git showed the notebook as *modified* before that session can't be checked against the files.

**Not inferred:** that any work was lost at any point.

## Implications for checking future agent work

1. **Review conclusions and proposed rules, not only numbers.** The two errors found by the human were statements and rules. Numerical checks test whether code computes what it says, not whether a claim or rule follows the plan.
2. **Review proposals against the plan before running.** Error 3 was fixed before the prediction script was written.
3. **Check that corrections reach the mistake log.** Error 3 was absent from the agent-written log for 15 days. A brief human check that each correction has an entry would close this gap.
4. **Label every check by kind and keep a saved record.** The autonomous run's labelled tables (independent, consistency, rerun) show what each check covers. The guided run's in-script assertions leave no comparable record.
5. **Record which run and which file each human check uses.**
   - Two copies of `by_hand_checks.ipynb` exist, and the MAE check is only in the autonomous-run copy. `user_checks.md` originally named only `by_hand_checks.ipynb`; the human's current working copy now links `autonomous_run/by_hand_checks.ipynb` for that check.
   - The peak check now records that it used the guided run's files.

## Limits of the evidence

- Five errors are documented. No pattern or rate can be inferred from so few, and undetected errors are not in any record.
- Errors 1, 2 and 4 rest mainly on agent-written logs. Error 3 rests on transcript excerpts stored outside the repository. Error 5 is documented by the change to the committed report.
- For the peak check, the run (guided) was first known from the human's statement in conversation. It is now also recorded in `user_checks.md`.
- The autonomous MAE check's evidence is the saved output in `autonomous_run/by_hand_checks.ipynb`. That copy was absent at the first check on 28 November and present at the second, and the reason is not shown by the files (see "Notebook status").
