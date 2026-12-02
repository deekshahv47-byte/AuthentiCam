# Product roadmap

## Implemented in this package
- Image forensic heuristics and SHA-256 fingerprinting.
- EXIF metadata inspection.
- Pinned EfficientNet-B0 FaceForensics++ C23 checkpoint integration.
- Multi-face image screening.
- Sampled-frame video screening.
- SQLite investigation history, per-record deletion, clear-history and CSV export.
- PDF/JSON evidence report export.
- Independent labeled-folder evaluation script and unit tests.

## High-value next upgrades
1. Replace Haar face detection with a maintained face detector and evaluate missed-face rates.
2. Add face alignment and exact preprocessing parity with the checkpoint's training pipeline.
3. Benchmark on an external dataset with video/identity-level separation and report confidence intervals.
4. Add model calibration, threshold selection and per-domain error analysis.
5. Add a second independently trained detector and show disagreement instead of averaging incompatible scores.
6. Add video audio/video synchronization analysis only with a separately validated model.
7. Add signed evidence manifests and immutable audit storage for controlled forensic workflows.
8. Add authenticated multi-user deployment, retention policy and monitoring.

## Do not add
- A single blended “authenticity percentage” combining unrelated heuristic and model scores.
- Claims of guaranteed real/fake detection.
- Commercial or law-enforcement claims without validation and legal review.
