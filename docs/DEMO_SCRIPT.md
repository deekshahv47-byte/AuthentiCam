# 5-minute interview demo script

1. **Problem (30 sec):** “Images are widely shared, but provenance and editing context can be missing. AuthentiCam is a screening workflow that surfaces measurable signals for a human reviewer.”
2. **Upload (45 sec):** Upload a sample JPEG or PNG and explain the file validation and SHA-256 fingerprint.
3. **AI model (60 sec):** Show the pinned EfficientNet-B0 face model, face crops, per-face fake-class scores and model revision. Explain that the softmax score is not calibrated and that the checkpoint is scoped to FF++-style face manipulations.
4. **Findings (90 sec):** Explain EXIF metadata, recompression difference and high-pass residual. Emphasize that each is ambiguous and none proves tampering.
5. **History (30 sec):** Show that scan summaries are saved in SQLite without storing the original image.
6. **Report (45 sec):** Export PDF and JSON, and explain reproducibility.
7. **Engineering decisions (60 sec):** Discuss input limits, modular architecture, tests and privacy boundaries.
8. **Roadmap (40 sec):** Explain how a validated model would be added only after dataset governance and independent evaluation.

## Likely interviewer questions

**Q: Does ELA detect Photoshop edits?**  
A: No. It visualizes differences after JPEG recompression. Texture, compression history and normal processing can also cause differences.

**Q: Why use SHA-256?**  
A: It creates a practical fingerprint for identifying byte-identical files and supporting chain-of-custody workflows. It does not prove who created a file or whether its content is truthful.

**Q: Why not output real/fake?**  
A: The included features are not sufficiently specific or validated for that claim. The system reports signals and limitations instead of false certainty.

**Q: What would you improve next?**  
A: Integrate a documented model for one specific task, evaluate it on leakage-controlled and external datasets, calibrate scores, and add secure deployment controls.


**Validation statement:** Until you run `scripts/evaluate_model.py` on a properly held-out external dataset, describe the upstream metrics as author-reported and do not claim independent validation.
