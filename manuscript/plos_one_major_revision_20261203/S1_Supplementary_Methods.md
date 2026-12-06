% S1 Text. Supplementary methods and results

PONE-D-26-52050

# Counts, model eligibility and matching

The frozen protocol assigns each trial identity to one participant, session, run and role. The original support takes only complete windows from the chronologically first target run. Models can fail when a quality or timing restriction removes a class or leaves fewer than two trials per required class. The fit audit retains missing-query-class, insufficient-class-count and numerical failure reasons separately. Failed cells contribute no performance value. Each defined comparison pairs predictions on the same query identities and averages the defined differences within participants before aggregating across participants.

Source-only controls use the otherwise unused session-0 run 2. One version adds that entire run, and the other selects the earliest class-matched extension of 19 or 20 original labels. Matching after quality control preserves the smaller shared per-class extension for source and target. This controlled comparison supplements the original full-support arms. The fixed 250 µV cutoff is computed in the original five-second native EEG before common averaging. The same flag controls trial inclusion in all complete-QC roles. Tables in S1 Data report class-specific counts and all tested eligibility conditions, including the original models on matched complete-QC query identities.

The original four post-hoc sign-flip tests remained a separate historical family. Full–Frozen, Full–LDA-only, and LDA-only–Frozen use the 12 original primary participants. The fourth test uses the ten primary participants with both classes in each of the five unflagged target-query sessions. Exact unadjusted P values were 0.01953125, 0.01025391, 0.26123047, and 0.07617188. The corresponding Holm-adjusted values were 0.05859375, 0.04101563, 0.26123047, and 0.15234375. The revision reports participant intervals for its additional comparisons.

These are the run counts and complete original query trials for the 12 primary participants. The source query is session 0, run 3. Sessions 1–5 use all runs after the support run for their queries.

| Session | Acquisition | Runs per person | Query trials per person | Primary query trials |
|---|---|---:|---:|---:|
| 0 | Offline | 4 | 20 | 240 |
| 1 | Online | 4 | 59–60 | 719 |
| 2 | Online | 3 | 39–40 | 479 |
| 3 | Online | 3 | 39–40 | 477 |
| 4 | Online | 3 | 39–40 | 478 |
| 5 | Online | 3 | 38–40 | 472 |

The all-participant models converged with warnings that the likelihood maximum may lie near the boundary of the random-intercept variance. S1 Data gives the fitted variances and accompanying participant-bootstrap estimates.

# Verified task-start window

The GDF audit matched 6,220 of 7,200 trial identities to the original cue and task markers. The other 980 phase rows remain in the ledger. The matched fixed 2–4 s analysis includes a trial only when the original records place its start and end inside the task phase. It uses the same retained trial universe for the 0–5 s reference. For the separate 2026 task-start analysis, the two-second window begins at the original task-start code and lies before the verified task end. The exact arithmetic of 11,460 saved predictions reproduced all 444 defined scores out of 540 planned cells. The other 96 cells retain their defined source and eligibility reasons. In the conditional primary cohort of nine, Full–Frozen was 2.06 points (−3.73 to 8.17) in the matched cue window and 3.21 (0.08 to 6.56) with task-start alignment. The paired difference between the gains was 1.15 points (−5.55 to 7.22). The primary metadata-complete subset of eight is available in the phase tables.

# First-half task window

The first-second check used the original 512 Hz task-start code and required the task end to be at least 1,024 samples later. The extracted 512 samples therefore ended by the midpoint of the verified task. Of the 7,200 events, 4,307 met these timing and original window criteria, 1,882 had a verified task shorter than two seconds, 967 lacked timing among the complete windows, and 44 lacked a complete original window. Timing and duration can affect which trials enter this sensitivity. In the online sessions the first second can include visual feedback.

Common average referencing, 8–30 Hz filtering and resampling used samples inside the one-second window. Both time windows used the same source-training, current support and query trial IDs in each cell. Each of the three decoders used its original fit rule, including the minimum of two examples per class for each required fitting pool and both query classes. The amplitude analysis removed trials whose original five-second waveforms exceeded the 250 µV flag in any role. We averaged defined session contrasts within participant and resampled participants 10,000 times for each interval. The archive contains the coverage and fit-status ledger, all 18,840 predictions and participant results for the original primary, development and combined cohorts. Independent recomputation from integer confusion counts verified all 36 group contrasts.

The table gives balanced-accuracy differences in percentage points for the original primary cohort. The change is the paired difference between the two window-specific contrasts.

| Timing and amplitude rule | Contrast | People / sessions | 0–5 s (95% interval) | First second (95% interval) | Change (95% interval) |
|---|---|---:|---:|---:|---:|
| First half | Full–Frozen | 10 / 43 | 3.12 (−2.88 to 9.31) | 6.24 (2.77 to 9.69) | 3.12 (−2.78 to 8.39) |
| First half | Full–LDA-only | 10 / 43 | 0.65 (−3.77 to 5.33) | 3.05 (0.22 to 5.62) | 2.41 (−1.92 to 6.34) |
| First half with fitting and query QC | Full–Frozen | 8 / 29 | 3.90 (−2.03 to 9.75) | 5.39 (1.44 to 9.72) | 1.50 (−4.59 to 7.17) |
| First half with fitting and query QC | Full–LDA-only | 8 / 29 | −0.21 (−5.25 to 4.75) | 3.57 (0.10 to 6.87) | 3.78 (−1.87 to 8.67) |

# Measured ocular sensitivity and pattern matching

The original GDF release names the three ocular inputs sens1–sens3. The source paper describes recordings from the two canthi and forehead with a mastoid reference. We paired 72 original GDF recordings with the released EDF files for four fixed participants, sub-2, sub-3, sub-11 and sub-12. Matched original event positions and labels identify all 20 cues in each recording. Waveform alignment uses EEG at the same indices in the two files, with allowance for export scaling and quantization. Per-recording correlations and file hashes are available in S1 Data. The analysis standardized the three ocular inputs using the source calibration samples. It estimated linear EEG coefficients from the source runs’ pre-cue intervals [−1.0, −0.125) s, provided the original event ledger placed the full interval after the trial-rest marker. These windows supplied no class labels. The ridge penalty equals 0.01 times the calibration sample count.

The residual analysis subtracts the predicted EEG component from every source, support and query epoch. A paired time-shift comparison rolls all three ocular channels together within each window, then fits and applies the same regression. The offsets are generated from a fixed seed and preserve at least 0.25 s separation. The three baseline arms were refitted and scored separately on raw, ocular-adjusted and time-shift-adjusted EEG. The runner's raw arm reproduced 2,628 independent baseline prediction rows exactly. The held-out R² evaluates the source mapping on pre-cue segments of the target support runs. Ocular regression explained little of the held-out EEG signal in this small diagnostic subset.

The four fitted CSP activation patterns per model are taken from MNE CSP patterns_. The corresponding filters were stored separately. A four-by-four matrix of spatial correlations aligned target components to each participant’s source components, and the paired signs were set using the correlation sign. Unit-norm patterns use standard 10–20 electrode coordinates for visualization. The source and refitted regional summaries retain all 72 and 360 component patterns, respectively. Those component or session counts are descriptive rather than independent inference units.

For the filter check, the regional share was the sum of squared filter coefficients at the five frontal or three central electrodes divided by the sum over all 22 EEG channels. For each participant, the four source components were averaged and the 20 target components were averaged across five refits. Across 18 people, the frontal share was 13.67% in the source and 15.37% in the refits, a paired change of 1.70 percentage points (95% participant interval, −0.10 to 3.38). The central shares were 21.96% and 22.39%, a change of 0.43 points (−1.97 to 2.62). The individual and component shares were checked against the fitted coefficient arrays and are given in S1 Data. The three-channel EOG sensitivity assesses the measured ocular signal separately.

# Random halves and chance reference

The developmental orientation probe computed frozen LDA scores in each of the 30 target support runs. Within a class, the chronological half contained the first floor(n/2) scores and the remaining scores formed the other half. Each signed contrast is half the difference between right and left mean scores, scaled by the frozen source score standard deviation. Nine runs changed signed orientation between halves. In 10,000 random partitions preserving the exact left and right counts in each half, the mean number of reversals was 8.13 and the 95% reference range was 5–12. The fraction of simulated counts at least nine was 0.406. This conditional distribution describes the reproducibility of the orientation statistic under alternate partitions of the recorded support.

The chance reference conditions on predicted and true class counts for each query run. The number of true right-class positives has a hypergeometric distribution. Convolving across runs gives a conditional session distribution, which is transformed into BA using the observed left and right denominators. The participant reference averages one independent conditional draw per session over the five observed sessions, using 20,000 draws. The adjusted participant table uses one Holm family per decoder. The primary-cohort counts select the original 12 participants from those tables using the same reference distributions and adjustments.

The association analysis relates source-query BA from run 3 to the five-session mean Full–Frozen target gain. We calculated the rank inputs from integer confusion counts, assigning average ranks to identical values, and used 10,000 permutations across participants. Spearman rho was −0.362 (P = 0.250) in the primary cohort and −0.237 (P = 0.352) across all 18 people. S1 Data contains the participant values and permutation results.

# Historical EEGNet reference and model histories

The archived reference trained 54 EEGNet source models, corresponding to 18 participants and three fixed seeds. Each fit used 40 source labels and a separate 20-label source validation run for choosing the epoch. Target query evaluation kept the resulting model frozen. The 12-person primary cohort had source-query BA 52.92% and target BA 51.58% (95% participant interval, 49.08–54.51). These results document the original neural reference under its training and selection budget. The revision's head-to-head claims use the CSP/LDA components and count-matched controls. The original curve, seed and validation tables remain available in the historical supplement and code archive. EEGNet architecture reference doi:10.1088/1741-2552/aace8c.

# Additional reported tables

{{SUPPLEMENT_TABLES}}
