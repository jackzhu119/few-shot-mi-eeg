"""Retrieve original waveforms only for the prespecified ocular sensitivity."""

from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

from stage_kumar_revision_source import atomic_write, sha256

PEOPLE = ("sub-2", "sub-3", "sub-11", "sub-12")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--state", type=Path, required=True)
    args = ap.parse_args()
    official = {row["path"]: row for row in json.loads((args.state / "official_manifest.json").read_text())}
    plan = json.loads(Path("configs/kumar_plos_one_revision_20261203.json").read_text())
    with Path(plan["timing_table"]).open(newline="") as stream:
        indexed = [row for row in csv.DictReader(stream) if row["subject"] in PEOPLE
                   and row["frozen_role"] in ("source_train", "target_support", "target_query")]
    if any(row["phase_mapping_success"] != "True" for row in indexed):
        raise ValueError("An original recording does not support the fixed paired endpoint")
    paths = sorted({row["original_gdf_path"] for row in indexed})

    def fetch(path: str) -> dict:
        entry = official[path]
        size, checksum = entry["size"], entry["checksum"]
        direct = f"https://nemar.s3.us-east-2.amazonaws.com/nm000177/objects/SHA256E-s{size}--{checksum}.gdf"
        fallback = quote(entry["url"], safe=":/%?=&")
        file = args.state / "gdf" / path
        if file.exists():
            data = file.read_bytes()
            if len(data) != size or sha256(data) != checksum:
                raise ValueError(f"Prior original waveform does not match the source manifest: {path}")
        else:
            for i, url in enumerate((direct, fallback)):
                try:
                    with urllib.request.urlopen(url, timeout=45) as response:
                        data = response.read(size + 1)
                    if len(data) != size or sha256(data) != checksum:
                        raise ValueError(f"Original waveform does not match the source manifest: {path}")
                    atomic_write(file, data)
                    break
                except OSError as error:
                    if i:
                        raise OSError(f"Unable to restore {path}") from error
                    time.sleep(1)
        return {"path": path, "sha256": checksum, "bytes": size}

    receipt = args.state / "gdf_receipt.json"
    if receipt.exists():
        raise FileExistsError("The verified GDF receipt already exists")
    with ThreadPoolExecutor(max_workers=8) as pool:
        records = []
        for result in pool.map(fetch, paths):
            records.append(result)
            if len(records) % 12 == 0:
                print(f"Verified {len(records)} of {len(paths)} selected GDF recordings", flush=True)
    atomic_write(receipt, json.dumps({"status": "selected_gdf_verified", "participants": list(PEOPLE),
                                     "records": records}, indent=2).encode())


if __name__ == "__main__":
    main()
