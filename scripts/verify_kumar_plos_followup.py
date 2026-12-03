"""Verify the timing sensitivity by trial identity and integer confusion counts."""

import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path

import numpy as np


def csv_rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def verify(root, original_results):
    early = root / "EarlyTask"
    receipt = json.loads((early / "Receipt.json").read_text())
    for name, digest in receipt["files"].items():
        assert hashlib.sha256((early / name).read_bytes()).hexdigest() == digest, name
    coverage = {row["trial_id"]: row for row in csv_rows(early / "Trial_Coverage.csv")}
    assert len(coverage) == 7200
    for row in coverage.values():
        if row["timing_status"] == "eligible":
            assert int(float(row["task_end"])) - int(float(row["task_start"])) >= 1024
    fits = {(f["subject"], f["session"], f["condition"], f["window"]): f
            for f in json.loads((early / "Fit_Identities.json").read_text())}
    assert len(fits) == 360
    for f in fits.values():
        ids = [trial for group in ("source", "support", "query") for trial in f[f"{group}_ids"]]
        assert len(ids) == len(set(ids))
        for group, role in (("source", "source_train"), ("support", "target_support"), ("query", "target_query")):
            retained = [coverage[x] for x in f[f"{group}_ids"]]
            assert all(row["subject"] == f["subject"] and row["role"] == role
                       and row["timing_status"] == "eligible" for row in retained)
            if f["condition"] == "first_half_amplitude_qc":
                assert all(row["amplitude_flag"] == "False" for row in retained)
            assert [sum(int(float(row["label"])) == c for row in retained) for c in (0, 1)] == f[f"{group}_counts"]
    predictions = defaultdict(dict)
    for row in csv_rows(early / "Trial_Predictions.csv"):
        cell = tuple(row[k] for k in ("subject", "session", "condition", "window", "method"))
        tid = row["trial_id"]
        assert tid not in predictions[cell]
        assert int(row["label"]) == int(float(coverage[tid]["label"]))
        predictions[cell][tid] = (int(row["label"]), int(row["prediction"]))
    ba = {}
    for key, pairs in predictions.items():
        assert set(pairs) == set(fits[key[:-1]]["query_ids"])
        assert fits[key[:-1]]["method_status"][key[-1]] == "fit_and_scored"
        counts = Counter(pairs.values())
        ba[key] = sum((Fraction(counts[c,c], counts[c,0] + counts[c,1]) for c in (0, 1)), Fraction()) / 2
    count = 0
    for row in csv_rows(early / "Contrast_Summary.csv"):
        group = {"primary12": "final_test", "development6": "development", "all18": None}[row["cohort"]]
        ref = {"full_minus_frozen": "frozen", "full_minus_lda": "lda_target"}[row["contrast"]]
        people = defaultdict(list)
        for s, j, condition, window in fits:
            f = fits[s,j,condition,window]
            if window != "cue_0_5" or condition != row["condition"] or (group and group != f["cohort"]):
                continue
            cue = [ba.get((s,j,condition,"cue_0_5", method)) for method in ("full_target", ref)]
            task = [ba.get((s,j,condition,"task_start_1s", method)) for method in ("full_target", ref)]
            if None in cue + task:
                continue
            first, second = (pair[0] - pair[1] for pair in (cue, task))
            values = {"cue_0_5": first, "task_start_1s": second, "early_minus_cue": second-first}
            people[s].append(values[row["window"]])
        expected_mean = sum((sum(values) / len(values) for values in people.values()), Fraction()) / len(people)
        assert len(people) == int(row["participants"])
        assert sum(map(len, people.values())) == int(row["sessions"])
        assert abs(float(expected_mean * 100) - float(row["mean_pp"])) < 1e-10, row
        means = np.array([float(sum(people[p]) / len(people[p]) * 100) for p in sorted(people)])
        indices = np.random.default_rng(42).integers(0, len(means), size=(10000, len(means)))
        low, high = np.quantile(np.mean(means[indices], axis=1), (0.025, 0.975))
        assert abs(low - float(row["low_pp"])) < 1e-10 and abs(high - float(row["high_pp"])) < 1e-10
        count += 1

    filter_rows = csv_rows(root / "FilterWeights" / "Filter_Participant_Shares.csv")
    frontal = ("F7", "F3", "Fz", "F4", "F8")
    central = ("C3", "Cz", "C4")
    for row in filter_rows:
        with np.load(original_results / row["subject"] / "csp_topographies.npz") as arrays:
            channels = list(arrays["channels"])
            for region, roi in (("frontal", frontal), ("central", central)):
                estimates = []
                for j in range(6):
                    filters = arrays[f"ses-{j}_filters"]
                    fractions = [sum(weight[channels.index(c)]**2 for c in roi) / (weight @ weight)
                                 for weight in filters]
                    estimates.append(np.mean(fractions)*100)
                assert abs(estimates[0] - float(row[f"{region}_source_percent"])) < 1e-10
                assert abs(np.mean(estimates[1:]) - float(row[f"{region}_target_percent"])) < 1e-10
    return {"trial_rows": len(coverage), "prediction_rows": sum(map(len, predictions.values())),
            "planned_cells": len(fits), "independent_contrasts": count,
            "verified_filter_participants": len(filter_rows),
            "timing_status_counts": dict(Counter(x["timing_status"] for x in coverage.values())),
            "fit_status_counts": dict(Counter(v for f in fits.values() for v in f["method_status"].values()))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", required=True, type=Path)
    parser.add_argument("--baseline-results", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.audit, args.baseline_results), indent=2))
