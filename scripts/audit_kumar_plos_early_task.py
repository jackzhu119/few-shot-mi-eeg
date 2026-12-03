"""Run the task-first-half sensitivity from the original event and split ledgers."""

import argparse
import json
import os
from pathlib import Path
import time

import mne
import numpy as np
import pandas as pd
from sklearn.base import clone

from learning_preserving_bci.datasets.kumar import load_subject, sha256_file
from learning_preserving_bci.decoders.csp_lda import make_csp_lda
from run_kumar_plos_revision import CONFIG, label_counts, post_cue_epochs, read_mapping
from stage_kumar_revision_source import atomic_write
from summarize_kumar_plos_revision import bootstrap, score


WINDOWS = ("cue_0_5", "task_start_1s")
CONDITIONS = ("first_half", "first_half_amplitude_qc")
METHODS = ("frozen", "lda_target", "full_target")


def bind_trial(trial, row):
    if row["phase_mapping_success"] != "True":
        return "task_timing_unverified", None, None
    if (
        float(row["sample_rate"]) != 512
        or row["class"] != trial["label"]
        or row["source_file"] != trial["source_file"]
        or int(row["cue_sample_0based"]) != trial["start_sample"]
        or row["frozen_role"] != trial["role"]
    ):
        raise ValueError(f"Event and EEG role records differ for {trial['trial_id']}")
    start = int(row["task_start_sample_0based"])
    end = int(row["task_end_sample_0based"])
    if not trial["start_sample"] <= start < end:
        raise ValueError(f"Invalid task interval for {trial['trial_id']}")
    if end - start < 2 * 512:
        return "task_shorter_than_two_seconds", start, end
    return "eligible", start, end


def run_subject(data, source, timing, plan):
    y = data.y
    roles = np.asarray([trial["role"] for trial in data.metadata])
    sessions = np.asarray([trial["session"] for trial in data.metadata])
    ids = [trial["trial_id"] for trial in data.metadata]
    bad = np.asarray([trial["qc_peak_to_peak_over_250uv"] for trial in data.metadata])
    rows = []
    phase_clips = []
    phase_idx = []
    for idx, trial in enumerate(data.metadata):
        decision, start, end = bind_trial(trial, timing[trial["trial_id"]])
        rows.append({"subject": trial["subject"], "cohort": trial["cohort"],
                     "session": trial["session"], "run": trial["run"], "role": trial["role"],
                     "trial_id": trial["trial_id"], "label": int(y[idx]), "task_start": start,
                     "task_end": end, "timing_status": decision, "amplitude_flag": bool(bad[idx])})
        if decision == "eligible":
            phase_idx.append(idx)
            phase_clips.append({**trial, "start_sample": start})
    incomplete = {trial["trial_id"] for trial in data.source_events} - set(ids)
    for tid in sorted(incomplete):
        row = timing[tid]
        rows.append({"subject": row["subject"], "cohort": row["frozen_cohort"],
                     "session": row["session"], "run": row["run"], "role": row["frozen_role"],
                     "trial_id": tid, "label": None, "task_start": None, "task_end": None,
                     "timing_status": "incomplete_original_window", "amplitude_flag": None})
    assert len(rows) == len(data.source_events)

    eligible = np.zeros(len(y), dtype=bool)
    eligible[phase_idx] = True
    early = np.zeros((len(y), data.X.shape[1], 128), dtype=np.float64)
    early[phase_idx] = post_cue_epochs(source, phase_clips, [0, 1])
    matrices = dict(zip(WINDOWS, (np.asarray(data.X, dtype=float), early), strict=True))
    subject, cohort = data.metadata[0]["subject"], data.metadata[0]["cohort"]
    predictions, fitting = [], []
    for condition in CONDITIONS:
        mask = eligible if condition == "first_half" else eligible & ~bad
        train = np.flatnonzero(mask & (roles == "source_train"))
        train_counts = label_counts(y, train)
        for window, X in matrices.items():
            source_model = None
            source_failure = ""
            if min(train_counts) < plan["min_fit_per_class"]:
                source_failure = "insufficient_source_class_counts"
            else:
                try:
                    source_model = make_csp_lda().fit(X[train], y[train])
                except (ValueError, np.linalg.LinAlgError, FloatingPointError) as exc:
                    source_failure = f"{type(exc).__name__}: {exc}"
            for i in range(1, 6):
                session = f"ses-{i}"
                session_mask = mask & (sessions == session)
                support = np.flatnonzero(session_mask & (roles == "target_support"))
                query = np.flatnonzero(session_mask & (roles == "target_query"))
                if np.intersect1d(np.r_[train, support], query).size:
                    raise ValueError("A query identity entered a fit")
                support_counts = label_counts(y, support)
                query_counts = label_counts(y, query)
                available = {
                    "subject": subject, "cohort": cohort, "session": session,
                    "window": window, "condition": condition, "source_counts": train_counts,
                    "support_counts": support_counts, "query_counts": query_counts,
                    "source_ids": [ids[x] for x in train], "support_ids": [ids[x] for x in support],
                    "query_ids": [ids[x] for x in query], "method_status": {},
                }
                for method in METHODS:
                    reason = source_failure
                    if not reason and min(query_counts) == 0:
                        reason = "query_missing_class"
                    if not reason and method != "frozen" and min(support_counts) < plan["min_fit_per_class"]:
                        reason = "insufficient_support_class_counts"
                    if not reason:
                        try:
                            fit_ids = np.r_[train, support]
                            if method == "frozen":
                                scores = source_model.decision_function(X[query])
                            elif method == "lda_target":
                                csp = source_model.named_steps["csp"]
                                lda = clone(source_model.named_steps["lda"])
                                lda.fit(csp.transform(X[fit_ids]), y[fit_ids])
                                scores = lda.decision_function(csp.transform(X[query]))
                            else:
                                scores = make_csp_lda().fit(X[fit_ids], y[fit_ids]).decision_function(X[query])
                            if not np.isfinite(scores).all():
                                raise ValueError("Nonfinite decision scores")
                        except (ValueError, np.linalg.LinAlgError, FloatingPointError) as exc:
                            reason = f"{type(exc).__name__}: {exc}"
                    available["method_status"][method] = reason or "fit_and_scored"
                    if not reason:
                        for j, decision in zip(query, scores, strict=True):
                            predictions.append({"subject": subject, "cohort": cohort, "session": session,
                                                "window": window, "condition": condition, "method": method,
                                                "trial_id": ids[j], "label": int(y[j]),
                                                "prediction": int(decision > 0)})
                fitting.append(available)
    return {"coverage": rows, "fits": fitting, "predictions": predictions}


def summarize(predictions, plan):
    index = ["subject", "cohort", "session", "condition", "method"]
    identity = predictions.groupby([*index, "window"])["trial_id"].agg(frozenset).unstack()
    if not identity[WINDOWS[0]].equals(identity[WINDOWS[1]]):
        raise ValueError("The time-window comparisons have different query identities")
    wide = score(predictions).pivot(
        index=["subject", "cohort", "session", "window", "condition"], columns="method", values="ba"
    )
    wide["full_minus_frozen"] = wide["full_target"] - wide["frozen"]
    wide["full_minus_lda"] = wide["full_target"] - wide["lda_target"]
    scores = wide.reset_index()
    contrast_keys = ["full_minus_frozen", "full_minus_lda"]
    trial_pairs = scores.pivot(index=["subject", "cohort", "session", "condition"],
                              columns="window", values=contrast_keys)
    paired = {key: trial_pairs[key].dropna() for key in contrast_keys}
    participant_rows, summary = [], []
    for key, complete in paired.items():
        complete = complete.assign(early_minus_cue=complete[WINDOWS[1]] - complete[WINDOWS[0]]).reset_index()
        conditions = complete.groupby("condition")
        for condition, frame in conditions:
            for cohort, selection in (("all18", frame), ("primary12", frame[frame["cohort"].eq("final_test")]),
                                      ("development6", frame[frame["cohort"].eq("development")])):
                columns = [*WINDOWS, "early_minus_cue"]
                means = selection.groupby("subject")[columns].mean()
                for window in columns:
                    if means.empty:
                        continue
                    stat = bootstrap(means[window].to_numpy() * 100, plan["bootstrap_seed"],
                                     plan["bootstrap_replicates"])
                    summary.append({"cohort": cohort, "condition": condition, "window": window,
                                    "contrast": key, "sessions": len(selection), "participants": stat["n"],
                                    "mean_pp": stat["mean"], "low_pp": stat["ci95"][0],
                                    "high_pp": stat["ci95"][1]})
                    for subject, effect in means[window].items():
                        participant_rows.append({"cohort": cohort, "condition": condition, "window": window,
                                                 "contrast": key, "subject": subject, "effect_pp": 100 * effect})
    return scores, pd.DataFrame(participant_rows), pd.DataFrame(summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--spec", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    plan = json.loads(CONFIG.read_text())
    inputs = [CONFIG, Path(plan["historic_config"]), Path(plan["historical_split"]),
              Path(plan["timing_table"]), args.spec, Path(__file__)]
    bindings = {path.name: sha256_file(path) for path in inputs}
    original = json.loads(inputs[1].read_text())
    split = json.loads(inputs[2].read_text())
    mapping = read_mapping(inputs[3])
    mne.set_log_level("ERROR")
    collections = {name: [] for name in ("coverage", "fits", "predictions")}
    start = time.perf_counter()
    for subject in original["subjects"]:
        checkpoint = args.output / f"{subject}.json"
        if checkpoint.is_file():
            checkpoint_data = json.loads(checkpoint.read_text())
            if checkpoint_data.pop("bindings") != bindings:
                raise ValueError(f"Checkpoint provenance changed for {subject}")
            records = checkpoint_data
        else:
            data = load_subject(args.source, subject, original, split)
            records = run_subject(data, args.source, mapping, plan)
            atomic_write(checkpoint, json.dumps({"bindings": bindings, **records}).encode())
        for name in collections:
            collections[name].extend(records[name])
        print(f'{subject}: {len(records["predictions"])} predictions', flush=True)
    predictions = pd.DataFrame(collections["predictions"])
    scores, people, contrasts = summarize(predictions, plan)
    for filename, contents in (("Trial_Coverage.csv", pd.DataFrame(collections["coverage"])),
                               ("Trial_Predictions.csv", predictions), ("Session_Scores.csv", scores),
                               ("Participant_Contrasts.csv", people), ("Contrast_Summary.csv", contrasts)):
        staging = args.output / (filename + ".part")
        contents.to_csv(staging, index=False)
        os.replace(staging, args.output / filename)
    atomic_write(args.output / "Fit_Identities.json", json.dumps(collections["fits"]).encode())
    files = [x for x in args.output.iterdir() if x.suffix in {".csv", ".json"} and x.name != "Receipt.json"]
    atomic_write(args.output / "Receipt.json", json.dumps({"inputs": bindings,
        "pid": os.getpid(), "elapsed_seconds": time.perf_counter() - start,
        "files": {p.name: sha256_file(p) for p in sorted(files)}}, indent=2).encode())
    print(contrasts[contrasts["cohort"].eq("primary12")].to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
