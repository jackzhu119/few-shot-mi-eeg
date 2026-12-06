# PLOS ONE revision analysis

The operative decision for PONE-D-26-52050 is Major Revision, issued December 3, 2026. The deadline in the decision letter is January 31, 2027. The supplied original and the archived email PDF are byte-identical. The original submission lists Ziyuan Zhu as the sole author. The revision preserves his affiliation, ORCID, funding and competing-interest disclosures.

## Results that carry the revision

| Comparison | Mean difference (pp) | 95% participant interval | People / sessions |
|---|---:|---:|---:|
| Historical Full − Frozen | 7.42 | 2.49 to 12.48 | 12 / 60 |
| Matched-count Full target − Full source | 5.23 | 1.38 to 9.69 | 12 / 60 |
| Matched-count LDA target − LDA source | 1.36 | −0.89 to 3.97 | 12 / 60 |
| Spatial component contrast by label origin | 3.87 | 1.55 to 6.49 | 12 / 60 |
| Complete-QC Full − Frozen | 10.78 | 3.64 to 17.88 | 10 / 45 |
| Complete-QC Full − LDA only | 2.43 | −0.50 to 5.56 | 10 / 45 |
| 2–4 s post-cue Full − Frozen, original identities | 9.25 | 5.30 to 13.11 | 12 / 60 |
| 2–4 s post-cue Full − Frozen, timing-verified subset | 3.11 | −0.50 to 7.17 | 10 / 42 |
| Development Full − LDA only | −1.15 | −4.94 to 2.45 | 6 / 30 |
| Target only − Frozen | 9.95 | 3.83 to 15.75 | 12 / 60 |

The strongest review-driven result is the benefit of current-session labels at matched total and classwise training counts. The original Full–Frozen result, complete-QC result and nominal 2–4 s result support the recalibration claim. The spatial component difference attenuates with complete QC in the original window, reverses in the development-cohort mean and has wider uncertainty in the timing-verified 2–4 s subset. Target-only provides a competitive simple control. The measured EOG diagnostic comprises 72 recordings from four people and characterizes the recorded linear component.

## First-half task sensitivity and filter weights

The first task second ended by the midpoint of each trial with verified timing and a task duration of at least two seconds. On the common eligible trials, Full–Frozen in that window was 6.24 points (2.77 to 9.69) and Full–LDA-only was 3.05 (0.22 to 5.62) across 10 primary participants and 43 sessions. With the original amplitude flag enforced in fitting and evaluation, the estimates were 5.39 (1.44 to 9.72) and 3.57 (0.10 to 6.87) across eight participants and 29 sessions. The paired changes from the 0–5 s comparison on identical trials span zero. Early visual feedback can occur during the one-second period. These estimates describe the timing- and duration-eligible subset.

Across 18 participants, the frontal share of squared filter weights changed by 1.70 points (−0.10 to 3.38) and the central share by 0.43 points (−1.97 to 2.62). Independent checks reproduced the shares from the source coefficient arrays, verified the trial identities and labels of 18,840 predictions, and recalculated 36 first-half estimates. S1 Data provides the retained and excluded trials, fit identities and figures.

## Completion and checks

The revision fitted all 18 planned participants within the source and query partitions. The independent check verified 154,945 predicted rows and 5,040 fit-attempt records, including equal query identities within every cell and classwise label matching. It independently recomputed the key BA contrasts with exact integer confusion counts. The historical replay reproduced 12,150 rows. The alternate GDF/EDF ocular runner independently reproduced 2,628 raw-arm rows. The conditional random-half reference covered all 30 development sessions. All 18 participants' source and refit patterns, assignment identities and numerical weights are included.

The derived NEMAR source recovery uses an official tagged Git archive for metadata and the manifest-pinned annex objects for the EEG bytes. Initial HTTP 500 responses from the legacy route were recorded and recovered using the official mirrors and matching original hashes. The previous Cloudflare R2 entries remain part of the historical record. The revision can be reproduced without R2. Raw EEG/GDF is downloaded separately from the licensed source.

The original cohort split, primary endpoint and single CSP/LDA configuration have an internal frozen receipt preceding the formal fit. The reachable public commit bundling that receipt and the results postdates execution. No external registration is claimed. The four original exploratory Holm P values are preserved. The updated mixed-effects fits converge with boundary warnings; the all-participant paired bootstrap is provided alongside their intervals.

Existing label-budget and task-start reports were checked as historical evidence. Current results do not rely on the later neural expansion experiments or on the separate BNCI cohort. The archived external Full–LDA-only estimate was 0.19 points (−1.85 to 2.13), which does not justify a cross-dataset claim. Original EEGNet results appear in the supplement under their actual budget.

The final reporting check used saved confusion counts to preserve exact ties in the source-query and target-gain ranks. Spearman rho was −0.362 (P = 0.250) for the 12 primary participants and −0.237 (P = 0.352) for all 18. It also confirmed that 21 of 60 primary Frozen session scores exceeded their conditional reference and that seven of 12 primary Frozen participants met the existing adjusted reference. Both rank analyses use the verified original trial predictions.

The point-by-point response maps each item in the editor decision and both reviewer reports to the revised document. The report and data are public research materials. The submitted PDF, editor email, reviewer attachment and private editorial correspondence are retained with the author's records.
