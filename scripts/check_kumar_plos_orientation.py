"""Recompute the development support score halves and a classwise random reference."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import mne
import numpy as np

from learning_preserving_bci.datasets.kumar import load_subject
from learning_preserving_bci.decoders.csp_lda import make_csp_lda
from stage_kumar_revision_source import atomic_write

DRAWS = 10000
SEED = 20261203


def halves(values: np.ndarray, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    k = len(values) // 2
    order = np.argsort(rng.random((DRAWS, len(values))), axis=1)
    chosen = values[order[:, :k]]
    return chosen.mean(axis=1), (values.sum() - chosen.sum(axis=1)) / (len(values) - k)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "output", "plan"):
        ap.add_argument(f"--{name}", type=Path, required=True)
    args = ap.parse_args()
    plan = json.loads(args.plan.read_text())
    original = json.loads(Path(plan["historic_config"]).read_text())
    mne.set_log_level("ERROR")
    rng = np.random.default_rng(SEED)
    null = np.zeros(DRAWS, dtype=np.int64)
    rows = []
    for subject in original["development_subjects"]:
        data = load_subject(args.source, subject, original, plan["historical_split"],
                            allowed_roles={"source_train", "target_support"})
        training = np.array([r["role"] == "source_train" for r in data.metadata])
        model = make_csp_lda(4).fit(data.X[training].astype(float), data.y[training])
        scale = np.std(model.decision_function(data.X[training]), ddof=1)
        for visit in range(1, 6):
            session = f"ses-{visit}"
            support = np.array([r["role"] == "target_support" and r["session"] == session for r in data.metadata])
            scores = model.decision_function(data.X[support].astype(float))
            left, right = (scores[data.y[support] == code] for code in (0, 1))
            split_left, split_right = len(left) // 2, len(right) // 2
            d = (right[:split_right].mean() - left[:split_left].mean()) / (2 * scale)
            f = (right[split_right:].mean() - left[split_left:].mean()) / (2 * scale)
            l0, l1 = halves(left, rng)
            r0, r1 = halves(right, rng)
            alternate = (r0 - l0) * (r1 - l1) < 0
            null += alternate
            rows.append({"subject": subject, "session": session, "left_trials": len(left),
                         "right_trials": len(right), "first_half_signed_contrast": float(d),
                         "second_half_signed_contrast": float(f), "opposite_sign": bool(d * f < 0),
                         "random_opposite_probability": float(alternate.mean())})
    observed = sum(row["opposite_sign"] for row in rows)
    report = {"n_sessions": len(rows), "n_participants": len(original["development_subjects"]),
              "observed_opposite_sign": observed, "random_reference_average": float(null.mean()),
              "random_reference_95_range": np.quantile(null, [.025, .975]).tolist(),
              "mean_fraction_equal_or_more_opposite": float((null >= observed).mean()),
              "seed": SEED, "random_draws": DRAWS, "within_class_half_counts_preserved": True}
    args.output.mkdir(parents=True, exist_ok=False)
    with (args.output / "orientation_by_session.csv").open("x", newline="") as stream:
        out = csv.DictWriter(stream, fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)
    atomic_write(args.output / "orientation_summary.json", json.dumps(report, indent=2).encode())
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
