## Summary

<!-- What changed, and why. Link the issue with #n when one exists. -->

## Test plan

- [ ] `cd apps/ml-api && make dev-check` (or the checks relevant to this change)
- [ ] Feature schemas `Um6pFeatures` and `AshraeFeatures` were not mixed
- [ ] No secrets (`.env`, keys) and no model binaries (`*.pkl`, `*.onnx`, `*.parquet`)
