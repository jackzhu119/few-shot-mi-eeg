# Measured EOG sensitivity

The paper describes three electrooculogram inputs, which the original GDF headers
name sens1–sens3. The NEMAR derivative preserves the 22 scalp channels. Before
opening the original ocular signals, fix the four lowest numbered primary-cohort
participants with complete original mapping, two per acquisition group (sub-2,
sub-3, sub-11, sub-12). Use the already verified version and cue-event mapping.
Require GDF and derivative scalp waveforms to agree at the same sample origin,
under affine change or quantization of each channel. Record source hashes and
timing. Use exactly the original complete source, support and query identities.

Fit EOG-to-EEG coefficients with standardized predictors and a ridge penalty of
0.01 on class-blind source training intertrial intervals. Use [-1.0, -0.125) s
relative to the cue only when the original trial-rest marker precedes the window.
Retain the corresponding decision period data for every original complete query.
Separate all filtering by phase. Estimate the percentage of EEG energy explained
in held-out intertrial windows from the target support run. Fit and evaluate the
original three decoders on matched raw and residual cue-anchored EEG. Check a
fixed within-window EOG time shift as a calibration control. Report all four
people, sensor variability, calibration coverage, and paired estimates. This
post-review sensitivity measures the effect of one linear EOG-associated
component under a fixed calibration. It supplies evidence about ocular
coupling and spatial patterns separately from claims about neural origin.

[Original acquisition and three EOG inputs](https://doi.org/10.1093/pnasnexus/pgae076)
