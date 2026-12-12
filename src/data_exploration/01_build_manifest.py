"""Record every file in data/raw/ with its size and SHA-256 fingerprint.

Run from the project root:  python src/data_exploration/01_build_manifest.py
"""
import csv
import hashlib
from pathlib import Path

RAW_DIR = Path("data/raw")
OUT_FILE = Path("reports/file_manifest.csv")


def sha256_of(path, chunk_size=1024 * 1024):
    """Hash a file in 1 MB pieces so big files don't fill memory."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(chunk_size):
            h.update(chunk)
    return h.hexdigest()


rows = []
for path in sorted(RAW_DIR.rglob("*")):
    if path.is_file() and not path.name.startswith("."):
        size = path.stat().st_size
        rows.append({
            "file": path.name,
            "extension": path.suffix.lower(),
            "size_bytes": size,
            "size_mb": round(size / 1_000_000, 1),
            "sha256": sha256_of(path),
        })

OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
with open(OUT_FILE, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)

total_gb = sum(r["size_bytes"] for r in rows) / 1_000_000_000
print(f"Recorded {len(rows)} files, {total_gb:.2f} GB total -> {OUT_FILE}")
