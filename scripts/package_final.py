#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Packages the complete, verified, stabilized graduation project into:
Network_Fault_Detection_System_Final.zip
"""

import os
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_ZIP = BASE_DIR / "Network_Fault_Detection_System_Final.zip"

EXCLUDED_DIRS = {
    ".git", "venv", "env", "__pycache__", ".pytest_cache"
}

EXCLUDED_EXTENSIONS = {
    ".pyc", ".pyo", ".pyd", ".zip"
}

EXCLUDED_FILES = {
    ".managed_pids.json",
    "network_monitoring.db-shm",
    "network_monitoring.db-wal",
}

# Prefixes of Dynamips runtime binary dumps to exclude from root
EXCLUDED_PREFIXES = (
    "c3725_i0_", "c7200_i0_", "ilt_"
)

def should_exclude(file_path: Path) -> bool:
    rel_parts = file_path.relative_to(BASE_DIR).parts
    for p in rel_parts:
        if p in EXCLUDED_DIRS:
            return True

    name = file_path.name
    if name in EXCLUDED_FILES:
        return True

    if file_path.suffix.lower() in EXCLUDED_EXTENSIONS:
        return True

    if len(rel_parts) == 1 and any(name.startswith(pre) for pre in EXCLUDED_PREFIXES):
        return True

    return False

def build_zip():
    print(f"Creating {OUTPUT_ZIP.name}...")
    if OUTPUT_ZIP.exists():
        OUTPUT_ZIP.unlink()

    file_count = 0
    total_uncompressed = 0

    with zipfile.ZipFile(OUTPUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for root, dirs, files in os.walk(BASE_DIR):
            # Prune excluded directories in-place
            dirs[:] = [d for d in dirs if d not in EXCLUDED_DIRS]

            for f in files:
                full_path = Path(root) / f
                if should_exclude(full_path):
                    continue

                rel_path = full_path.relative_to(BASE_DIR)
                zf.write(full_path, arcname=str(rel_path))
                file_count += 1
                total_uncompressed += full_path.stat().st_size

    zip_size_mb = OUTPUT_ZIP.stat().st_size / (1024 * 1024)
    raw_size_mb = total_uncompressed / (1024 * 1024)
    print(f"Success! Packaged {file_count} files.")
    print(f"Uncompressed: {raw_size_mb:.2f} MB -> Compressed Zip: {zip_size_mb:.2f} MB")
    print(f"Location: {OUTPUT_ZIP}")

if __name__ == "__main__":
    build_zip()
