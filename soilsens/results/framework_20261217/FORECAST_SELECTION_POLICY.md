# Retained forecast selection and refit policy

The frozen engineering population uses **GRUr_V4**, selected using development validation evidence. Its checkpoint and scaler hashes match the registry. Model parameters remain trained on 2012–2015; 2016–2017 remains the internal chronological selection period. This explicitly chooses the retained-checkpoint policy rather than an all-development refit. Neither policy is itself proof of forecast convergence or independent validation.

The original-mask/age alternative is preserved after worse development scores and is not substituted into the frozen engineering cases. Evaluation outcomes and cable/ampacity results do not change the selected checkpoint. The 171 requests retain their original environmental-array checksums.

The current five-depth, daily-issue family is a documented extension, with a larger training population than the original two-depth event-only protocol. The original 716-event comparison keeps its named masks and retrospective scope; it is not an exact reproduction of every original feature/architecture detail. Static soil/site descriptors and capped-run training convergence remain gaps. Existing held-out-station experiments, seed results and negative moisture findings remain separate evidence.

See FORECAST_SELECTION_POLICY.json for the checked checkpoint, scaler, registry, period counts and exact selection metadata. No checkpoint or operational registry was modified by this policy record.
