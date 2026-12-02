# Architecture

```text
Browser / Streamlit UI
        |
        v
Upload validation (format, byte size, pixel count)
        |
        v
Forensic analysis service
   |          |             |
   v          v             v
SHA-256    EXIF parser    Image signals
                         - JPEG recompression difference
                         - high-pass residual
                         - brightness / contrast
                         - edge strength
        |
        v
Explainable findings + rule-based triage score
        |
        +------> Face detector (OpenCV Haar) -> EfficientNet-B0 face model (pinned HF weights)
        |
        +------> SQLite scan history
        |
        +------> PDF report / JSON export
```

## Trust boundaries

- The upload is untrusted input. Pillow verifies and loads it before analysis.
- Upload size is capped at 20 MB and decoded dimensions at 30 megapixels.
- The app does not execute uploaded content.
- The local database stores analysis results, not original image bytes.

## Design decision

The analysis engine returns measurable features and explanations rather than a binary “real/fake” verdict. This avoids presenting ambiguous forensic cues as proof.


The learned face model is optional and runs only on detected face crops. Its output is stored separately from heuristic findings.
