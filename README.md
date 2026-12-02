# AuthentiCam — Media Forensics & Deepfake Screening Lab

A local-first portfolio project combining classical image-forensics signals, a pinned pretrained face-manipulation classifier, sampled-frame video screening, evidence-aware reports and independent evaluation tooling.

> **Research/education prototype only.** This is not a certified forensic system. It cannot prove authenticity, manipulation or AI generation. Model outputs are uncalibrated and must not be used as sole evidence for consequential decisions.

## Highlights
- Image upload validation, SHA-256 fingerprint and EXIF inspection.
- JPEG recompression-difference visualization (ELA-style) and simple pixel statistics.
- Pretrained EfficientNet-B0 checkpoint fine-tuned on FaceForensics++ C23.
- Multiple detected face-crop inference.
- Sampled video-frame screening for MP4/MOV/AVI/MKV/WEBM.
- SQLite investigation history, deletion and CSV export.
- PDF and JSON reports.
- Independent evaluation CLI with accuracy, precision, recall, F1, ROC-AUC, AP and confusion matrix.
- Unit tests, Dockerfile, architecture, model card, security checklist and interview demo.

## Quick start — Windows PowerShell

Use Python 3.11 (recommended). From the extracted project folder:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Open `http://localhost:8501`. The pretrained checkpoint is downloaded on first AI inference from the pinned Hugging Face revision. Internet is required for the first run. CPU inference works; GPU is optional.

If PyTorch installation fails on Windows, install the matching PyTorch and TorchVision builds using the official selector at https://pytorch.org/get-started/locally/ and then run `pip install -r requirements.txt` again.

## Run tests

```powershell
pytest -q
```

## Evaluate on an independent labeled set

```text
evaluation_data/
  real/
    real_001.jpg
  fake/
    fake_001.jpg
```

```powershell
python scripts/evaluate_model.py --data evaluation_data --threshold 0.5
```

Use a held-out dataset with source videos/identities separated from training. The default 0.5 threshold is a demonstration threshold, not a validated operating point. Report the number of samples, skipped images and all metrics. Do not evaluate on training images.

## Run with Docker

```bash
docker build -t authenticam .
docker run --rm -p 8501:8501 authenticam
```

## Model provenance
- Repository: https://huggingface.co/Xicor9/efficientnet-b0-ffpp-c23
- Pinned revision: `21aebf2d1c8a7ba85eb61734884c50c877c38ea3`
- Architecture: EfficientNet-B0; 224×224 RGB; labels 0=Real, 1=Fake according to model card.
- Training dataset claimed by model card: FaceForensics++ C23.
- Model-card frame metrics: AUC 0.933, AP 0.898, accuracy 0.852, F1 0.843. These are upstream-reported, not independently reproduced by this repository.
- Licensing: repository API metadata identifies MIT while the model card states research/education only. Resolve this discrepancy and review dataset terms before commercial use.

## Important interpretation
- The model classifies detected face crops. It does not classify arbitrary images, landscapes, documents or all AI-generated images.
- Haar-cascade detection can miss faces and produce false detections.
- Image score is the mean of face-crop fake-class softmax outputs; it is uncalibrated.
- Video analysis samples a limited number of frames and may miss a short manipulation.
- ELA and metadata are ambiguous forensic clues, not proof.
- No combined authenticity percentage is calculated.

## Project structure

```text
AuthentiCam/
├── app.py
├── authenticam/
│   ├── analyzer.py
│   ├── deepfake_model.py
│   ├── video.py
│   ├── evaluation.py
│   ├── database.py
│   └── report.py
├── tests/
├── scripts/
├── docs/
├── sample_media/
├── requirements.txt
└── Dockerfile
```

## Portfolio description (accurate wording)
“Developed AuthentiCam, a Python-based media-forensics screening application integrating EXIF metadata analysis, SHA-256 evidence fingerprinting, JPEG recompression visualization, a pinned EfficientNet-B0 FaceForensics++ face-manipulation classifier, sampled-frame video screening, SQLite investigation history and PDF/JSON reporting. Added independent evaluation tooling and documented model limitations.”

See `docs/SECURITY_AND_PRIVACY.md`, `docs/MODEL_CARD_AND_VALIDATION.md`, `docs/PROJECT_ROADMAP.md` and `docs/DEMO_SCRIPT.md` before presenting or deploying.

## Application Screenshots

### Dashboard
![Dashboard](docs/screenshots/01-dashboard.jpg)

### Image Analysis
![Image Analysis](docs/screenshots/02-analysis.jpg)

### Video Analysis
![Video Analysis](docs/screenshots/03-video.jpg)

### Model Validation
![Model Validation](docs/screenshots/04-validation.jpg)
