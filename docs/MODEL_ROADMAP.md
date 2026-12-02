# Roadmap: add a validated deepfake / synthetic-image model

The included release intentionally does not ship a pretrained deepfake model. A credible detector needs a documented model, data provenance, licensing review and independent evaluation. Do not label a heuristic as AI.

## Phase 1 — Define the task

Choose one bounded task:
- manipulated-face detection,
- AI-generated image detection,
- image-splicing detection,
- or video deepfake detection.

Do not mix these into one unqualified “authenticity” label. Define supported image types, known failure cases and intended use.

## Phase 2 — Dataset governance

- Select a dataset with clear license and provenance.
- Keep identities, source videos and near-duplicate images separated across train/validation/test.
- Record dataset versions, preprocessing and class balance.
- Check for shortcuts such as compression, watermark, resolution or source-platform leakage.
- Keep a genuinely external test set.

## Phase 3 — Baseline model

Start with a reproducible transfer-learning baseline (for example, a suitable pretrained image backbone) and document:
- architecture and pretrained checkpoint source,
- input size and preprocessing,
- training configuration and random seed,
- model artifact hash,
- dependency versions.

## Phase 4 — Evaluation

Report:
- precision, recall, F1 and confusion matrix,
- ROC-AUC and PR-AUC where appropriate,
- false-positive rate at an explicitly selected operating threshold,
- calibration and uncertainty,
- performance by dataset/source/compression/resolution,
- external and out-of-distribution test results.

Do not report accuracy alone. Do not use “99% accurate” without a transparent test protocol.

## Phase 5 — Product integration

Create a model adapter that returns:
- model name and version,
- task label,
- raw score and calibrated interpretation (if calibration is validated),
- threshold,
- evaluation dataset/version,
- limitations and model card URL.

Display model output separately from metadata and heuristic findings. Never merge unrelated scores into a single “authenticity percentage.”

## Phase 6 — Safety and deployment

- Preserve original uploads and hash them before transformations.
- Add consent and retention controls.
- Add authentication, rate limiting, logging and secure temporary-file handling.
- Provide human review and an appeal/correction path.
- Monitor drift and re-evaluate after model or data changes.
