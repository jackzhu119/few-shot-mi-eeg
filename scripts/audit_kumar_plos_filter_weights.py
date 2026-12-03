"""Summarize recorded CSP filter weights separately from activation patterns."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from learning_preserving_bci.datasets.kumar import CHANNEL_NAMES
from summarize_kumar_plos_revision import bootstrap


REGIONS = {"frontal": ("F7", "F3", "Fz", "F4", "F8"), "central": ("C3", "Cz", "C4")}


def run(source, output):
    rows = pd.read_csv(source)
    keys = ["subject", "session", "matched_component"]
    filters = rows.pivot(index=keys, columns="electrode", values="filter_weight")
    if len(filters) != 18 * 6 * 4 or set(filters.columns) != set(CHANNEL_NAMES) or filters.isna().any().any():
        raise ValueError("The public coefficient table does not contain all 432 fitted filters")
    denominator = filters.pow(2).sum(axis=1)
    if not np.all(np.isfinite(denominator) & (denominator > 0)):
        raise ValueError("A coefficient vector cannot be normalized")
    weights = pd.DataFrame({name: filters[list(channels)].pow(2).sum(axis=1) / denominator
                            for name, channels in REGIONS.items()}).reset_index()
    weights["period"] = np.where(weights["session"].eq("ses-0"), "source", "target")
    pairs = weights.groupby(["subject", "period"])[list(REGIONS)].mean().unstack("period")
    people = pd.DataFrame(index=pairs.index)
    stats = []
    for region in REGIONS:
        for period in ("source", "target"):
            people[f"{region}_{period}_percent"] = 100 * pairs[region, period]
        change = people[f"{region}_target_percent"] - people[f"{region}_source_percent"]
        people[f"{region}_change_pp"] = change
        result = bootstrap(change.to_numpy())
        stats.append({"region": region, "participants": result["n"],
                      "source_mean_percent": people[f"{region}_source_percent"].mean(),
                      "target_mean_percent": people[f"{region}_target_percent"].mean(),
                      "mean_change_pp": result["mean"], "low_pp": result["ci95"][0],
                      "high_pp": result["ci95"][1]})
    output.mkdir(exist_ok=True, parents=True)
    weights.to_csv(output / "Filter_Component_Shares.csv", index=False)
    people.to_csv(output / "Filter_Participant_Shares.csv")
    summary = pd.DataFrame(stats)
    summary.to_csv(output / "Filter_Contrast_Summary.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    run(args.source, args.output)
