% Limited-label recalibration improves longitudinal motor-imagery EEG task decoding

**Short title** Limited-label cross-session EEG recalibration

Ziyuan Zhu^1\*^

^1^ College of Artificial Intelligence Medicine, Chongqing Medical University, Chongqing, China

\* Corresponding author\
Email: zzy2630816871@gmail.com (ZZ)

ORCID: 0009-0005-1153-4926

# Abstract

A short labeled run can update a motor-imagery EEG decoder, but adding current-session labels also increases the training sample. This study separated those contributions in longitudinal task decoding. The Kumar2024 dataset contains 18 participants and six sessions. The original primary endpoint compared full common spatial pattern and linear discriminant analysis (CSP/LDA) refitting with frozen decoding in 12 participants. New controls supplied the same number and class composition of labels from a reserved source run. Full refitting improved balanced accuracy by 7.42 percentage points (95% participant-bootstrap interval, 2.49 to 12.48) over freezing and by 5.23 points (1.38 to 9.69) over matched-count source refitting. Full refitting exceeded LDA-only updating by 5.47 points (2.17 to 8.91) in the primary cohort, while the mean difference in six development participants was −1.15 points (−4.94 to 2.45). The historical exploratory Holm-adjusted P value for the primary contrast was 0.0586. With the original amplitude rule applied to fitting and evaluation, the full-versus-frozen difference was 10.78 points (3.64 to 17.88) in 45 evaluable sessions. A 2–4 s post-cue window gave 9.25 points (5.30 to 13.11) on the original trial identities. Current-session labels improved recalibration beyond the increase in training count. The incremental benefit of spatial refitting depended on fitting conditions and cohort.

# Introduction

The practical cost of using a motor-imagery brain–computer interface (BCI) includes the labeled examples needed to restore decoding between visits. A decoder can update its decision boundary while preserving the spatial representation, or it can relearn both components. Both changes may improve cross-session classification. Extra training examples can also reduce estimation error even when those examples come from the earlier session. A comparison of an updated decoder with a frozen decoder therefore combines current-session information, sample count and parameter changes [1–3].

Common spatial patterns (CSP) and linear discriminant analysis (LDA) make these components explicit. CSP estimates class covariance structure in scalp EEG, and LDA combines the resulting log-power features into a score. When the same data are available to both models, a full-versus-LDA-only comparison estimates the increment associated with updating the fitted spatial representation. A source-only training extension supplies a separate control for the amount and class composition of added data. Prior adaptive spatial filtering and co-adaptive BCI studies motivate these comparisons. Continual updating with feedback addresses a distinct question about retained information and the behavior of a running decoder across visits [2–5].

This analysis estimates how much recalibration with one current-session run improves longitudinal task decoding. It evaluates the original frozen, LDA-only and full-refit arms, then compares current-session labels with an equal-count source extension. The study also tests whether the gains persist after applying amplitude quality control to fitting and evaluation and after excluding the visual cue period.

# Materials and methods

## Data source and ethics

This secondary analysis used the public Kumar2024 dataset distributed by the NeuroElectroMagnetic Data Archive (NEMAR) as nm000177 version 1.0.5. The original acquisition study used 22 scalp EEG channels at 512 Hz, with CPz as the reference, and recorded three electrooculography (EOG) channels. The derivative for the primary analysis contains the 22 EEG channels. The University of Texas at Austin approved the original experiment (2020-03-0073), and the original investigators obtained written informed consent. This analysis uses coded public records. Article 32(1) of China’s 2023 Measures for Ethical Review of Life Science and Medical Research Involving Human Participants provides the basis for exemption of this secondary analysis from additional review [5–7].

## Acquisition groups and session clocks

Eighteen participants completed one offline calibration session and five online sessions. The original study assigned nine participants to Generic Recentering (GR), an unsupervised alignment protocol, and nine to Personally Assisted Recentering (PAR), which also used supervised decoder recalibration. The online bar task presented continuous visual feedback, and the original study also included a car-racing task. The present analysis uses the released left- and right-hand bar-task EEG. Group labels were matched through the original General Data Format (GDF) files and exact 512 Hz cue identities. NEMAR sub-1 through sub-9 map to GR original identifiers 01–09, and sub-10 through sub-18 map to PAR identifiers 11–19. The verified offline records established group membership for the three participants with incomplete online phase mapping. The median interval between successive first-run timestamps in the derivative was 1.00 day (interquartile range, 0.98–1.03; range, 0.77–2.98; 90 intervals) [5,6].

## Chronological trial partition

The derivative contains 20 runs per participant, with four runs in session 0, four in session 1 and three in each remaining session. Each run has 20 registered cue events. A five-second full window was available for 7,156 of 7,200 events. The 44 incomplete windows retained their recorded identities and were ineligible for modeling. In session 0, runs 0–1 supplied 40 source training labels and run 3 remained an independent source query. Run 2 was reserved in the original CSP/LDA analysis and supplied 20 labels to the new source-extension arms. For each later session, run 0 provided the support and all later runs provided query data. The 12 primary participants contributed 2,625 target query trials, with 59–60 per person in session 1 and 38–40 in each later session. Each online visit supplied 19 or 20 support labels. S1 Text lists the counts by session. The internal protocol fixed a single CSP/LDA configuration before either cohort's performance runs. The six development participants supplied data for pipeline verification and later exploratory reliability probes with that configuration (S2 Text).

## Preprocessing, amplitude QC and task phase

Each five-second epoch began at the published cue event. Preprocessing applied a common average across the 22 EEG channels, an 8–30 Hz fourth-order zero-phase Butterworth filter, and polyphase resampling to 128 Hz. Operations were confined to each epoch. The amplitude quality control (QC) rule flagged windows whose maximum raw peak-to-peak range across channels exceeded 250 µV. The original analysis retained all complete windows. Its query-QC sensitivity kept the fits fixed and excluded flagged query observations. The complete-QC revision applied the same rule to source training, source extensions, target support and evaluation. Coverage by class, role, session and participant is supplied with the predictions. Models required at least two trials of each class in fitted pools and any required extension. Balanced accuracy required both query classes. A sensitivity restricted support to at least five per class. Original fits were also evaluated on the same retained queries and evaluable sessions as the complete-QC comparison.

The original paradigm presented a visual cue for approximately 1.5 s. The revision analyzed a fixed 2–4 s interval from the released cue anchor on the same trial identities with independent preprocessing. This avoids the cue under the documented schedule and samples the earlier online feedback interval. The actual task start and end could be checked for 6,220 of 7,200 events against original GDF event codes. Matching the two windows on this traceable subset tested sensitivity to the timing coverage. A separate saved analysis used two seconds from each verified task-start marker and was independently replayed. Visible feedback could contribute within either post-cue interval [5,6].

Because online task durations varied, a further sensitivity used the first second from each verified task-start marker. A recorded task duration of at least two seconds placed that window within the task's first half. The one-second and 0–5 s fits had identical trial identities in each role. We repeated both fits with the fixed amplitude rule applied to all roles. S1 Text gives the eligibility counts and matched comparisons.

## Decoder and matched-count control

All CSP/LDA arms used four CSP components, Ledoit–Wolf covariance regularization, unnormalized covariance traces, log-average-power features, and least-squares LDA with automatic shrinkage. Frozen fitted both components on the 40 source labels. LDA-only kept the source CSP and refitted LDA with source plus current support. Full used the same fitting identities as LDA-only to refit both components. Bias-only kept both transformations and the LDA direction fixed, subtracting the midpoint of the two class-mean support scores from the decision function. Target-only fitted both components using the current support. Previous target labels were held outside these comparisons so that all updating methods addressed a single fixed current-session calibration budget [3,8].

The source-extension Full and LDA-only arms added session-0 run 2 to the same source training labels, with the same rules for component updates. Strict controls matched added class counts by taking the earliest eligible run-2 trials in each class, including 59-label comparisons when the target support contained 19 observations. In complete QC, each matched arm used the same per-class minimum available from the respective extension pools. The original full-support fits were retained separately. Session-0 run 3 and every target query were held out from fitting, tuning and selection. Fitting identities, class counts, model failures, and true and predicted query labels are available in S1 Data.

## Activation patterns and measured EOG

We extracted CSP activation patterns and spatial filters from each fitted source and target model. For each person, the four target components were assigned to the four source components by maximum total absolute spatial correlation. Signs were aligned to the source patterns, and the displayed patterns have unit norm. We summarized squared pattern weight over F7, F3, Fz, F4 and F8, and separately over C3, Cz and C4. We also calculated each region's share of squared filter coefficients across the 22 EEG channels and averaged the shares within participant [9].

The EOG sensitivity used the first two primary-cohort identifiers per acquisition group with complete original mapping. Original GDF channels sens1–sens3 contained the three recorded ocular inputs. Matching cue samples, 512 Hz clocks and scalp signals verified the GDF-to-derivative pairing. A fixed ridge regression estimated linear EOG-related EEG using the class-blind intertrial windows of the two source training runs. The fitted regression was applied without target fitting. The fit, its within-window time-shift control and its held-out intertrial prediction are documented in S1 Text. Evaluation reused the exact cue-anchored queries for the three original decoder arms.

## Statistical inference

Balanced accuracy (BA) is the mean of left- and right-class recall. We averaged defined session scores equally within each participant and paired participants between methods. The original primary endpoint was Full minus Frozen in the original 12-person primary cohort. The contemporaneous internal specification designated the other component comparisons as descriptive secondary analyses. The 95% intervals use the archived 10,000-draw participant bootstrap. The four historical sign-flip contrasts and their Holm adjustment were retrospective. The matched-count comparison of current-session and source labels, the complete-QC analyses, and the other revision contrasts were specified during peer review and are reported as sensitivity or descriptive estimates.

The ratio of the two mean increments, (Full − LDA-only)/(Full − Frozen), uses paired participant resampling of numerator and denominator. We recorded near-zero or nonpositive denominators. Acquisition-group and development means are descriptive. An all-18 mixed-effects analysis of session-wise paired BA differences included a participant random intercept and fixed session, group and development-cohort effects. It retains the dependence between sessions from one participant. The all-participant estimates include the development cohort.

Chance BA references kept predicted and true class counts fixed and permuted labels within query runs. Session thresholds are the 95th percentiles of their conditional distributions. Participant-level reference distributions average five session scores, and their P values were adjusted across 18 participants within each method. We related target update gain to the separately held-out source-query BA using Spearman correlation and permutation across people. Rank calculations used exact recall fractions to retain ties. The exploratory support-half orientation analysis used the fixed development runs and a within-class random split reference (S1 Text).

## Generative AI use

OpenAI Codex assisted with code revision, calculations and experimental execution, verification of results, organization of supporting materials, and revision of the manuscript text. OpenAI ChatGPT assisted with checking and correcting the language during manuscript preparation.

Independent replay checked the code and numerical results (S2 Text), and edited passages were checked against the results and cited sources.

# Results

## The original endpoint and matched-count comparison

All 12,150 historical CSP/LDA predictions in the replayed target queries and frozen source queries matched the saved predictions. In the primary cohort, Full reached 65.36% BA, compared with 57.94% for Frozen and 59.89% for LDA-only. The 7.42-point Full–Frozen difference had a 95% interval of 2.49 to 12.48. Full–LDA-only was 5.47 points (2.17 to 8.91). The historical exact sign-flip P values were 0.0195 and 0.0103. In the four-contrast historical exploratory Holm family, the corresponding adjusted P values were 0.0586 and 0.0410. These tests use the same participants as the original contrasts.

At matched total and classwise training counts, Full with current-session labels exceeded Full with an added source run by 5.23 points (1.38 to 9.69). For LDA-only, the corresponding difference was 1.36 points (−0.89 to 3.97). The Full–LDA difference was 5.47 points with target labels and 1.60 points (−0.87 to 4.17) with matched source labels. Their difference was 3.87 points (1.55 to 6.49). Using all 60 source labels, the Full–Frozen difference was 2.16 points (−1.22 to 5.83), and the LDA-only–Frozen difference was 0.55 points (−0.96 to 2.23). Bias-only averaged 2.24 points (−0.28 to 5.00) above Frozen. Target-only averaged 9.95 points (3.83 to 15.75) above Frozen, and Full minus Target-only was −2.53 points (−5.60 to 0.96). Fig 1 shows the participant estimates.

**Fig 1. Recalibration contrasts with matched source and target label counts.** Each point represents one participant mean across target sessions. Horizontal intervals are 95% participant-bootstrap intervals. Full–Frozen is the original primary contrast. The other estimates address component updates, label origin and the additional simple controls.

## Complete quality control and post-cue windows

Of 7,156 complete trials, 1,512 (21.1%) exceeded the amplitude flag. The affected counts were 76 of 720 source training, 36 of 360 source validation, 36 of 360 source query, 478 of 1,786 target support and 886 of 3,930 target query trials. Full-QC fitting and evaluation yielded 45 paired primary-cohort sessions from 10 people. Full–Frozen was 10.78 points (3.64 to 17.88), compared with 7.10 (1.16 to 13.79) when the original fits were evaluated on these same cells and query identities. Full–LDA-only was 2.43 points (−0.50 to 5.56) with full QC and 4.74 (0.74 to 9.71) with original fits on the same cells. Requiring five clean support labels per class yielded 38 sessions and a Full–Frozen difference of 8.92 points (1.58 to 16.74). The corresponding Full–LDA-only difference was 1.83 points (−1.30 to 5.47).

The 2–4 s window gave a 9.25-point Full–Frozen difference (5.30 to 13.11) and a 4.54-point Full–LDA-only difference (2.34 to 6.80), using the original complete trial identities. In the 42 paired primary-cohort sessions with verified early task timing, Full–Frozen was 3.64 points (−3.30 to 10.92) for 0–5 s and 3.11 points (−0.50 to 7.17) for 2–4 s. Full–LDA-only was 0.52 points (−4.59 to 5.67) and 1.69 points (−0.97 to 4.80), respectively. In the separately replayed task-start analysis, the paired change in Full–Frozen gain was 1.15 points (−5.55 to 7.22) across nine primary participants with evaluable data. The trial and session coverage differed across the analyses. Fig 2 gives the complete-case and matched-denominator results.

**Fig 2. Quality-control and task-phase sensitivities.** Reference estimates retain all complete 0–5 s epochs. Query QC holds fitting fixed. Complete QC applies the fixed amplitude rule to fitting and evaluation. The timing-subset rows restrict the two windows to common trial identities. Numbers in parentheses give participants and evaluable sessions. Error bars are 95% participant-bootstrap intervals.

In the first task second, Full–Frozen was 6.24 points (2.77 to 9.69) and Full–LDA-only was 3.05 points (0.22 to 5.62) in 43 evaluable sessions from 10 primary participants. With full amplitude QC, the estimates were 5.39 points (1.44 to 9.72) and 3.57 points (0.10 to 6.87) across 29 sessions from eight primary participants. The paired changes in gain relative to the 0–5 s fits on identical trials had intervals spanning zero (S1 Text).

## CSP patterns and measured ocular sensitivity

Fig 3 shows source and refitted patterns for the fixed example, sub-2 in session 3. Across all 18 people, the median frontal share of unit-norm pattern energy was 20.0% in the source and 19.8% in the refits. The corresponding C3/Cz/C4 shares were 8.8% and 11.9%. The median absolute source-to-target pattern correlation after assignment was 0.70. S1 Fig and the numerical supporting data give the maps for all participants.

**Fig 3. Matched activation patterns from one prespecified participant.** The source patterns (session 0) and refitted patterns (session 3) are from primary participant sub-2. Four target patterns were matched and sign aligned to the four source patterns. Each map uses unit-norm scalp weights and a shared signed scale.

For filter coefficients, the mean frontal share increased by 1.70 points (−0.10 to 3.38) from the source to the refits. The C3/Cz/C4 share increased by 0.43 points (−1.97 to 2.62). The four-person EOG sensitivity produced mean Full–Frozen differences of 15.97, 15.32 and 15.67 points for the raw, ocular-adjusted and time-shift-adjusted arms, respectively. Held-out EOG prediction of scalp EEG was small and varied between sessions (R² range, −0.025 to 0.014). The EOG comparison describes the measured linear component in these recordings.

## Acquisition groups, development cohort and chance

In the primary cohort, Full–Frozen was 7.84 points (0.72 to 14.95) in GR and 7.01 (0.54 to 14.04) in PAR. Full–LDA-only was 5.71 points (1.06 to 10.28) in GR and 5.23 (0.97 to 10.49) in PAR. The matched-count Full target–source differences were 7.26 points (1.14 to 14.39) and 3.20 (−0.99 to 7.93). Each primary subgroup contained six participants. The development-cohort Full–LDA-only difference was −1.15 points (−4.94 to 2.45), and Full–Frozen was 3.25 points (−0.90 to 7.14). The descriptive all-18 mixed-effects estimates were 6.03 points (2.11 to 9.95) for Full–Frozen and 3.26 (0.47 to 6.06) for Full–LDA-only. The matched-count Full target–source estimate was 4.12 points (0.98 to 7.26). The 73.7% ratio of mean increments had a paired percentile interval of 46.5% to 127.5%; 11 of 10,000 bootstrap denominators were nonpositive.

Among the 60 primary-cohort target sessions, 21 Frozen, 25 LDA-only and 32 Full scores exceeded their respective conditional 95th percentiles. Seven Frozen, seven LDA-only and ten Full primary participants passed the within-method Holm-adjusted chance reference. In all 18 participants, those counts were 11, 11 and 15, respectively. The Spearman correlation between source-query BA and Full–Frozen target gain was −0.36 in the primary cohort (permutation P = 0.25) and −0.24 across all 18 participants (P = 0.35). The nine reversals among 30 development support sessions were within the random-half reference range of 5 to 12 (S1 Text).

# Discussion

With the original 40 source labels held fixed, one short run of current-session labels improved Full refitting more than the same number and class composition of labels from the preceding source session. That matched-count difference isolates a practical advantage of collecting current-session labels under the evaluated design. Four-component CSP/LDA refitting is an established operation. The contribution is the comparison between the origin of added labels and the component being updated, on identical held-out queries. The simple Target-only arm also improved decoding. Its favorable mean relative to Full suggests that mixing source trials into the fit is a design choice that can matter when the current support is informative.

Full improved over freezing with complete amplitude QC and in the post-cue window. The historical Holm-adjusted P value for Full–Frozen was 0.0586 in a retrospective analysis of the same participants as the original bootstrap estimate. The component contrast was smaller after QC of the fitting data, and the timing-verified 2–4 s comparison had wider intervals spanning zero. The development cohort also showed an opposite mean direction for the component contrast. Current-session observations improved the tested recalibration, and the benefit of re-estimating spatial filters varied with the observations and analysis conditions. The 73.7% arithmetic ratio summarizes one sequential comparison. Its interval and dependence on the order of component updates favor describing the component differences in percentage points.

Kumar2024 was designed to study BCI skill acquisition under online feedback. The observed cross-session differences can reflect user strategies, learning, sensor conditions and adaptation in the original acquisition. The first-second check removes the cue presentation and later part of each eligible task from the analysis window. Its estimates apply to trials with verified timing and at least two seconds of recorded task. Early visual feedback remains in the online window. The ocular sensitivity removed a measured linear component under a fixed source calibration. Its modest held-out prediction and small scope constrain physiological interpretation. The activation maps and filter shares describe sensor-level properties of the fitted spatial transformations.

The source-extension controls address a fixed, short calibration budget within one session. Supervised co-adaptation and continual updates can use information across visits and change the signals generated during online use. They offer complementary opportunities to study learning and cumulative adaptation. The present retrospective evaluation estimates task-label decoding on later, separated trials from the same recordings. The acquisition groups and development comparison illustrate why a deployment study should test recalibration across acquisition contexts [2,3,5].

# Conclusions

In this longitudinal EEG dataset, full refitting improved task decoding with short labeled support and retained an advantage over a same-count source extension. Full-versus-frozen gains persisted under the specified amplitude and post-cue sensitivities. Reporting the two component comparisons, their matched-count controls and their variation across cohorts gives a direct basis for choosing how to spend a short calibration run.

# Data availability

The original EEG dataset is available from NEMAR (Kumar2024, nm000177 version 1.0.5, doi:10.82901/nemar.nm000177.v1.0.5, CC BY 4.0). Analysis code, trial-level predictions, fitted-pattern tables, statistical outputs and reproduction instructions are available in the public GitHub repository few-shot-mi-eeg at [plos-52050-final-20261206](https://github.com/jackzhu119/few-shot-mi-eeg/tree/plos-52050-final-20261206). S1 Data provides the revision tables and code.

# Competing interests and author contributions

The author declares no competing interests. Ziyuan Zhu performed conceptualization, methodology, software, formal analysis, validation, visualization, and writing.

# Acknowledgments

The author thanks the Kumar2024 study team for making the recordings available through NEMAR.

# References

1. Lotte F, Bougrain L, Cichocki A, Clerc M, Congedo M, Rakotomamonjy A, et al. A review of classification algorithms for EEG-based brain–computer interfaces: a 10 year update. J Neural Eng. 2018;15:031005. doi:10.1088/1741-2552/aab2f2.

2. Wimpff M, Aristimunha B, Chevallier S, Yang B. Fine-tuning strategies for continual online EEG motor imagery decoding: insights from a large-scale longitudinal study. Proc IEEE Eng Med Biol Soc. 2025:1–7. doi:10.1109/EMBC58623.2025.11253543.

3. Vidaurre C, Kawanabe M, von Bünau P, Blankertz B, Müller KR. Toward unsupervised adaptation of LDA for brain–computer interfaces. IEEE Trans Biomed Eng. 2011;58:587–597. doi:10.1109/TBME.2010.2093133.

4. Song X, Yoon SC. Improving brain–computer interface classification using adaptive common spatial patterns. Comput Biol Med. 2015;61:150–160. doi:10.1016/j.compbiomed.2015.03.023.

5. Kumar S, Alawieh H, Racz FS, Fakhreddine R, Millán JDR. Transfer learning promotes acquisition of individual BCI skills. PNAS Nexus. 2024;3:pgae076. doi:10.1093/pnasnexus/pgae076. Correction doi:10.1093/pnasnexus/pgae137.

6. Kumar S, Alawieh H, Racz FS, Fakhreddine R, Millán JDR. Multi-session longitudinal motor imagery EEG dataset (Kumar et al. 2024). NeuroElectroMagnetic Data Archive. Version 1.0.5. doi:10.82901/nemar.nm000177.v1.0.5.

7. National Health Commission of the People’s Republic of China and co-issuing departments. Measures for Ethical Review of Life Science and Medical Research Involving Human Participants. 2023. Guo Wei Ke Jiao Fa [2023] No. 4. Article 32(1). https://www.gov.cn/zhengce/zhengceku/2023-02/28/content_5743658.htm.

8. Ledoit O, Wolf M. A well-conditioned estimator for large-dimensional covariance matrices. J Multivar Anal. 2004;88:365–411. doi:10.1016/S0047-259X(03)00096-4.

9. Haufe S, Meinecke F, Görgen K, Dähne S, Haynes JD, Blankertz B, et al. On the interpretation of weight vectors of linear models in multivariate neuroimaging. Neuroimage. 2014;87:96–110. doi:10.1016/j.neuroimage.2013.10.067.

# Supporting information

**S1 Text. Supplementary methods and results.** Detailed matching and coverage, additional statistical outputs, orientation reference, ocular sensitivity, and historical EEGNet.

**S2 Text. Reproducibility.** Data provenance, recorded analysis chronology, software environment, and replay instructions.

**S1 Data. Revision dataset and code.** Trial-level predictions, fitting identities, participant and session results, and numerical sources for the figures.

**S1 Fig. Individual activation patterns.** Source and visit-wise refit patterns for all 18 participants.
