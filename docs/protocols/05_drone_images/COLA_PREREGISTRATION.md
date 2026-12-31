# HAWK against CoLA on drone images: rules fixed before any CoLA accuracy was computed

Known beforehand: all HAWK gains, the A/B matrix and the compatibility scores. No mixture of checkpoints had been scored.

Question: when a replacement UAV arrives, is it better to load the single checkpoint with the highest compatibility (HAWK) or a mixture of all stored checkpoints (CoLA)?

- CoLA is adapted from its official code: softmax over 1/(distance + 1e-4)/T, applied to this detector's adapters instead of LayerNorm weights. Its distance equals -2 ln K, so both methods use the same descriptors (32 unlabeled images) and the same seven stored checkpoints.
- Arms: CoLA with the code's T = 5; CoLA with T chosen from {5, 2, 1, 0.5} by average AP on the 548 development images; plain average of all checkpoints.
- PRIMARY: mean AP difference, HAWK minus tuned CoLA, over the 7 conditions and 3 orders on the 1,610 held-out images, before any new adaptation. 95% bootstrap interval over whole video sequences, 300 draws. HAWK is called better only if the interval is above zero, CoLA only if it is below zero, otherwise no difference is claimed.
- Secondary: the same against T = 5 and the plain average; each condition; the matching checkpoint withheld; and CoLA agents with backpropagation (learned mixing weights, AdamW lr 0.1, random start as in the code) against HAWK after 0, 64, 256 and 512 new images, on the four handoff conditions.
- Every result is reported, whichever method wins.
- Limits: this is our adaptation of CoLA, not the authors' detector code. CoLA was published for image classification with a transformer and batches of 64; here batches have 2 images. Its domain-shift detection is not needed because the condition does not change within a trial.

Fixed 2026-12-27 03:17:06 UTC. cola.py sha256 09b8f2613e41cd40e9d3f37dd603fefc2bcb759fa421dd766e4da6938d97e76e
Amended 2026-12-27 04:41:25 UTC, before any CoLA accuracy: the main handoff study was stopped after one full order at the user's request, so the learned-weights comparison uses the orders for which both methods exist. Only the report function changed. cola.py sha256 db89cb6cb0efafd02f39d6c9367e90a6ee77e774b5b067f913e92e07082342a1
