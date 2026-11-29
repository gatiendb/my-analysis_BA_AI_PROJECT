"""Download the exact raw dataset and place it where both runs expect it.

Source: Hugging Face dataset SWilliams20/Kaggle_Beer_Reviews, file beer_reviews.csv,
        pinned to revision 4859277f4c62e592049b360cf1c593b11fadbc2e
        (the dataset's latest revision, last modified 2024-03-05).
Expected file: 180,174,429 bytes,
        SHA-256 951e688265643b7265d62f0b522f45aae80b10cfdba4016972231a0adb9afe26
        (the checksum recorded in data/README.md).

Writes, only if missing:
        data/raw/beer_reviews.csv                 guided run
        autonomous_run/data/raw/beer_reviews.csv  autonomous run

Rules:
  - An existing file is NEVER overwritten, moved or deleted. It is checked, and
    the script stops with an error if its checksum differs.
  - The download goes to a temporary ".part" file in the same folder. It becomes
    beer_reviews.csv only after its SHA-256 matches; otherwise it is deleted.
  - The second location gets a copy of the verified file, which is checked again.

Uses only the Python standard library. If Python's own HTTPS download fails (some
Python installs lack CA certificates), it falls back to the system's `curl`.
Run from the repository root:
    python3 prepare_data.py              (or: uv run python prepare_data.py)
    python3 prepare_data.py --check      verify existing files only, download nothing
"""

import argparse
import hashlib
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

REVISION = "4859277f4c62e592049b360cf1c593b11fadbc2e"
URL = ("https://huggingface.co/datasets/SWilliams20/Kaggle_Beer_Reviews/resolve/"
       f"{REVISION}/beer_reviews.csv")
SHA256 = "951e688265643b7265d62f0b522f45aae80b10cfdba4016972231a0adb9afe26"
SIZE = 180_174_429
ROOT = Path(__file__).resolve().parent
TARGETS = [ROOT / "data" / "raw" / "beer_reviews.csv",
           ROOT / "autonomous_run" / "data" / "raw" / "beer_reviews.csv"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_existing(path: Path) -> bool:
    """True if present and correct; exit if present and wrong; False if missing."""
    if not path.exists():
        return False
    digest = sha256(path)
    if digest != SHA256:
        sys.exit(f"ERROR: {path.relative_to(ROOT)} exists but its SHA-256 is {digest},\n"
                 f"not {SHA256}. It was left untouched. Move it aside yourself and rerun.")
    print(f"OK (already present, checksum verified): {path.relative_to(ROOT)}")
    return True


def download(dest: Path) -> None:
    part = dest.with_name(dest.name + ".part")
    if part.exists():
        sys.exit(f"ERROR: {part.relative_to(ROOT)} already exists. Remove it and rerun.")
    print(f"Downloading {URL}\n  -> {dest.relative_to(ROOT)} ({SIZE / 1e6:.0f} MB) ...")
    try:
        try:
            with urllib.request.urlopen(URL, timeout=60) as r, part.open("xb") as f:
                shutil.copyfileobj(r, f, length=1 << 20)
        except urllib.error.URLError as e:
            # Some Python installs (e.g. python.org builds on macOS) lack CA certificates.
            # Fall back to the system's curl; the checksum below guards either path.
            curl = shutil.which("curl")
            if curl is None:
                sys.exit(f"ERROR: download failed ({e.reason}) and curl is not available.")
            print(f"  Python could not download ({e.reason}); retrying with curl.")
            if part.exists():
                part.unlink()
            subprocess.run([curl, "-fL", "--retry", "3", "--progress-bar", "-o", str(part), URL],
                           check=True)
        digest, size = sha256(part), part.stat().st_size
        if digest != SHA256 or size != SIZE:
            sys.exit(f"ERROR: downloaded file has SHA-256 {digest} and {size:,} bytes; "
                     f"expected {SHA256} and {SIZE:,}. Nothing was kept.")
        if dest.exists():  # appeared meanwhile: never overwrite
            sys.exit(f"ERROR: {dest.relative_to(ROOT)} appeared during download; not overwritten.")
        part.rename(dest)
        print(f"OK (downloaded, checksum verified): {dest.relative_to(ROOT)}")
    finally:
        if part.exists():
            part.unlink()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--check", action="store_true", help="verify existing files only")
    args = p.parse_args()

    present = {t: check_existing(t) for t in TARGETS}
    if args.check:
        missing = [t for t, ok in present.items() if not ok]
        for t in missing:
            print(f"MISSING: {t.relative_to(ROOT)}")
        sys.exit(1 if missing else 0)

    source = next((t for t, ok in present.items() if ok), None)
    for t, ok in present.items():
        if ok:
            continue
        t.parent.mkdir(parents=True, exist_ok=True)
        if source is None:
            download(t)
            source = t
        else:
            shutil.copyfile(source, t)  # dest is known not to exist
            if sha256(t) != SHA256:
                t.unlink()
                sys.exit(f"ERROR: copy to {t.relative_to(ROOT)} failed verification; removed.")
            print(f"OK (copied from {source.relative_to(ROOT)}, checksum verified): "
                  f"{t.relative_to(ROOT)}")
    print("Both runs have the exact raw dataset.")


if __name__ == "__main__":
    main()
