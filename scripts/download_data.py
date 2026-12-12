"""Put NASA C-MAPSS into data/raw/CMAPSSData/ and check it. Owner: Navaneeth.

Source: "NASA Turbofan Jet Engine Data Set" on Kaggle (a copy of NASA Ames Prognostics Center of
Excellence's "Turbofan Engine Degradation Simulation Data Set", Saxena & Goebel 2008). Kaggle needs a
login, so download the zip in a browser first, then:

    python scripts/download_data.py --zip "/mnt/c/Users/<you>/Downloads/archive (4).zip"
    python scripts/download_data.py            # only check files already in data/raw/CMAPSSData
"""
import argparse
import sys
import zipfile
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "CMAPSSData"
# Lines per file in the official release: a quick fingerprint that we have the right, complete data.
EXPECTED_LINES = {
    "train_FD001.txt": 20631, "test_FD001.txt": 13096, "RUL_FD001.txt": 100,
    "train_FD002.txt": 53759, "test_FD002.txt": 33991, "RUL_FD002.txt": 259,
    "train_FD003.txt": 24720, "test_FD003.txt": 16596, "RUL_FD003.txt": 100,
    "train_FD004.txt": 61249, "test_FD004.txt": 41214, "RUL_FD004.txt": 248,
}


def extract(zip_path: Path) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            base = Path(name).name
            if base in EXPECTED_LINES or base in ("readme.txt", "Damage Propagation Modeling.pdf"):
                (OUT / base).write_bytes(z.read(name))
    print(f"extracted into {OUT}")


def check() -> bool:
    ok = True
    for name, expected in EXPECTED_LINES.items():
        f = OUT / name
        if not f.exists():
            print(f"[MISSING] {name}")
            ok = False
            continue
        n = sum(1 for line in open(f) if line.strip())
        flag = "OK " if n == expected else "BAD"
        ok &= n == expected
        print(f"[{flag}] {name:16s} {n:6d} lines  {f.stat().st_size / 1e6:6.2f} MB")
    print("ALL FILES OK" if ok else "SOME FILES MISSING OR WRONG")
    return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", type=Path, help="path to the downloaded Kaggle zip")
    a = ap.parse_args()
    if a.zip:
        extract(a.zip)
    sys.exit(0 if check() else 1)
