"""Rerun scripts 00-06 and check that every output is byte-for-byte unchanged.

Reads:
    every file in data/derived/ and results/ made by scripts 00-06
Runs:
    src/00_exploratory_data_report.py ... src/06_verify_prediction.py (in number order)
Writes:
    results/07_check_reproducible.csv   file, script that makes it, SHA-256 before and after, identical

This is a RERUN of the same code, not an independent check: it shows the pipeline is
deterministic (fixed seeds, no hidden state), not that it is correct.
"""

import hashlib
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "07_check_reproducible.csv"
SCRIPTS = sorted(p for p in (ROOT / "src").glob("0[0-6]_*.py"))


def hashes() -> dict[str, str]:
    out = {}
    for d in [ROOT / "data" / "derived", ROOT / "results"]:
        for p in sorted(d.iterdir()):
            if p.is_file() and not p.name.startswith(".") and p != OUT:
                out[str(p.relative_to(ROOT))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def maker(path: str) -> str:
    prefix = Path(path).name[:2]
    for s in SCRIPTS:
        if s.name.startswith(prefix):
            return f"src/{s.name}"
    return "unknown"


def main() -> None:
    before = hashes()
    for s in SCRIPTS:
        print(f"running {s.name}", flush=True)
        subprocess.run([sys.executable, str(s)], check=True, cwd=ROOT, stdout=subprocess.DEVNULL)
    after = hashes()
    files = sorted(set(before) | set(after))
    df = pd.DataFrame({
        "file": files,
        "made_by": [maker(f) for f in files],
        "sha256_before": [before.get(f, "") for f in files],
        "sha256_after": [after.get(f, "") for f in files],
    })
    df["identical"] = df["sha256_before"] == df["sha256_after"]
    df.to_csv(OUT, index=False)
    print(df[["file", "made_by", "identical"]].to_string(index=False))
    print(f"\n{df['identical'].sum()} of {len(df)} files identical after rerun")


if __name__ == "__main__":
    main()
