# AGENTS.md — standing instructions for the agent

Read this file, `README.md`, `data/README.md` and `plan.md` before doing anything. Re-read them when you start a new session.

## The layout

| Path            | What lives there                                        | Rule                                  |
|-----------------|---------------------------------------------------------|---------------------------------------|
| `README.md`     | What the project is, where the data comes from, how to rebuild it, and current status | Keep it accurate. Update the status when a step is done. |
| `data/README.md` | The dataset: source, download and checksum, columns, known issues in the raw file | Keep it accurate. New facts about the raw data go here. |
| `plan.md`       | The question, the theory, and the test                  | The human owns it. Don't change it without asking. |
| `data/raw/`     | The dataset exactly as given                            | **Never edit, rename, move, or overwrite anything here.** Read only. |
| `data/derived/` | Everything the code makes from the raw data             | Only scripts write here. Never edit by hand. Safe to delete and rebuild. |
| `src/`          | The code, numbered in the order it runs                 | `01_clean.py`, `02_build_features.py`, `03_test.py`, ... |
| `results/`      | Every table and figure                                  | Each file is made by exactly one script. |
| `mistakes.md`   | Where the agent went wrong, and how it was found        | Append; never delete entries. |
| `user_checks.md` | Checks the human made by hand                          | The human owns it. **The agent never edits it.** |
| `by_hand_checks.ipynb` | Notebook where the human checks the agent's statements | The human owns it. **The agent never creates, edits, runs, or deletes it.** |

## Rules

1. **Raw data is sacred.** Open files in `data/raw/` read-only. If something in the raw data looks wrong, write it down — don't fix it in place. Fixes happen in code, and the output goes to `data/derived/`.
2. **Number the scripts in run order.** `src/NN_short_name.py`. Each script reads only from `data/raw/`, `data/derived/`, or the output of an earlier-numbered script. Nothing reads from a later number.
3. **One output, one maker.** Every file in `data/derived/` and `results/` is written by exactly one script. Put a comment at the top of each script listing the files it reads and the files it writes. Name result files after their script, e.g. `results/03_main_test.csv`.
4. **Everything must rebuild from scratch.** Deleting `data/derived/` and `results/` and running the scripts in order must reproduce every output. No manual steps, no notebook-only results.
5. **Run with uv.** `uv run python src/01_clean.py`. Add dependencies with `uv add`, not pip.
6. **Stick to the plan.** Run the test written in `plan.md`. If you want to change the test, add an analysis, or try a different specification, stop and ask first. Any exploratory analysis must be labelled as exploratory in its filename and in what you report.
7. **Report what happened, not what was hoped.** State results plainly, including null or contrary ones. Never tune the analysis toward a desired answer.
8. **Log mistakes.** When you find you got something wrong — a bug, a wrong assumption about the data, a misread instruction — add an entry to `mistakes.md` straight away, before fixing it.
9. **Fix random seeds** for anything stochastic, and record them in the script.
