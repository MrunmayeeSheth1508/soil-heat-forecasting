# Complete resumed-stage checkpoint

Installed source is archived byte-for-byte under installed_source. The work folder preserves all workspace tools and drafts; it does NOT imply every draft was installed or tested. In particular physics_profiles.py, test_physics_profiles.py and install_physics_profile.py are prepared but UNAPPLIED. The current verified installed solver/assessment API remains the one in soilsens/src, with189 tests and subsequent6-test nonzero-surface restart verification.

All completed and partial numerical outputs, journals, source snapshots and experimental failures are under soilsens/results/darmstadt/continuation_20261217. CHECKPOINT_ACTIVE_RUNS.json identifies active worker commands and accepted-state SHA/time. Worker processes were briefly frozen for this commit and resume after the local commit. Search journals persist accepted warmups/candidates; physical continuation uses the checked resume CLI. Never rerun completed cases unnecessarily.

Still planned, not executed: optional separate vertical mesh cap for rainfall (first surface cell currently about0.198m);20/10mm vertical wetting-front controls; install/test a named sand-only service recipe from the drafts. No new surface-grid formulation or profile should be reported as implemented. UI remains out of scope. Main must not be merged.
