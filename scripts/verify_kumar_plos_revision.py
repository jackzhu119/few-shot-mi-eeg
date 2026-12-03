"""Check fit access, paired query identity and reported differences independently."""

from __future__ import annotations

import argparse
import csv
import gzip
import json
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

from stage_kumar_revision_source import atomic_write

MATCHED = ("matched_target_full", "matched_source_full", "matched_target_lda", "matched_source_lda")


def no_leakage(wing: list[dict], frozen: dict) -> int:
    indexed = {(row["window"], row["condition"], row["session"], row["method"]): row for row in wing}
    for row in wing:
        method = row["method"]
        session = row["session"]
        fields = ("csp_fit_ids", "lda_fit_ids", "bias_support_ids")
        admissible = {"source_train", "target_support"}
        if method.startswith("source_") or method.startswith("matched_source_"):
            admissible = {"source_train", "source_validation"}
        for name in fields:
            use = row[name]
            if len(set(use)) != len(use):
                raise ValueError("Duplicate fitting trial")
            for trial_id in use:
                trial = frozen[trial_id]
                if trial["subject"] != row["subject"] or trial["role"] not in admissible:
                    raise ValueError("Fit includes cross-subject, held-out or impermissible data")
                if trial["role"] == "target_support" and trial["session"] != session:
                    raise ValueError("Fit includes noncurrent target support")
                if row["condition"] == "full_qc" and trial["qc_peak_to_peak_over_250uv"]:
                    raise ValueError("A high-amplitude trial entered a complete-QC fit")
        if method == "matched_target_full":
            prefix = (row["window"], row["condition"], session)
            controls = [indexed[(*prefix, name)] for name in MATCHED]
            if len({tuple(x["lda_fit_class_counts"]) for x in controls}) != 1:
                raise ValueError("Matched fits diverge in total or classwise count")
            if len({tuple(x["extension_class_counts"]) for x in controls}) != 1:
                raise ValueError("Matched additions diverge in classwise count")
    return len(wing)


def exact_ba(rows: dict) -> Fraction:
    result = []
    for label in (0, 1):
        class_hits = [guess == label for truth, guess in rows.values() if truth == label]
        result.append(Fraction(sum(class_hits), len(class_hits)))
    return sum(result) / 2


def independent_predictions(path: Path, frozen: dict) -> tuple[dict, int]:
    grouped = defaultdict(dict)
    count = 0
    with gzip.open(path, mode="rt", newline="") as stream:
        for r in csv.DictReader(stream):
            identity = (r["subject"], r["session"], r["window"], r["condition"])
            idx = (*identity, r["method"])
            trial = frozen[r["trial_id"]]
            if (trial["subject"], trial["session"]) != identity[:2] or trial["role"] not in {
                "target_query", "source_query",
            }:
                raise ValueError("An evaluation row violates the frozen query split")
            if r["condition"] == "full_qc" and trial["qc_peak_to_peak_over_250uv"]:
                raise ValueError("A flagged trial entered a complete-QC query")
            if r["trial_id"] in grouped[idx]:
                raise ValueError("Duplicate evaluation identity")
            grouped[idx][r["trial_id"]] = (int(r["label"]), int(r["prediction"]))
            count += 1
    common = {}
    for key, entries in grouped.items():
        ident = key[:-1]
        trial_labels = {t: y for t, (y, _) in entries.items()}
        if common.setdefault(ident, trial_labels) != trial_labels:
            raise ValueError("Models did not use identical evaluation observations")
    return grouped, count


def contrast(groups: dict, subjects: list[str], window: str, condition: str, pair: tuple) -> tuple:
    by_subject = defaultdict(list)
    for identity in groups:
        person, session, w, c, method = identity
        if (person not in subjects or session == "ses-0" or (w, c, method) != (window, condition, pair[0])):
            continue
        baseline = (*identity[:-1], pair[1])
        if baseline in groups:
            by_subject[person].append(exact_ba(groups[identity]) - exact_ba(groups[baseline]))
    values = [sum(items) / len(items) for items in by_subject.values()]
    return float(100 * sum(values) / len(values)), len(values), sum(map(len, by_subject.values()))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--state", required=True, type=Path)
    args = ap.parse_args()
    state = args.state
    plan = json.loads(Path("configs/kumar_plos_one_revision_20261203.json").read_text())
    original = json.loads(Path(plan["historic_config"]).read_text())
    frozen = {t["trial_id"]: t for t in json.loads(Path(plan["historical_split"]).read_text())["trials"]}
    fits = sum(no_leakage(json.loads(f.read_text()), frozen) for f in (state / "results").glob("sub-*/fit_trials.json"))
    groups, n = independent_predictions(state / "statistics/trial_predictions.csv.gz", frozen)
    checks = (
        ("cue_0_5", "historical", ("full_target", "frozen"), "full_minus_frozen"),
        ("cue_0_5", "historical", ("full_target", "lda_target"), "full_minus_lda"),
        ("cue_0_5", "historical", ("matched_target_full", "matched_source_full"), "full_target_minus_matched_source"),
        ("cue_0_5", "full_qc", ("full_target", "frozen"), "full_minus_frozen"),
        ("post_cue_2_4", "historical", ("full_target", "frozen"), "full_minus_frozen"),
        ("post_cue_2_4", "verified_early_task", ("full_target", "lda_target"), "full_minus_lda"),
    )
    summary = list(csv.DictReader((state / "statistics/contrast_summary.csv").open()))
    validated = []
    for window, condition, pair, name in checks:
        pp, people, sessions = contrast(groups, original["final_test_subjects"], window, condition, pair)
        (row,) = [r for r in summary if (r["window"], r["condition"], r["contrast"], r["cohort"]) == (
            window, condition, name, "primary12")]
        if abs(pp - float(row["mean_pp"])) > 1e-10 or (people, sessions) != (
            int(row["participants"]), int(row["sessions"])
        ):
            raise ValueError(f"Independent rational-count calculation disagrees for {name}")
        validated.append({"window": window, "condition": condition, "contrast": name, "mean_pp": pp,
                          "participants": people, "sessions": sessions})
    ocular = list(csv.DictReader((state / "ocular_sensitivity/ocular_trial_predictions.csv").open()))
    for r in ocular:
        if r["variant"] != "raw":
            continue
        pair = (r["subject"], r["session"], "cue_0_5", "historical", r["method"])
        if groups[pair][r["trial_id"]] != (int(r["label"]), int(r["prediction"])):
            raise ValueError("The alternate ocular runner's raw-arm prediction changed")
    outcome = {"prediction_rows": n, "fit_attempts": fits, "query_cells": len(groups), "validated": validated,
               "ocular_raw_arm_rows_match": sum(r["variant"] == "raw" for r in ocular)}
    atomic_write(state / "independent_revision_validation.json", (json.dumps(outcome, indent=2) + "\n").encode())
    print(json.dumps(outcome), flush=True)


if __name__ == "__main__":
    main()
