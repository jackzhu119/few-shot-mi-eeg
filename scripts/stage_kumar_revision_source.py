"""Restore only the frozen Kumar2024 EDF inputs needed for the PLOS ONE revision."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import time
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

BASE = "https://data.nemar.org/nm000177/v1.0.5/"
PUBLIC_METADATA_REVISION = "4b72935e3fbf5985749e5061ffb50c65ca68a75a"
FROZEN = Path(
    "research_logs/kumar_cross_session_20261012/protocol/source_snapshot/"
    "kumar2024_nm000177_v1.0.5_selection_manifest.json"
)
EXPECTED_FROZEN_SHA256 = "377eb25e0938fde905b023a309b8b7adebd1a4779fd48c3d2a2d6ce22cb16750"
DERIVED_PATTERN = re.compile(
    r"^sub-\d+/ses-\d+/(?:eeg/[^/]+_(?:eeg\.(?:edf|json)|events\.(?:tsv|json)|channels\.tsv)|[^/]+_scans\.tsv)$"
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def checksum(data: bytes, algorithm: str) -> str:
    if algorithm == "sha256":
        return sha256(data)
    if algorithm == "git":
        return hashlib.sha1(f"blob {len(data)}\0".encode() + data, usedforsecurity=False).hexdigest()
    raise ValueError(f"Unexpected checksum algorithm: {algorithm}")


def atomic_write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".partial")
    temporary.write_bytes(content)
    os.replace(temporary, path)


def source_index(state: Path) -> tuple[list[dict], str]:
    frozen_bytes = FROZEN.read_bytes()
    if sha256(frozen_bytes) != EXPECTED_FROZEN_SHA256:
        raise ValueError("Historical input selection no longer matches the original protocol hash")
    live_path = state / "official_manifest.json"
    if live_path.exists():
        live_bytes = live_path.read_bytes()
    else:
        with urllib.request.urlopen(BASE + "manifest.json", timeout=30) as response:
            live_bytes = response.read()
        atomic_write(live_path, live_bytes)
    frozen = json.loads(frozen_bytes)
    live = {row["path"]: row for row in json.loads(live_bytes)}
    selected = [row for row in frozen if DERIVED_PATTERN.fullmatch(row["path"])
                or row["path"] in {"dataset_description.json", "participants.tsv"}]
    for entry in selected:
        published = live[entry["path"]]
        dimensions = ("size", "checksum", "checksum_algorithm")
        if any(entry[key] != published[key] for key in dimensions):
            raise ValueError(f"Current release differs from frozen bytes: {entry['path']}")
    if Counter(row["path"].rsplit(".", 1)[-1] for row in selected)["edf"] != 360:
        raise ValueError("Unexpected number of derived EDF inputs")
    return selected, sha256(live_bytes)


def download(root: Path, entry: dict) -> dict:
    rel = entry["path"]
    dest = root / rel
    bytes_url = entry["bytes_url"]
    if not bytes_url.startswith(BASE) or urlsplit(bytes_url).path.removeprefix("/nm000177/v1.0.5/") != rel:
        raise ValueError(f"Unexpected published object URL for {rel}")
    expected, algorithm = entry["checksum"], entry["checksum_algorithm"]
    size = entry["size"]
    if algorithm == "git":
        url = f"https://raw.githubusercontent.com/nemarDatasets/nm000177/{PUBLIC_METADATA_REVISION}/{rel}"
    else:
        url = entry["url"]
        host = urlsplit(url)
        object_path = f"/nm000177/objects/SHA256E-s{size}--{expected}.edf"
        if (host.scheme, host.hostname, host.path) != ("https", "nemar.s3.us-east-2.amazonaws.com", object_path):
            raise ValueError(f"Unexpected published annex object: {rel}")
    if dest.exists():
        data = dest.read_bytes()
        if len(data) != size or checksum(data, algorithm) != expected:
            raise ValueError(f"Existing bytes fail the frozen hash: {rel}")
        return {"path": rel, "bytes": size, "sha256": sha256(data)}
    for attempt, route in enumerate((url, bytes_url)):
        try:
            with urllib.request.urlopen(route, timeout=40) as response:
                data = response.read(size + 1)
            if len(data) != size or checksum(data, algorithm) != expected:
                raise ValueError(f"Downloaded object fails the frozen hash: {rel}")
            atomic_write(dest, data)
            return {"path": rel, "bytes": size, "sha256": sha256(data)}
        except OSError as error:
            if attempt:
                raise OSError(f"Official bytes unavailable for {rel}") from error
            time.sleep(1)
    raise AssertionError("Unreachable download state")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--state", required=True, type=Path)
    args = parser.parse_args()
    target = args.state / "source_receipt.json"
    if target.exists():
        raise FileExistsError("The source receipt already exists")
    start = datetime.now(UTC).isoformat()
    selected, official_sha = source_index(args.state)
    metadata = [row for row in selected if not row["path"].startswith("sub-")]
    staged = [download(args.source, row) for row in metadata]
    desc = json.loads((args.source / "dataset_description.json").read_text())
    if desc["License"] != "CC-BY-4.0" or desc["Version"] != "1.0.5":
        raise ValueError("Unexpected version or license")
    representative = "sub-2/ses-0/eeg/sub-2_ses-0_task-imagery_run-0_"
    sample = [row for row in selected if row["path"].startswith(representative)]
    staged.extend(download(args.source, row) for row in sample)
    print(json.dumps({"event": "representative_verified", "complete_files": len(staged),
                      "required_bytes": sum(row["size"] for row in selected)}), flush=True)
    done = {row["path"] for row in staged}
    order = {f"sub-{i}": n for n, i in enumerate((2, 1, *range(3, 19)))}
    pending = sorted((row for row in selected if row["path"] not in done),
                     key=lambda row: (order[row["path"].split("/")[0]], row["path"]))
    with ThreadPoolExecutor(max_workers=10) as pool:
        for row in pool.map(lambda item: download(args.source, item), pending):
            staged.append(row)
            if len(staged) % 100 == 0:
                print(json.dumps({"event": "sources_verified", "files": len(staged), "total": len(selected)}),
                      flush=True)
    receipt = {"status": "verified_all_revision_inputs", "dataset": "NEMAR nm000177 v1.0.5",
               "license": desc["License"], "official_manifest_sha256": official_sha,
               "historical_selection_sha256": EXPECTED_FROZEN_SHA256, "opened_at": start,
               "closed_at": datetime.now(UTC).isoformat(), "files": staged}
    atomic_write(target, (json.dumps(receipt, indent=2) + "\n").encode())
    print(json.dumps({"event": receipt["status"], "files": len(staged)}), flush=True)


if __name__ == "__main__":
    main()
