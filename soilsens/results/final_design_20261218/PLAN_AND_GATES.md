# Final design consolidation and targeted revalidation

The completed campaign is frozen in BASELINE.json. Research is not declared complete. Decisions are tracked in DESIGN_ADOPTION_REGISTER.csv with separate diagnosed/implemented/verified/integrated/enabled/rejected/unresolved flags; these describe current state, not promised completion.

1. Preserve the45processed ampacity requests,32replays,223-test baseline, all historical failures/models/results and exact source snapshot.
2. Promote the verified pointwise surface law into production, preserving local liquid/vapour enthalpy and area-weighted accounting; update supported service and Darmstadt callers. Retain native-initialization/waveform corrections and bounded-work/rollback contracts.
3. Publish exact material-scoped closed/surface and screening/reference profiles through one recommended API. Surface demand/precipitation assumptions must be explicit; no universal sand profile for cohesive soils. Model/scaler/feature values remain unchanged; no retraining is required unless a subsequent adopted forecasting change actually alters them.
4. Pass manufactured/operator, API and full numerical regression gates before launching targeted simulations. Verify equivalence against the experimental pointwise law and invariance of unchanged closed/exact-window cases.
5. Rerun affected/representative physical, engineering and forecast-to-ampacity cases with the final public implementation. Reuse unaffected science/checkpoints only with explicit impact/equivalence rationale. No wholesale campaign rerun or unchecked signature migration.
6. Update adoption/impact registers, final-profile tables/figures, reproduction manifests and API/UI handover. UI remains untouched. Remaining physical accuracy/data gaps remain visible. Push verified checkpoints only to the correction branch.

Profiles are chosen by physical scope and numerical verification, not by selecting the lowest experimental MAE. Proposed screening/reference fidelities and boundary choices will be finalized after production regression/operator tests. This stage proceeds after the completed baseline, not by modifying in-flight legacy journals.
