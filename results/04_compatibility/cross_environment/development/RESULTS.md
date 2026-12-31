# Cross-environment transfer (hawk_cross_env_v1), 24 Dec 2026, laptop GPU
Evaluation only. Donor adapters = published study adapters after 1,000 images (6 environments x 3 orders).
Receivers = 7 environments on the 256-image development panel. Gain = AP(transferred) - AP(frozen source).
K = HAWK paper Eq. 27 (diagonal-Gaussian symmetric KL, tau = d = 1280, frozen-source FPN GAP features;
donor descriptor = first 32 images of the donor's acquisition stream; receiver descriptor = 32 unseen recovery images).
Full table: analysis_output.txt. Raw: hawk_cross_env_v1/raw/full/matrix.json.

Validation: all 36 same-panel checks (own environment + clean) reproduce the published AP exactly (max |diff| 0.00).

Findings
1. Mismatched knowledge often HURTS: 21/36 off-diagonal pairs negative, 11 by more than 1 AP (worst -2.01:
   fog receiver <- harsh-motion-blur donor). All 11 large harms have the same sign in all 3 orders.
2. Related knowledge can help: motion_blur_1 receiver gains +4.77 from the harsh-blur donor, +1.4 to +1.8 from frost/snow/brightness.
3. The paper's compatibility score K selects the right checkpoint: highest-K donor = best donor for 7/7 receivers
   (mean +2.15 = oracle; random donor +0.24; no transfer 0).
   Own-environment checkpoint withheld: highest-K is best in 5/7 and never the worst; mean +0.42 vs random -0.13, oracle +0.98.
4. K ranks environments overall (Spearman +0.45, p = 0.003, 42 pairs) but weakly among mismatched pairs (+0.20, p = 0.25).
Implication: "always transfer the latest checkpoint" is unsafe when the receiver's environment differs;
compatibility-gated checkpoint selection (paper Eqs. 26-29) is useful. Caveats: development panel only, one detector,
synthetic environments, single descriptor size; K's threshold not tuned/held out yet.
