"""Recompute the submitted endpoints and summarize matched revision comparisons."""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import warnings
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd
import patsy
import statsmodels.formula.api as smf
from scipy.stats import hypergeom, norm, rankdata
from statsmodels.stats.multitest import multipletests

from stage_kumar_revision_source import atomic_write

KEYS = ["subject", "cohort", "session", "window", "condition"]
ORIGINAL_METHODS = {
    "source_only": "frozen",
    "frozen_csp_lda_recalibration": "lda_target",
    "refit_csp_lda": "full_target",
}
CONTRASTS = {
    "full_minus_frozen": {"full_target": 1, "frozen": -1},
    "lda_minus_frozen": {"lda_target": 1, "frozen": -1},
    "full_minus_lda": {"full_target": 1, "lda_target": -1},
    "bias_minus_frozen": {"bias_target": 1, "frozen": -1},
    "target_only_minus_frozen": {"target_only": 1, "frozen": -1},
    "full_minus_target_only": {"full_target": 1, "target_only": -1},
    "source60_full_minus_frozen": {"source_full60": 1, "frozen": -1},
    "source60_lda_minus_frozen": {"source_lda60": 1, "frozen": -1},
    "source60_full_minus_lda": {"source_full60": 1, "source_lda60": -1},
    "full_target_minus_matched_source": {"matched_target_full": 1, "matched_source_full": -1},
    "lda_target_minus_matched_source": {"matched_target_lda": 1, "matched_source_lda": -1},
    "matched_target_full_minus_lda": {"matched_target_full": 1, "matched_target_lda": -1},
    "matched_source_full_minus_lda": {"matched_source_full": 1, "matched_source_lda": -1},
    "component_by_origin_interaction": {
        "matched_target_full": 1, "matched_target_lda": -1,
        "matched_source_full": -1, "matched_source_lda": 1,
    },
}


def bootstrap(values: np.ndarray, seed: int = 42, size: int = 10000) -> dict:
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(values), size=(size, len(values)))
    coverage = np.quantile(values[draws].mean(axis=1), [0.025, 0.975])
    return {"mean": float(values.mean()), "ci95": coverage.tolist(), "n": int(len(values)),
            "n_positive": int((values > 0).sum()), "n_negative": int((values < 0).sum())}


def score(frame: pd.DataFrame) -> pd.DataFrame:
    metrics = frame.assign(correct=frame["label"].eq(frame["prediction"]))
    counts = (metrics.groupby([*KEYS, "method", "label"], observed=True)["correct"].agg(["mean", "size"])
              .unstack("label").dropna())
    result = counts[("mean", 0)].to_frame("left_recall")
    result["right_recall"] = counts[("mean", 1)]
    result["left_n"] = counts[("size", 0)].astype(int)
    result["right_n"] = counts[("size", 1)].astype(int)
    result["ba"] = (result["left_recall"] + result["right_recall"]) / 2
    return result.reset_index()


def verify_replay(pred: pd.DataFrame, baseline: Path) -> dict:
    official = pd.read_csv(baseline)
    official["method"] = official["method"].map(ORIGINAL_METHODS)
    official = official[official["session"].ne("ses-0") | official["method"].eq("frozen")]
    reference = pred[pred["condition"].eq("historical") & pred["window"].eq("cue_0_5")
                     & pred["method"].isin(ORIGINAL_METHODS.values())]
    key = ["subject", "session", "trial_id", "method"]
    fields = ["label", "prediction"]
    replay = official.merge(reference, on=key, how="outer", suffixes=("_saved", "_replay"),
                            indicator=True, validate="one_to_one")
    if (replay["_merge"] != "both").any() or not all(
        replay[name + "_saved"].equals(replay[name + "_replay"]) for name in fields
    ):
        raise ValueError(f"Historical trial replay has a mismatch ({replay['_merge'].value_counts().to_dict()})")
    return {"verified_rows": len(replay), "participants": int(replay["subject"].nunique()),
            "identical_labels_and_predictions": True}


def trial_groups(frame: pd.DataFrame, plan: dict) -> pd.DataFrame:
    table = pd.read_csv(plan["timing_table"])
    valid = table[table["phase_mapping_success"]].copy()
    valid["acquisition"] = valid["original_gdf_path"].str.extract(r"sourcedata/(?:Offline|Online)/(GR|PAR)/")
    if valid["acquisition"].isna().any() or (valid.groupby("subject")["acquisition"].nunique() != 1).any():
        raise ValueError("A mapped source subject does not have a unique acquisition group")
    group = valid.groupby("subject").agg(acquisition=("acquisition", "first"),
                                         aligned_original_trials=("trial_id", "size")).reset_index()
    if len(group) != frame["subject"].nunique():
        raise ValueError("One or more subjects lack a match to original group membership")
    return group


def session_contrasts(scores: pd.DataFrame, groups: pd.DataFrame) -> pd.DataFrame:
    wide = scores.pivot(index=KEYS, columns="method", values="ba")
    subsets = []
    for contrast, terms in CONTRASTS.items():
        matched = wide[list(terms)].dropna()
        delta = matched.mul(pd.Series(terms)).sum(axis=1).to_frame("difference").reset_index()
        delta["contrast"] = contrast
        subsets.append(delta)
    return (pd.concat(subsets, ignore_index=True).query("session != 'ses-0'")
            .merge(groups, on="subject", validate="many_to_one"))


def summarize_contrasts(sessions: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    keys = ["window", "condition", "contrast", "subject", "cohort", "acquisition"]
    people = sessions.groupby(keys, as_index=False, observed=True).agg(
        difference=("difference", "mean"), sessions=("session", "size"))
    summary = []
    for (phase, quality, contrast), block in people.groupby(keys[:3], observed=True):
        categories = {"all18": block, "primary12": block[block["cohort"].eq("final_test")],
                      "development6": block[block["cohort"].eq("development")]}
        for name, selected in tuple(categories.items()):
            for group in ("GR", "PAR"):
                categories[f"{name}_{group}"] = selected[selected["acquisition"].eq(group)]
        for name, selected in categories.items():
            if selected.empty:
                continue
            result = bootstrap(selected.sort_values("subject")["difference"].to_numpy())
            summary.append({"window": phase, "condition": quality, "contrast": contrast, "cohort": name,
                            "participants": len(selected), "sessions": int(selected["sessions"].sum()),
                            "mean_pp": 100 * result["mean"], "low_pp": 100 * result["ci95"][0],
                            "high_pp": 100 * result["ci95"][1], "positive_participants": result["n_positive"]})
    return people, pd.DataFrame(summary)


def signed_flip(values: np.ndarray) -> float:
    signs = np.asarray(list(itertools.product((-1, 1), repeat=len(values))))
    return float((np.abs(signs @ values) >= abs(values.sum()) - 1e-12).mean())


def historical_stats(people: pd.DataFrame) -> dict:
    base = people.query("window == 'cue_0_5' and cohort == 'final_test'")
    tests = []
    for condition, contrast in (("historical", "full_minus_frozen"), ("historical", "full_minus_lda"),
                                ("historical", "lda_minus_frozen"), ("query_qc", "full_minus_frozen")):
        frame = base[(base["condition"] == condition) & (base["contrast"] == contrast)]
        if condition == "query_qc":
            frame = frame[frame["sessions"] == 5]
        values = frame.sort_values("subject")["difference"].to_numpy()
        tests.append({"condition": condition, "contrast": contrast, "n": len(values),
                      "n_sessions": int(frame["sessions"].sum()), "sign_flip_p": signed_flip(values),
                      "difference_pp": float(100 * values.mean())})
    adjusted = multipletests([entry["sign_flip_p"] for entry in tests], method="holm")[1]
    for test, p in zip(tests, adjusted, strict=True):
        test["holm_p"] = float(p)
    raw = base.query("condition == 'historical'").pivot(index="subject", columns="contrast", values="difference")
    paired = raw[["full_minus_lda", "full_minus_frozen"]].to_numpy()
    rng = np.random.default_rng(42)
    draws = rng.integers(0, len(paired), size=(10000, len(paired)))
    mean = paired[draws].mean(axis=1)
    nonzero = mean[:, 1] != 0
    ratio = mean[nonzero, 0] / mean[nonzero, 1]
    return {"fixed_historical_exploratory_family": tests,
            "ratio": {"point": float(paired[:, 0].mean() / paired[:, 1].mean()),
                      "percentile95": np.quantile(ratio, [0.025, 0.975]).tolist(),
                      "nonpositive_denominators": int((mean[:, 1] <= 0).sum()),
                      "exactly_zero_denominators": int((~nonzero).sum()), "replicates": len(mean)}}


def mixed_models(sessions: pd.DataFrame) -> list[dict]:
    initial = sessions.query("window == 'cue_0_5' and condition == 'historical'")
    reports = []
    for name in ("full_minus_frozen", "full_minus_lda", "full_target_minus_matched_source",
                 "component_by_origin_interaction"):
        d = initial[initial["contrast"].eq(name)].copy()
        model = smf.mixedlm("difference ~ C(session) + C(acquisition) + C(cohort)",
                            data=d, groups=d["subject"])
        with warnings.catch_warnings(record=True) as notes:
            warnings.simplefilter("always")
            result = model.fit(reml=True, method="powell", disp=False)
        columns = list(result.fe_params.index)
        fixed = patsy.build_design_matrices([model.data.design_info], d, return_type="dataframe")[0]
        weight = 1 / d.groupby("subject")["subject"].transform("size").to_numpy()
        average = np.average(fixed[columns].to_numpy(), axis=0, weights=weight)
        mu = float(average @ result.fe_params)
        se = float(np.sqrt(average @ result.cov_params().loc[columns, columns] @ average))
        reports.append({
            "contrast": name, "participants": int(d["subject"].nunique()), "sessions": len(d),
            "mean_pp": 100 * mu, "ci95_pp": (100 * (mu + se * norm.ppf([.025, .975]))).tolist(),
            "converged": bool(result.converged), "participant_intercept_variance": float(result.cov_re.iloc[0, 0]),
            "warnings": [str(entry.message) for entry in notes],
        })
    return reports


def chance_reference(block: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, float]:
    mass = np.array([1.0])
    right, left = int(block["label"].sum()), int((1 - block["label"]).sum())
    predicted_right = int(block["prediction"].sum())
    for _, run in block.groupby("run"):
        positives = int(run["label"].sum())
        mass = np.convolve(mass, hypergeom.pmf(
            np.arange(positives + 1), len(run), positives, int(run["prediction"].sum())))
    ba = ((np.arange(len(mass)) / right) + (left - predicted_right + np.arange(len(mass))) / left) / 2
    n_tp = int((block["label"] * block["prediction"]).sum())
    return ba, mass / mass.sum(), float(ba[n_tp])


def chance_tables(predictions: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    d = predictions.query("window == 'cue_0_5' and condition == 'historical' and session != 'ses-0'")
    d = d[d["method"].isin(ORIGINAL_METHODS.values())]
    references, people = [], []
    rng = np.random.default_rng(10731)
    for (method, participant), frame in d.groupby(["method", "subject"]):
        observed, draws = [], []
        for session, block in frame.groupby("session"):
            ba, p, value = chance_reference(block)
            observed.append(value)
            draws.append(rng.choice(ba, size=20000, p=p))
            references.append({"method": method, "subject": participant, "session": session,
                               "ba": value, "threshold95": float(ba[np.searchsorted(np.cumsum(p), .95)]),
                               "p_exact": float(p[ba >= value - 1e-12].sum())})
        null = np.mean(draws, axis=0)
        value = float(np.mean(observed))
        people.append({"method": method, "subject": participant, "ba": value,
                       "threshold95": float(np.quantile(null, .95)),
                       "p_mc": float((1 + np.count_nonzero(null >= value - 1e-12)) / (1 + len(null)))})
    participants = pd.DataFrame(people)
    participants["holm"] = participants.groupby("method")["p_mc"].transform(
        lambda p: multipletests(p, method="holm")[1])
    return pd.DataFrame(references), participants


def baseline_association(points: list[dict]) -> dict:
    # Preserve exact ties in recall fractions before assigning the average ranks.
    x_rank = rankdata(np.asarray([row["ba"] for row in points], dtype=object))
    y_rank = rankdata(np.asarray([row["difference"] for row in points], dtype=object))
    x_rank -= x_rank.mean()
    y_rank -= y_rank.mean()
    denom = np.linalg.norm(x_rank) * np.linalg.norm(y_rank)
    rng = np.random.default_rng(313)
    rho = float(y_rank @ x_rank / denom)
    permutations = np.argsort(rng.random((10000, len(points))), axis=1)
    null = y_rank[permutations] @ x_rank / denom
    return {"n": len(points), "spearman_rho": rho,
            "two_sided_permutation_p": float((1 + (abs(null) >= abs(rho) - 1e-12).sum()) / 10001),
            "points": [{"subject": p["subject"], "ba": float(p["ba"]),
                        "difference": float(p["difference"])} for p in points]}


def baseline_associations(predictions: pd.DataFrame) -> dict:
    original = predictions.query("window == 'cue_0_5' and condition == 'historical'")
    arms = original[original["method"].isin(["frozen", "full_target"])]
    counts = (arms.assign(correct=arms["label"].eq(arms["prediction"]))
              .groupby(["subject", "cohort", "session", "method", "label"])["correct"]
              .agg(["sum", "size"]).unstack("label"))
    ba = {key: sum(Fraction(int(row["sum", c]), int(row["size", c])) for c in (0, 1)) / 2
          for key, row in counts.iterrows()}
    points = []
    for subject, cohort in sorted({(key[0], key[1]) for key in ba}):
        session_gains = [ba[subject, cohort, f"ses-{i}", "full_target"]
                         - ba[subject, cohort, f"ses-{i}", "frozen"] for i in range(1, 6)]
        points.append({"subject": subject, "cohort": cohort, "ba": ba[subject, cohort, "ses-0", "frozen"],
                       "difference": sum(session_gains) / len(session_gains)})
    primary = [point for point in points if point["cohort"] == "final_test"]
    return {"baseline_association": baseline_association(points),
            "baseline_association_primary": baseline_association(primary)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("results", "output", "baseline", "config"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    plan = json.loads(args.config.read_text())
    run = json.loads((args.results / "run_receipt.json").read_text())
    frames = []
    for subject in run["participants"]:
        path = args.results / subject["subject"]
        receipt = path / "participant_receipt.json"
        if hashlib.sha256(receipt.read_bytes()).hexdigest() != subject["receipt_sha256"]:
            raise ValueError(f"Changed participant receipt: {path.name}")
        recorded = json.loads(receipt.read_text())["files"]["predictions.csv"]
        if hashlib.sha256((path / "predictions.csv").read_bytes()).hexdigest() != recorded:
            raise ValueError(f"Changed prediction table: {path.name}")
        frames.append(pd.read_csv(path / "predictions.csv"))
    raw = pd.concat(frames, ignore_index=True)
    replay = verify_replay(raw, args.baseline)
    groups = trial_groups(raw, plan)
    raw5 = raw.query("condition == 'historical' and window == 'cue_0_5'")
    fitting_qc = raw.query("condition == 'full_qc' and window == 'cue_0_5'")
    query_qc = raw5[~raw5["query_high_amplitude"]].assign(condition="query_qc")
    match_cols = ["subject", "session", "method", "trial_id"]
    matched_original = raw5.merge(fitting_qc[match_cols], on=match_cols, validate="one_to_one")
    support_counts = fitting_qc[fitting_qc["support_min_class_count"] >= plan["min_support_sensitivity_per_class"]]
    combined = pd.concat([raw, query_qc, matched_original.assign(condition="historical_on_full_qc_cells"),
                          support_counts.assign(condition="full_qc_support_at_least_five")], ignore_index=True)
    scores = score(combined)
    sessions = session_contrasts(scores, groups)
    people, summary = summarize_contrasts(sessions)
    chances, participants = chance_tables(raw)
    data = {"historical_replay": replay, **historical_stats(people),
            "mixed_models": mixed_models(sessions), **baseline_associations(raw)}
    for name, df in (("acquisition_groups", groups), ("session_scores", scores), ("session_contrasts", sessions),
                     ("participant_contrasts", people), ("contrast_summary", summary), ("chance_sessions", chances),
                     ("chance_participants", participants)):
        df.to_csv(args.output / (name + ".csv"), index=False)
    raw.to_csv(args.output / "trial_predictions.csv.gz", compression={"method": "gzip", "mtime": 0}, index=False)
    atomic_write(args.output / "statistics.json", (json.dumps(data, indent=2, allow_nan=False) + "\n").encode())
    print(json.dumps({"status": "complete", "historical_replay": replay, "prediction_rows": len(raw),
                      "scored_cells": len(scores), "paired_participant_rows": len(people)}), flush=True)


if __name__ == "__main__":
    main()
