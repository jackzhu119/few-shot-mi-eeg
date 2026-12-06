% S2 Text. Reproducibility

PONE-D-26-52050

# Frozen inputs and source recovery

The underlying data are from NEMAR's Kumar2024 resource, nm000177 version 1.0.5, CC BY 4.0.
The data DOI is https://doi.org/10.82901/nemar.nm000177.v1.0.5. The original frozen source-member
selection SHA-256 is 377eb25e0938fde905b023a309b8b7adebd1a4779fd48c3d2a2d6ce22cb16750.
The 2026 revision restored 1,910 objects, including 360 EDF recordings, using the official
release and tagged metadata. The downloaded version manifest SHA-256 is
01c33b99f758da07131be5fa518e6348a0aacfc278d6b5683f83850925e560b4.
Every required object matched the historical official size and checksum. The legacy loader also
rechecked the original numerical signal and trial hashes. The ocular sensitivity retrieved 72
frozen GDF objects. Raw files are obtained directly from the original repository.

# Original analysis chronology

The saved internal freeze receipt records 13 October 2026, 15:08:38 UTC, before source preparation or
performance computation, with configuration SHA-256
f1b2d0fa870493cc2aaab906fe6d8b1227e45b2a270e06700e3ca137fbfe9c89. The checked source/split
preparation receipt ends at 15:12:58 UTC. The first formal CPU run is identified by
cpu_run01_20261013T151445Z. The preserved public commit 84f2a88 contains the freeze and execution receipts.
Its repository date postdates their execution. The checkpoint cited in the receipt,
9aa580e5800245a1107b060fcdcba9807666ddca, precedes the configuration file in Git.
The time-ordered internal records support the original primary comparison and cohort allocation.
The October 14 development reliability runs cite the same configuration hash as the original CPU
comparison. They used the fixed settings for verification and reliability probes.
The frozen hierarchy specifies other comparisons as descriptive. The complete current-session
matching, QC, timing, chance and mixed-effects analyses were specified in the present revision.

# Execution and independent verification

Trial roles are explicit in the 7,200-row split. The revision audit checked 5,040 fitting attempts,
including classwise matching and exclusion of every query ID from fits. Independent rational-count
calculations verified the designated primary, matched-count and sensitivity contrasts.
All 154,945 revision predictions retained their original participant, session, run and trial
identities. Replayed predictions from the historical three target arms and frozen source query
matched all 12,150 saved rows. All 2,628 raw-arm predictions from the ocular diagnostic matched
the corresponding main-run predictions. The orientation check reproduced nine reversals.
Versions, seed values, source and output checksums, fit attempts, defined cells and elapsed times
are included with the underlying data. The calculation used Python 3.11, NumPy 2.2.6, SciPy
1.15.3, MNE 1.10.2, scikit-learn 1.7.2 and statsmodels 0.14.6 on CPU. The first-half timing
check supplies an additional 18,840 trial predictions and 360 planned participant-session-window
records. Its receipt binds the frozen timing protocol, input and script hashes. An independent
confusion-count calculation verified 36 group contrasts and checked the regional filter shares
against the original coefficient arrays.

The final reporting check recomputed baseline association ranks from exact recall fractions so mathematically
equal scores received the same rank. The source-query and mean target-gain inputs, permutation results,
and the original endpoint estimates are archived together. Language edits were checked against
these archived results and the cited descriptions of the data and acquisition protocol.

# Reproduction

The public GitHub repository is at {{EVIDENCE_LINK}}. The attachment contains the necessary scripts,
original frozen source selection and split, configuration, timing ledger and the existing
signal-audit receipts in their relative repository locations. Commands below can be run from the
checkout or the extracted Code directory with Python 3.11, the listed packages, pandas, matplotlib,
patsy and a fresh State directory. Standard BLAS thread limits keep the workload predictable.

~~~bash
mkdir -p State
export PYTHONPATH=src
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python scripts/stage_kumar_revision_source.py --source State/edf --state State
python scripts/run_kumar_plos_revision.py --source State/edf --output State/results
python scripts/summarize_kumar_plos_revision.py --results State/results --output State/statistics \
    --baseline research_logs/kumar_cross_session_20261012/baselines/cpu_run01_20261013T151445Z/query_predictions.csv \
    --config configs/kumar_plos_one_revision_20261203.json
python scripts/check_kumar_plos_orientation.py --source State/edf --output State/orientation \
    --plan configs/kumar_plos_one_revision_20261203.json
python scripts/stage_kumar_revision_gdf.py --state State
python scripts/run_kumar_plos_ocular_sensitivity.py --state State
python scripts/verify_kumar_plos_revision.py --state State
python scripts/audit_kumar_plos_early_task.py --source State/edf --output State/Audit/EarlyTask \
    --spec manuscript/plos_one_major_revision_20261203/Early_Task_Protocol.md
python scripts/render_kumar_plos_revision_figures.py --results State/results \
    --statistics State/statistics --output State/figures --arial-font /path/to/Arial.ttf
python scripts/audit_kumar_plos_filter_weights.py --source State/figures/Fig3_All_Patterns.csv \
    --output State/Audit/FilterWeights
python scripts/verify_kumar_plos_followup.py --audit State/Audit --baseline-results State/results
~~~

The figure command uses a locally available Arial regular font for the 600 dpi TIFFs. Its numerical
input tables are the same for font choices. S1 Data includes the figure inputs and plotting code. The
rendered figures accompany the manuscript as separate files.

The original frozen controls select no hyperparameters from the source validation or
query trials. In the revision, the previous CSP/LDA validation run is explicitly
repurposed as a training extension for the new source controls, while the source query
remains held out. The recreated legacy model comparison uses the original roles.
The public repository records later experiments as separate historical analyses.
