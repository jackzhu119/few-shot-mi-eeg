"""Run the frozen PLOS ONE revision comparisons using verified Kumar2024 inputs."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

import mne
import numpy as np
from scipy.signal import butter, resample_poly, sosfiltfilt
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

from learning_preserving_bci.datasets.kumar import CHANNEL_NAMES, load_subject, sha256_file
from learning_preserving_bci.decoders.csp_lda import make_csp_lda
from stage_kumar_revision_source import atomic_write

CONFIG = Path("configs/kumar_plos_one_revision_20261203.json")


def label_counts(labels: np.ndarray, indices: np.ndarray) -> list[int]:
    return np.bincount(labels[indices], minlength=2).tolist()


def read_mapping(path: Path) -> dict:
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    mapping = {row["trial_id"]: row for row in rows}
    if len(mapping) != 7200 or len(rows) != len(mapping):
        raise ValueError("The frozen original-event ledger must cover 7,200 unique trials")
    return mapping


def post_cue_epochs(data_root: Path, metadata: list[dict], window: list[int]) -> np.ndarray:
    start, stop = [second * 512 for second in window]
    clips = np.empty((len(metadata), len(CHANNEL_NAMES), (stop - start) // 4), dtype=np.float32)
    by_file = defaultdict(list)
    for i, trial in enumerate(metadata):
        by_file[trial["source_file"]].append(i)
    sos = butter(4, [8, 30], btype="bandpass", fs=512, output="sos")
    for path, indices in by_file.items():
        with mne.io.read_raw_edf(data_root / path, preload=False, verbose="ERROR") as raw:
            for i in indices:
                cue = metadata[i]["start_sample"]
                native = raw.get_data(start=cue + start, stop=cue + stop)
                if native.shape != (22, stop - start):
                    raise ValueError("Incomplete post-cue epoch in a complete five-second trial")
                car = native - native.mean(axis=0, keepdims=True)
                filtered = sosfiltfilt(sos, car, axis=-1)
                clips[i] = resample_poly(filtered, up=1, down=4, axis=-1)
    return clips


def in_verified_early_task(trial: dict, row: dict, window: list[int]) -> bool:
    if row["phase_mapping_success"] != "True":
        return False
    anchor = int(row["cue_sample_0based"])
    if anchor != trial["start_sample"] or row["source_file"] != trial["source_file"]:
        raise ValueError(f"Original and derived time records diverge for {trial['trial_id']}")
    start, stop = [anchor + second * 512 for second in window]
    return int(row["task_start_sample_0based"]) <= start and stop <= int(row["task_end_sample_0based"])


def same_class_extensions(y: np.ndarray, source: np.ndarray, support: np.ndarray) -> tuple:
    source_keep, support_keep = [], []
    for label in (0, 1):
        source_label = source[y[source] == label]
        support_label = support[y[support] == label]
        count = min(len(source_label), len(support_label))
        source_keep.extend(source_label[:count])
        support_keep.extend(support_label[:count])
    return np.sort(source_keep).astype(int), np.sort(support_keep).astype(int)


def csv_file(path: Path, rows: list[dict]) -> None:
    with path.with_suffix(".part").open("w", newline="") as stream:
        frame = csv.DictWriter(stream, fieldnames=list(rows[0]))
        frame.writeheader()
        frame.writerows(rows)
    os.replace(path.with_suffix(".part"), path)


def run_subject(data, source: Path, plan: dict, mapping: dict, output: Path) -> None:
    started = time.perf_counter()
    trial_rows = data.metadata
    y = np.asarray(data.y)
    roles = np.array([r["role"] for r in trial_rows])
    sessions = np.array([r["session"] for r in trial_rows])
    ids = [r["trial_id"] for r in trial_rows]
    bad = np.array([r["qc_peak_to_peak_over_250uv"] for r in trial_rows])
    verified = np.array([in_verified_early_task(r, mapping[r["trial_id"]], plan["post_cue_seconds"])
                         for r in trial_rows])
    matrices = {"cue_0_5": np.asarray(data.X, dtype=float),
                "post_cue_2_4": post_cue_epochs(source, trial_rows, plan["post_cue_seconds"]).astype(float)}
    prediction_rows, fit_rows, coverage = [], [], []
    topographies = {}
    fit_cache = {}
    participant, cohort = trial_rows[0]["subject"], trial_rows[0]["cohort"]
    condition_windows = (
        ("cue_0_5", "historical"), ("cue_0_5", "full_qc"), ("post_cue_2_4", "historical"),
        ("cue_0_5", "verified_early_task"), ("post_cue_2_4", "verified_early_task"),
    )
    minimum = plan["min_fit_per_class"]
    for window, condition in condition_windows:
        X = matrices[window]
        eligible = {"historical": np.ones_like(bad), "full_qc": ~bad, "verified_early_task": verified}[condition]
        def active(role: str) -> np.ndarray:
            return np.flatnonzero((roles == role) & eligible)
        train = active("source_train")
        held_source = active("source_validation")
        source_query = active("source_query")

        def fit(indices: np.ndarray, csp_idx: np.ndarray) -> tuple:
            key = (window, tuple(indices), tuple(csp_idx))
            if key not in fit_cache:
                csp_key = (window, tuple(csp_idx))
                if csp_key not in fit_cache:
                    csp = make_csp_lda(4).named_steps["csp"]
                    fit_cache[csp_key] = csp.fit(X[csp_idx], y[csp_idx])
                csp = fit_cache[csp_key]
                lda = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto")
                fit_cache[key] = (csp, lda.fit(csp.transform(X[indices]), y[indices]))
            return fit_cache[key]

        for session_index in range(6):
            session = f"ses-{session_index}"
            is_source = session_index == 0
            support = np.flatnonzero((roles == "target_support") & (sessions == session) & eligible)
            query = source_query if is_source else np.flatnonzero(
                (roles == "target_query") & (sessions == session) & eligible
            )
            source_matched, target_matched = same_class_extensions(y, held_source, support)
            source_all = np.r_[train, held_source]
            target_all = np.r_[train, support]
            source_add = np.r_[train, source_matched]
            target_add = np.r_[train, target_matched]
            valid_access = set(np.r_[train, held_source, support].tolist())
            algorithms = {"frozen": (train, train, None)}
            if not is_source:
                algorithms.update({
                    "lda_target": (target_all, train, support),
                    "full_target": (target_all, target_all, support),
                    "bias_target": (train, train, support),
                    "target_only": (support, support, support),
                    "source_lda60": (source_all, train, held_source),
                    "source_full60": (source_all, source_all, held_source),
                    "matched_source_lda": (source_add, train, source_matched),
                    "matched_source_full": (source_add, source_add, source_matched),
                    "matched_target_lda": (target_add, train, target_matched),
                    "matched_target_full": (target_add, target_add, target_matched),
                })
            for role, selection in (("source_train", train), ("source_run2", held_source),
                                    ("current_support", support), ("query", query)):
                counts = label_counts(y, selection)
                coverage.append({"subject": participant, "cohort": cohort, "session": session,
                                 "window": window, "condition": condition, "role": role,
                                 "left": counts[0], "right": counts[1]})
            for name, (indices, csp_idx, extension) in algorithms.items():
                all_fit = set(indices.tolist()) | set(csp_idx.tolist())
                if extension is not None:
                    all_fit |= set(extension.tolist())
                if not all_fit <= valid_access or set(query.tolist()).intersection(all_fit):
                    raise ValueError("A fit received query or non-current support data")
                counts = [label_counts(y, part) for part in (indices, csp_idx)]
                source_counts, support_counts = label_counts(y, train), label_counts(y, support)
                ext_counts = label_counts(y, extension) if extension is not None else None
                reason = ""
                model = None
                bias = 0.0
                if min(label_counts(y, query)) == 0:
                    reason = "query_missing_class"
                elif min(c for pair in counts for c in pair) < minimum:
                    reason = "insufficient_fit_class_count"
                elif ext_counts is not None and min(ext_counts) < minimum:
                    reason = "insufficient_extension_class_count"
                else:
                    try:
                        model = fit(indices, csp_idx)
                        csp, lda = model
                        if name == "bias_target":
                            scores = lda.decision_function(csp.transform(X[support]))
                            bias = float(np.mean([scores[y[support] == label].mean() for label in (0, 1)]))
                        scores = lda.decision_function(csp.transform(X[query])) - bias
                        if not np.isfinite(scores).all():
                            raise ValueError("nonfinite decision scores")
                        predictions = (scores > 0).astype(int)
                    except (ValueError, np.linalg.LinAlgError, FloatingPointError) as error:
                        reason = f"fit_failure_{type(error).__name__}: {error}"
                fit_rows.append({
                    "subject": participant, "cohort": cohort, "session": session, "window": window,
                    "condition": condition, "method": name, "failure_reason": reason,
                    "source_train_class_counts": source_counts, "current_support_class_counts": support_counts,
                    "lda_fit_class_counts": counts[0], "csp_fit_class_counts": counts[1],
                    "extension_class_counts": ext_counts, "query_class_counts": label_counts(y, query),
                    "lda_fit_ids": [ids[i] for i in indices], "csp_fit_ids": [ids[i] for i in csp_idx],
                    "bias_support_ids": [ids[i] for i in support] if name == "bias_target" else [],
                    "bias_midpoint": bias,
                })
                if reason:
                    continue
                for idx, guess, score in zip(query, predictions, scores, strict=True):
                    prediction_rows.append({
                        "subject": participant, "cohort": cohort, "session": session,
                        "run": trial_rows[idx]["run"], "trial_id": ids[idx],
                        "window": window, "condition": condition, "method": name,
                        "label": int(y[idx]), "prediction": int(guess), "decision_score": float(score),
                        "query_high_amplitude": bool(bad[idx]),
                        "support_min_class_count": min(support_counts),
                    })
                if window == "cue_0_5" and condition == "historical" and (name == "full_target" or (
                    name == "frozen" and is_source
                )):
                    for component in ("patterns", "filters"):
                        topographies[f"{session}_{component}"] = getattr(model[0], component + "_")[:4].copy()
    csv_file(output / "predictions.csv", prediction_rows)
    csv_file(output / "role_counts.csv", coverage)
    atomic_write(output / "fit_trials.json", json.dumps(fit_rows, indent=2).encode())
    staging = output / "csp_topographies.part"
    with staging.open("wb") as stream:
        np.savez_compressed(stream, channels=np.asarray(CHANNEL_NAMES), **topographies)
    os.replace(staging, output / "csp_topographies.npz")
    files = {path.name: sha256_file(path) for path in sorted(output.iterdir()) if path.is_file()}
    atomic_write(output / "participant_receipt.json", json.dumps({
        "subject": participant, "cohort": cohort, "total_trial_identities": len(data.source_events),
        "five_second_complete_trials": len(trial_rows), "verified_early_task_trials": int(verified.sum()),
        "prediction_rows": len(prediction_rows), "runtime_seconds": time.perf_counter() - started,
        "files": files, "config_sha256": sha256_file(CONFIG), "scorer_sha256": sha256_file(Path(__file__)),
    }, indent=2).encode())
    print(f"{participant}: {len(prediction_rows)} predictions, {int(verified.sum())} verified early trials",
          flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--subjects", nargs="+")
    args = parser.parse_args()
    plan = json.loads(CONFIG.read_text())
    original = json.loads(Path(plan["historic_config"]).read_text())
    split = json.loads(Path(plan["historical_split"]).read_text())
    mapping = read_mapping(Path(plan["timing_table"]))
    mne.set_log_level("ERROR")
    done = []
    for subject in args.subjects or original["subjects"]:
        folder = args.output / subject
        folder.mkdir(parents=True, exist_ok=True)
        final = folder / "participant_receipt.json"
        if final.exists():
            receipt = json.loads(final.read_text())
            if (receipt["config_sha256"] != sha256_file(CONFIG)
                    or receipt["scorer_sha256"] != sha256_file(Path(__file__))
                    or any(sha256_file(folder / f) != h for f, h in receipt["files"].items())):
                raise ValueError(f"Existing experiment files differ from their receipt: {subject}")
            print(f"{subject}: verified checkpoint", flush=True)
        else:
            data = load_subject(args.source, subject, original, split)
            run_subject(data, args.source, plan, mapping, folder)
        done.append({"subject": subject, "receipt_sha256": sha256_file(final)})
    if not args.subjects:
        atomic_write(args.output / "run_receipt.json", json.dumps({
            "status": "verified_complete", "participants": done, "python": sys.version.split()[0],
            "mne": mne.__version__, "plan_sha256": sha256_file(CONFIG),
            "scorer_sha256": sha256_file(Path(__file__)), "isolated_result_directory": True,
        }, indent=2).encode())


if __name__ == "__main__":
    main()
