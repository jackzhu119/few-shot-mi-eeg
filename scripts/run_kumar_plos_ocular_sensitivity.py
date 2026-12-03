"""Test one linear ocular component on same-version matched EEG and EOG."""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import mne
import numpy as np
from scipy.signal import butter, resample_poly, sosfiltfilt
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

from audit_kumar_gdf_phase_mapping_20261016 import parse_events, parse_fixed_header, parse_variable_header
from learning_preserving_bci.datasets.kumar import CHANNEL_NAMES, load_subject, sha256_file
from learning_preserving_bci.decoders.csp_lda import make_csp_lda
from stage_kumar_revision_gdf import PEOPLE
from stage_kumar_revision_source import atomic_write

EOG = ["sens1", "sens2", "sens3"]
PRE_START, PRE_STOP = 512, 64
SOS = butter(4, [8, 30], btype="bandpass", fs=512, output="sos")


def filter_clip(values: np.ndarray) -> np.ndarray:
    values = values - values[..., :1]
    values = values - values.mean(axis=-1, keepdims=True)
    y = resample_poly(sosfiltfilt(SOS, values, axis=-1), 1, 4, axis=-1)
    return y - y.mean(axis=-1, keepdims=True)


def native_events(path: Path) -> list[dict]:
    with path.open("rb") as stream:
        fixed = parse_fixed_header(stream.read(256))
        header = parse_variable_header(stream.read(fixed["header_bytes"] - 256), fixed)
        stream.seek(header["event_table_offset"])
        events = parse_events(stream.read(), header)["events"]
    return [r for r in events if r["code"] in (769, 770)]


def voltage_pair(derivative, original, start: int, stop: int) -> float:
    a = derivative.get_data(picks=CHANNEL_NAMES, start=start, stop=stop)
    labels = {name.casefold(): name for name in original.ch_names}
    b = original.get_data(picks=[labels[name.casefold()] for name in CHANNEL_NAMES], start=start, stop=stop)
    a -= a.mean(axis=-1, keepdims=True)
    b -= b.mean(axis=-1, keepdims=True)
    return float(((a * b).sum(axis=-1) / (np.linalg.norm(a, axis=-1) * np.linalg.norm(b, axis=-1))).min())


def extract(root: Path, trials: list[dict], original_rows: list[dict], members: dict) -> tuple:
    task_eyes, pre = {}, {}
    records = []
    by_file, all_source = defaultdict(list), defaultdict(list)
    for trial in trials:
        by_file[trial["source_file"]].append(trial)
    for row in original_rows:
        all_source[row["source_file"]].append(row)
    for edf, case in by_file.items():
        mapping = sorted(all_source[edf], key=lambda r: int(r["source_row"]))
        named = {row["original_gdf_path"] for row in mapping}
        gdf, = named
        path = root / "gdf" / gdf
        if sha256_file(path) != members[gdf]["sha256"]:
            raise ValueError(f"Original GDF hash changed: {gdf}")
        anchors = [(int(row["cue_sample_0based"]), int(row["cue_code"])) for row in mapping]
        if anchors != [(r["sample_0based"], r["code"]) for r in native_events(path)]:
            raise ValueError(f"Original event annotations do not match all derivative rows: {edf}")
        paired = {row["trial_id"]: row for row in mapping}
        with (mne.io.read_raw_edf(root / "edf" / edf, preload=False, verbose=False) as a,
              mne.io.read_raw_gdf(path, eog=EOG, stim_channel="Status", preload=False, verbose=False) as b):
            if a.n_times != b.n_times or a.info["sfreq"] != 512 or b.info["sfreq"] != 512:
                raise ValueError(f"Waveform clock mismatch for {edf}")
            correlation = min(voltage_pair(a, b, anchor, anchor + 1024) for anchor, _ in anchors[::9])
            if not np.isfinite(correlation) or correlation < 0.98:
                raise ValueError(f"No same-clock EEG match for {edf}: {correlation}")
            for row in case:
                trial = row["trial_id"]
                sample = row["start_sample"]
                epoch = b.get_data(picks=EOG, start=sample, stop=sample + 2560)
                task_eyes[trial] = filter_clip(epoch)
                if row["role"] == "target_query":
                    continue
                look = paired[trial]["preceding_trial_rest_1000_sample_0based"]
                if look and 0 <= int(look) <= sample - PRE_START:
                    left, right = sample - PRE_START, sample - PRE_STOP
                    x = a.get_data(picks=CHANNEL_NAMES, start=left, stop=right)
                    x -= x.mean(axis=0, keepdims=True)
                    eyes = b.get_data(picks=EOG, start=left, stop=right)
                    pre[trial] = (filter_clip(x), filter_clip(eyes))
        records.append({"gdf": gdf, "sha256": members[gdf]["sha256"], "derivative": edf,
                        "n_exact_cues": len(anchors), "minimum_same_sample_eeg_correlation": correlation})
    return task_eyes, pre, records


def ridge_source(eyes: np.ndarray, brain: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    e = eyes.transpose(0, 2, 1).reshape(-1, eyes.shape[1])
    x = brain.transpose(0, 2, 1).reshape(len(e), -1)
    rms = np.sqrt(np.mean(e**2, axis=0))
    if not np.any(rms > 0):
        raise ValueError("The published EOG channels all lack dynamic variance")
    scale = np.where(rms > 0, rms, 1.0)
    z = e / scale
    coef = np.linalg.solve(z.T @ z + len(z) * .01 * np.eye(z.shape[1]), z.T @ x)
    return scale, coef


def modeled(eog: np.ndarray, scale: np.ndarray, coef: np.ndarray) -> np.ndarray:
    x = ((eog.transpose(0, 2, 1) / scale) @ coef).transpose(0, 2, 1)
    return x - x.mean(axis=-1, keepdims=True)


def shifted(values: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    n = values.shape[-1]
    shifts = rng.integers(32, n - 32 + 1, len(values))
    return np.stack([np.roll(v, int(k), axis=-1) for v, k in zip(values, shifts, strict=True)])


def evaluate(data, task: dict, pre: dict, group: str, seed: int) -> tuple[list, list, dict]:
    x = data.X.astype(float)
    y = data.y
    names = np.asarray([row["trial_id"] for row in data.metadata])
    roles = np.asarray([row["role"] for row in data.metadata])
    sessions = np.asarray([row["session"] for row in data.metadata])
    use = np.isin(roles, ("source_train", "target_support", "target_query"))
    x, y, names, roles, sessions = [z[use] for z in (x, y, names, roles, sessions)]
    train = roles == "source_train"
    task_eyes = np.stack([task[name] for name in names])
    calibration = [pre[n] for n in names[train] if n in pre]
    if len(calibration) < 8:
        raise ValueError("The fixed source intertrial windows supply too little EOG calibration")
    calib_eeg, calib_eog = map(np.stack, zip(*calibration, strict=True))
    fit = ridge_source(calib_eog, calib_eeg)
    rng = np.random.default_rng(seed)
    placebo = ridge_source(shifted(calib_eog, rng), calib_eeg)
    datasets = {"raw": x, "ocular_residual": x - modeled(task_eyes, *fit),
                "time_shift_residual": x - modeled(shifted(task_eyes, rng), *placebo)}
    rows, reliability = [], []
    for visit in range(1, 6):
        session = f"ses-{visit}"
        support = (roles == "target_support") & (sessions == session)
        held = [pre[n] for n in names[support] if n in pre]
        if held:
            held_eeg, held_eog = map(np.stack, zip(*held, strict=True))
            energy = np.sum(held_eeg**2)
            r2 = 1 - np.sum((held_eeg - modeled(held_eog, *fit))**2) / energy
            sham = 1 - np.sum((held_eeg - modeled(shifted(held_eog, rng), *placebo))**2) / energy
            reliability.append({"session": session, "pre_cue_windows": len(held),
                                "heldout_eeg_r_squared": float(r2), "shift_r_squared": float(sham)})
        q = (roles == "target_query") & (sessions == session)
        mixed = train | support
        for variant, matrix in datasets.items():
            source = make_csp_lda(4).fit(matrix[train], y[train])
            csp = source.named_steps["csp"]
            lda = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto").fit(csp.transform(matrix[mixed]), y[mixed])
            refit = make_csp_lda(4).fit(matrix[mixed], y[mixed])
            for method, value in (("frozen", source.predict(matrix[q])),
                                  ("lda_target", lda.predict(csp.transform(matrix[q]))),
                                  ("full_target", refit.predict(matrix[q]))):
                for trial, label, prediction in zip(names[q], y[q], value, strict=True):
                    rows.append({"subject": data.metadata[0]["subject"], "acquisition": group, "session": session,
                                 "trial_id": trial, "variant": variant, "method": method,
                                 "label": int(label), "prediction": int(prediction)})
    return rows, reliability, {"source_pre_cue_windows": len(calibration),
                               "calibration_channels_with_dynamic_variance": int(
                                   np.count_nonzero(np.max(abs(calib_eog), axis=(0, 2)) > 0))}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--state", required=True, type=Path)
    args = ap.parse_args()
    output = args.state / "ocular_sensitivity"
    output.mkdir(exist_ok=False)
    plan = json.loads(Path("configs/kumar_plos_one_revision_20261203.json").read_text())
    original = json.loads(Path(plan["historic_config"]).read_text())
    gdf_receipt = json.loads((args.state / "gdf_receipt.json").read_text())
    members = {row["path"]: row for row in gdf_receipt["records"]}
    with Path(plan["timing_table"]).open(newline="") as stream:
        mapping = list(csv.DictReader(stream))
    rows, reports = [], []
    mne.set_log_level("ERROR")
    for participant in PEOPLE:
        all_rows = [row for row in mapping if row["subject"] == participant]
        data = load_subject(args.state / "edf", participant, original, plan["historical_split"])
        selected = [row for row in data.metadata if row["role"] in ("source_train", "target_support", "target_query")]
        task, pre, records = extract(args.state, selected, all_rows, members)
        group, = {row["gdf"].split("/")[2] for row in records}
        predictions, reliability, fit = evaluate(data, task, pre, group, seed=20261203 + int(participant[4:]))
        rows += predictions
        reports.append({"subject": participant, "acquisition": group, "recordings": records,
                        "reliability": reliability, **fit})
        print(f"{participant}: {len(predictions)} ocular-sensitivity predictions", flush=True)
    with (output / "ocular_trial_predictions.csv").open("x", newline="") as stream:
        sink = csv.DictWriter(stream, fieldnames=list(rows[0]))
        sink.writeheader()
        sink.writerows(rows)
    atomic_write(output / "ocular_sensitivity_receipt.json", json.dumps({"status": "complete", "reports": reports},
                                                                        indent=2).encode())


if __name__ == "__main__":
    main()
