# PLOS ONE revision analysis specification

The editorial decision issued on December 3, 2026 requests a major revision of PONE-D-26-52050.
The approved October 24 submission PDF matches the manuscript supplied by the author
and the archived email attachment (SHA-256 7a681b199b94fa14aa1556a8a3fc0b0ee81046847b057ef8c55d3df6d529322c).
Revision analyses use the original single-author manuscript and preserve the submitted
analysis as the historical reference. This specification precedes evaluation of the
revision models and records which analyses were added during review.

## Data and frozen comparison

Use the exact originally selected bytes of Kumar2024, NEMAR nm000177 v1.0.5, CC BY 4.0.
The original case list contains 18 people with six sessions and 7,200 trial identities.
The original 7,156 complete cue-anchored windows define eligibility. Preserve incomplete
trial rows. Each participant supplies one independent estimate. Recompute the submitted
primary contrast, Full minus Frozen mean target-session balanced accuracy, using the
12 original primary participants and the saved trial predictions. Verify its 10,000-draw
participant bootstrap and the historically applied Holm family. Report the matched-label
Full minus LDA-only contrast with its documented historical status, the six development
participants separately, and the aggregate 18-person analysis as a revision analysis.
Participant means weight defined target sessions equally, and the cohort mean weights people equally.

## Sample-size and calibration controls

Source training remains session 0 runs 0–1. The previously unused-for-fitting session 0
run 2 supplies the source-only extension for the new controls. Session 0 run 3 stays
held out for source-query performance. The target support stays the first run in the
current target session. Test predictions use the remainder of that session.

Fit four-component CSP with Ledoit–Wolf covariance regularization and automatic-shrinkage
LDA using the historical factory. Retain Frozen, LDA-only and Full. Source-60 Full and
Source-60 LDA update using all valid run 2 trials. In strictly matched controls select
the earliest run 2 additions within each class to match current support count, including
19-trial sessions. When a QC arm has fewer available additions in one source class,
use the smaller same-class count on both sides for the separate matched analysis.
Keep the full-current-support results. Record every training identity. For bias-only,
hold CSP and the LDA direction fixed and subtract the midpoint of the two current support
class mean decision scores. Target-only fits both components on current support.
All methods evaluate the same retained query identities in each eligible cell. Estimate the
two Full and LDA updates relative to their source-matched counterparts, the Full minus LDA
contrasts separately by label origin, and their difference. These estimates are review-driven.

## Quality, timing and spatial patterns

The unchanged amplitude criterion flags a trial when its maximum raw 5 s channel range
exceeds 250 µV. Results cover original fitting/evaluation, query QC, and full QC on all
roles, including prior source validation when it acts as a control. Original-model results
on retained full-QC cells and query IDs provide the denominator control. Require both
classes and at least two of each for each fitted pool and each extension, and both classes
for query BA. The prespecified support sensitivity uses five per class. Source-60 without
QC means 60 source labels. Its QC counterpart uses all retained source runs 0–2 and is
reported by realized counts. Fully matched extension arms are eligible only when both
same-class counts satisfy the specified minimum. Never replace a support observation
with a query observation. Preserve failures and the reasons for unavailable contrasts.

Use the historical 0–5 s cue epoch as reference and a fixed 2–4 s cue-anchored sensitivity
on the same complete trial identities. The latter starts beyond the stated approximately
1.5 s cue and avoids the later part of the 7 s online interval. Use the existing independently
replayed two-second task-start analysis as a separate measured-phase sensitivity.
Use the verified source timing subset to distinguish eligible early task windows from those
with undocumented timing. Online visual feedback can occur within the early window.
Preprocess each epoch separately. Take CSP activation patterns from the actual fit.
Align four components to each participant's source pattern using maximum absolute spatial
correlation and sign matching. Register a fixed display of primary participant sub-2,
target session ses-3, and show all participants' patterns in the supporting data.
Compare frontal and sensorimotor pattern power descriptively. Check the published channel
inventory before using EOG. Spatial patterns characterize the fitted transformations.

## Additional statistics

Use participant-paired resampling of the two means for Full–LDA / Full–Frozen and report
how often the bootstrap denominator is nonpositive. Reconstruct GR/PAR membership from
source-verified original run paths with subject, session and event agreement and report
unresolved identities if any. Report group means with participant uncertainty, including
separate original primary and development groups.

Fit session-wise paired BA differences with a participant random intercept and fixed
session, acquisition group, and historical development status for the descriptive all-18
analysis. Report effect estimates, model uncertainty and common cell counts. Use
run-stratified conditional permutation of labels, holding true and predicted class
margins fixed, for chance references. Use independent frozen source-query BA for association
with target update gain. For orientation, preserve original development runs and the
original class counts in each half. Compare observed signed-contrast reversals to
class-wise random half splits. This estimates a within-support reference distribution.

Review-driven analyses address validity questions while the original endpoint and Holm
family retain their historical status. The title and abstract will present the observed
evidence, including the development-cohort reversal and any materially different sensitivity.
