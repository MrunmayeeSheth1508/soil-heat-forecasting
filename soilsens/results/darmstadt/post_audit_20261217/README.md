# Post-audit controlled reconstructions

Source baseline: b6e31bc7dfba6a46e7b47704497cd4ce39f650f2. Existing results are preserved.
These are untuned diagnostic scenarios, not experimentally validated ratings.
See ../../../docs/PHYSICS_CORRECTIONS.md and experiments/darmstadt/audit_reconstruction.py.
The full local evidence archive includes trajectories, configurations, executed source hashes and exact intermediate snapshots.
Raw Darmstadt source: Verschaffel-Drefke et al. (2021), DOI 10.3390/en14217189; dataset DOI 10.48328/tudatalib-665 (CC BY-NC 4.0).
Full-window temperature score: hours 24-648, 3716 serial observations. Drying here uses first/final points, not historical day means.
For prescribed-moisture cases, moisture is input and external water/enthalpy intervention is declared; do not interpret its moisture MAE as forecast skill.
Source geometry/depth/initial-state/sensor assumptions remain. The main coupled issue-state scenario still has sheath MAE about 20.74 C sand, 11.21 C silt and 29.69 C loam.
Two 6 mm prescribed sand cases fail the positive-resistance guard; 4/2 mm counterparts complete without clipping. Failed partial-window scores are not full-window successes.
