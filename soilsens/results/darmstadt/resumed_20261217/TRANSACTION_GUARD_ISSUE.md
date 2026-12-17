# Newly isolated rejected-step transaction defect

The late 6 mm Cass electrical footprint refusal raises `radial_thermal_solver.ConfigError`, a `ValueError`. `CoupledModel.step` restores only known hydraulic/coupling errors and RuntimeError. A ConfigError after hydraulic advancement can therefore escape while leaving liquid state advanced and time unchanged. This violates rejected-step rollback and can make the failed run's final NPZ inadmissible even though its prior accepted CSV rows are valid.

Documented before correction. Add an injected post-water failure regression for ConfigError and KeyboardInterrupt; restore the pre-step snapshot and rethrow nonretryable exceptions. Do not change the guard, tolerances, physical equations or successful arithmetic. Preserve the failed file with an explicit state-validity warning and preserve its valid periodic checkpoint. Version the transaction correction and verify successful trajectories against the archived source.
