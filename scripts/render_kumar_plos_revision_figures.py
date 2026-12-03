"""Render publication figures from revision endpoints and actual CSP patterns."""

from __future__ import annotations

import argparse
from io import BytesIO
from pathlib import Path

import matplotlib
import mne
import numpy as np
import pandas as pd
from PIL import Image
from scipy.optimize import linear_sum_assignment

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.font_manager import FontProperties, fontManager  # noqa: E402

BLUE = "#205878"
TEAL = "#287F75"
GRAY = "#676D72"


def save(figure, output: Path, name: str) -> None:
    with BytesIO() as raster:
        figure.savefig(raster, format="png", dpi=600, facecolor="white")
        raster.seek(0)
        with Image.open(raster) as image:
            with image.convert("RGB") as flattened:
                flattened.save(output / (name + ".tif"), compression="tiff_lzw", dpi=(600, 600))
    for extension in ("pdf", "svg"):
        figure.savefig(output / f"{name}.{extension}")


def forest(ax, frame: pd.DataFrame, y: np.ndarray, *, color: str, label: str | None = None) -> None:
    ax.errorbar(frame["mean_pp"], y, xerr=[frame["mean_pp"] - frame["low_pp"],
                frame["high_pp"] - frame["mean_pp"]],
                fmt="o", linewidth=1.15, markersize=4.1, color=color, capsize=2.2, label=label)


def format_axis(ax, xlabel: str = "Paired balanced-accuracy difference (percentage points)") -> None:
    ax.axvline(0, ls="--", lw=.75, color="#969B9E", zorder=0)
    ax.set_xlabel(xlabel)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", linewidth=.35, alpha=.25)


def matched_figure(summary: pd.DataFrame, participants: pd.DataFrame, destination: Path) -> None:
    ids = ["full_minus_frozen", "full_minus_lda", "full_target_minus_matched_source",
           "lda_target_minus_matched_source", "matched_source_full_minus_lda",
           "component_by_origin_interaction", "bias_minus_frozen", "target_only_minus_frozen"]
    names = ["Full − frozen", "Full − LDA only", "Full target − matched source",
             "LDA target − matched source", "Source-matched Full − LDA",
             "Difference of component contrasts", "Bias only − frozen", "Target only − frozen"]
    frame = summary.query("window == 'cue_0_5' and condition == 'historical' and cohort == 'primary12'")
    frame = frame.set_index("contrast").loc[ids].reset_index()
    dot = participants.query("window == 'cue_0_5' and condition == 'historical' and cohort == 'final_test'")
    dot = dot[dot["contrast"].isin(ids)].copy()
    fig, ax = plt.subplots(figsize=(7.4, 4.0), layout="constrained")
    y = np.arange(len(ids))
    for i, contrast in enumerate(ids):
        values = dot[dot["contrast"] == contrast].sort_values("subject")
        ax.scatter(100 * values["difference"], i + np.linspace(-.10, .10, len(values)) + .17,
                   s=10, alpha=.55, c=GRAY, lw=0, label="Participant" if i == 0 else None)
    forest(ax, frame, y - .13, color=BLUE, label="Mean and 95% interval")
    format_axis(ax)
    ax.set_yticks(y, names)
    ax.invert_yaxis()
    ax.legend(loc="lower right", frameon=False, fontsize=8)
    save(fig, destination, "Fig1")
    plt.close(fig)
    frame.to_csv(destination / "Fig1_Intervals.csv", index=False)
    dot.to_csv(destination / "Fig1_Participants.csv", index=False)


def robustness_figure(summary: pd.DataFrame, destination: Path) -> None:
    order = [
        ("cue_0_5", "historical", "Original 0–5 s"),
        ("cue_0_5", "query_qc", "Query QC"),
        ("cue_0_5", "historical_on_full_qc_cells", "Original fits on full-QC queries"),
        ("cue_0_5", "full_qc", "Fit and query QC"),
        ("cue_0_5", "full_qc_support_at_least_five", "Fit and query QC, ≥5/class"),
        ("post_cue_2_4", "historical", "Post-cue 2–4 s"),
        ("cue_0_5", "verified_early_task", "0–5 s, verified timing subset"),
        ("post_cue_2_4", "verified_early_task", "2–4 s, same timing subset"),
    ]
    fig, ax = plt.subplots(figsize=(7.4, 4.35), layout="constrained")
    markers = ("full_minus_frozen", "full_minus_lda")
    source = []
    labels = []
    for i, (window, condition, label) in enumerate(order):
        base = summary[(summary["window"] == window) & (summary["condition"] == condition)
                       & summary["cohort"].eq("primary12")]
        a, b = (base[base["contrast"] == key] for key in markers)
        labels.append(f"{label} ({int(a.iloc[0].participants)}/{int(a.iloc[0].sessions)})")
        forest(ax, a, np.array([i - .13]), color=BLUE, label="Full − frozen" if i == 0 else None)
        forest(ax, b, np.array([i + .13]), color=TEAL, label="Full − LDA only" if i == 0 else None)
        source.append(pd.concat([a, b]).assign(display_label=label))
    ax.set_yticks(range(len(order)), labels)
    ax.invert_yaxis()
    format_axis(ax)
    ax.legend(loc="upper right", frameon=False, fontsize=8)
    save(fig, destination, "Fig2")
    plt.close(fig)
    pd.concat(source).to_csv(destination / "Fig2_Source.csv", index=False)


def unit_patterns(arr: np.ndarray) -> np.ndarray:
    return arr / np.linalg.norm(arr, axis=1, keepdims=True)


def align(ref: np.ndarray, arr: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    a, b = ref - ref.mean(axis=1, keepdims=True), arr - arr.mean(axis=1, keepdims=True)
    spatial = unit_patterns(a) @ unit_patterns(b).T
    rows, cols = linear_sum_assignment(-abs(spatial))
    if not np.array_equal(rows, np.arange(len(ref))):
        raise ValueError("Unexpected assignment order")
    signed = spatial[rows, cols]
    factors = np.where(signed < 0, -1, 1)
    return arr[cols] * factors[:, None], cols, signed


def scalp_panel(values: dict, info, rows: list[str], names: list[str]):
    fig, axs = plt.subplots(len(rows), 4, figsize=(7.25, 1.36 * len(rows)), layout="constrained")
    for i, k in enumerate(rows):
        for c, row in enumerate(unit_patterns(values[k])):
            a = axs[i, c]
            image, _ = mne.viz.plot_topomap(row, info, axes=a, show=False, sensors=True, contours=0, res=128,
                                            cmap="RdBu_r", vlim=(-.62, .62), outlines="head", extrapolate="head")
            if not i:
                a.set_title(f"CSP {c + 1}", fontsize=9)
            if not c:
                a.text(-.14, .5, names[i], transform=a.transAxes, ha="right", va="center", fontsize=8)
    fig.colorbar(image, ax=axs, shrink=.62, label="Unit-norm pattern", ticks=[-.6, 0, .6])
    return fig


def pattern_figures(results: Path, destination: Path) -> None:
    source, roi = [], []
    previous_info = None
    with PdfPages(destination / "All_Participant_Patterns.pdf") as pdf:
        for subject in sorted(results.glob("sub-*"), key=lambda p: int(p.name[4:])):
            with np.load(subject / "csp_topographies.npz") as z:
                files = {k: z[k] for k in z.files}
            channels = files.pop("channels").tolist()
            if previous_info is None:
                previous_info = mne.create_info(channels, 128, ch_types="eeg")
                previous_info.set_montage(mne.channels.make_standard_montage("standard_1020"))
            frontal = [channels.index(name) for name in ("F7", "F3", "Fz", "F4", "F8")]
            sensorimotor = [channels.index(name) for name in ("C3", "Cz", "C4")]
            ref = files["ses-0_patterns"]
            by_session = {}
            for session in sorted({name.split("_")[0] for name in files}):
                data, cols, corr = align(ref, files[session + "_patterns"])
                by_session[session] = data
                signs = np.where(corr < 0, -1, 1)
                filters = files[session + "_filters"][cols] * signs[:, None]
                normalized = unit_patterns(data)
                for c, row in enumerate(normalized):
                    roi.append({"subject": subject.name, "session": session, "component": c + 1,
                                "frontal_pattern_energy_share": float(np.sum(row[frontal]**2)),
                                "central_pattern_energy_share": float(np.sum(row[sensorimotor]**2)),
                                "absolute_source_spatial_r": float(abs(corr[c]))})
                    for index, channel in enumerate(channels):
                        source.append({"subject": subject.name, "session": session, "matched_component": c + 1,
                                       "fitted_component": int(cols[c]) + 1, "electrode": channel,
                                       "pattern_weight": data[c, index], "unit_norm_pattern": row[index],
                                       "filter_weight": filters[c, index]})
            order = sorted(by_session)
            individual = scalp_panel(by_session, previous_info, order, order)
            individual.suptitle(subject.name)
            pdf.savefig(individual)
            plt.close(individual)
            if subject.name == "sub-2":
                fig = scalp_panel(by_session, previous_info, ["ses-0", "ses-3"], ["Source", "Refit"])
                save(fig, destination, "Fig3")
                plt.close(fig)
    pd.DataFrame(source).to_csv(destination / "Fig3_All_Patterns.csv", index=False)
    pd.DataFrame(roi).to_csv(destination / "Fig3_Regional_Summaries.csv", index=False)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("statistics", "results", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--arial-font", type=Path, help="Arial regular TTF for the submission figures")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    family = "Liberation Sans"
    if args.arial_font:
        family = FontProperties(fname=args.arial_font).get_name()
        if family != "Arial":
            parser.error("--arial-font must contain the Arial font")
        fontManager.addfont(args.arial_font)
    plt.rcParams.update({"font.family": family, "font.size": 9, "svg.fonttype": "none",
                         "pdf.fonttype": 42, "axes.labelsize": 9, "xtick.labelsize": 8,
                         "ytick.labelsize": 8})
    mne.set_log_level("ERROR")
    summary = pd.read_csv(args.statistics / "contrast_summary.csv")
    people = pd.read_csv(args.statistics / "participant_contrasts.csv")
    matched_figure(summary, people, args.output)
    robustness_figure(summary, args.output)
    pattern_figures(args.results, args.output)


if __name__ == "__main__":
    main()
