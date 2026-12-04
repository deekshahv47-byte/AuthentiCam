# AuthentiCam — Media Forensics & Deepfake Screening Platform

AuthentiCam is a local-first media forensics and deepfake screening application built with Python, FastAPI, React and PyTorch. It combines image-forensics signals, face-manipulation screening, sampled-frame video analysis, investigation history and downloadable PDF reports.

> **Research and educational prototype only.** AuthentiCam is not a certified forensic system. Its results do not prove authenticity, manipulation or AI generation. Model scores are uncalibrated screening signals and must not be treated as probabilities or sole evidence for consequential decisions.

## Features

- **Image screening:** Image upload, file validation, SHA-256 fingerprinting and EXIF metadata inspection.
- **Image forensics:** JPEG recompression-difference visualization (ELA-style analysis) and image statistics.
- **AI face screening:** EfficientNet-B0 face-manipulation classifier using a pinned pretrained checkpoint.
- **Face detection:** Multiple detected face-crop analysis.
- **Video screening:** Sampled-frame analysis for supported video formats.
- **Investigation history:** SQLite-backed scan records, individual deletion and history management.
- **PDF reports:** Downloadable investigation reports for image and video scans.
- **REST API:** FastAPI endpoints with interactive Swagger documentation.
- **Web dashboard:** React-based frontend powered by Vite.
- **Testing and documentation:** Automated tests, model documentation, architecture notes and security guidance.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | React, Vite, JavaScript |
| AI / Deep Learning | PyTorch, TorchVision |
| Image Processing | Pillow, OpenCV, NumPy |
| Data Processing | Pandas, scikit-learn |
| Database | SQLite |
| PDF Reports | ReportLab |
| Testing | Pytest |

## Project Architecture

```text
AuthentiCam/
├── authenticam/
│   ├── analyzer.py
│   ├── database.py
│   ├── deepfake_model.py
│   ├── evaluation.py
│   ├── report.py
│   └── video.py
├── backend/
│   └── main.py
├── frontend/
│   ├── public/
│   └── src/
│       ├── App.jsx
│       ├── App.css
│       ├── index.css
│       └── main.jsx
├── docs/
│   ├── ARCHITECTURE.md
│   ├── DEMO_SCRIPT.md
│   ├── MODEL_CARD_AND_VALIDATION.md
│   ├── MODEL_ROADMAP.md
│   ├── PROJECT_ROADMAP.md
│   ├── SECURITY_AND_PRIVACY.md
│   └── screenshots/
├── models/
├── sample_media/
├── scripts/
├── tests/
├── requirements.txt
├── Dockerfile
└── README.md
```

## Requirements

- Python 3.11 recommended.
- Node.js and npm.
- Windows, macOS or Linux.
- Internet access for the initial download of the pretrained model checkpoint, if it is not already cached.
- CPU inference is supported; GPU is optional.

## Installation — Windows

### 1. Clone or extract the project

Open PowerShell in the project directory.

### 2. Create and activate a Python environment

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install Python dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PyTorch installation fails, install compatible PyTorch and TorchVision versions using the official PyTorch installation selector:

https://pytorch.org/get-started/locally/

### 4. Install frontend dependencies

```powershell
cd frontend
npm install
cd ..
```

## Run AuthentiCam

Run the backend and frontend in two separate terminals.

### Terminal 1 — FastAPI backend

From the project root:

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

Backend:

http://127.0.0.1:8001

Interactive API documentation:

http://127.0.0.1:8001/docs

Health endpoint:

http://127.0.0.1:8001/api/health

### Terminal 2 — React frontend

```powershell
cd frontend
npm run dev
```

Open the dashboard:

http://localhost:5173/

Keep both terminals running while using the application.

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Backend health check |
| GET | `/api/model` | Model information |
| POST | `/api/analyze/image` | Analyze an image |
| POST | `/api/analyze/video` | Analyze a video |
| GET | `/api/history` | Retrieve investigation history |
| GET | `/api/history/{scan_id}` | Retrieve an investigation |
| DELETE | `/api/history/{scan_id}` | Delete one investigation |
| DELETE | `/api/history` | Clear investigation history |
| GET | `/api/history/{scan_id}/report` | Download a PDF report |

For request parameters and response schemas, visit `/docs` while the backend is running.

## Run Tests

From the project root:

```powershell
python -m pytest -q
```

The project includes tests for image analysis, model handling and video analysis.

## Independent Model Evaluation

The repository includes an evaluation script:

```powershell
python scripts/evaluate_model.py --data evaluation_data --threshold 0.5
```

Expected dataset structure:

```text
evaluation_data/
├── real/
│   ├── real_001.jpg
│   └── real_002.jpg
└── fake/
    ├── fake_001.jpg
    └── fake_002.jpg
```

Use a held-out dataset with source videos and identities separated from training data. The demonstration threshold is not a validated operating point. Report sample counts, skipped files and evaluation metrics.

## Model Provenance

- Model repository: https://huggingface.co/Xicor9/efficientnet-b0-ffpp-c23
- Pinned revision: `21aebf2d1c8a7ba85eb61734884c50c877c38ea3`
- Architecture: EfficientNet-B0
- Input: 224 × 224 RGB face crops
- Labels: 0 = Real, 1 = Fake, according to the upstream model card.
- Training dataset claimed by the model card: FaceForensics++ C23.

The model card reports upstream metrics. These figures are not independently reproduced or guaranteed by this application.

Review the upstream model license, model-card restrictions and dataset terms before any commercial use.

## Limitations and Responsible Use

- The AI classifier analyzes detected face crops; it does not reliably classify arbitrary landscapes, documents or every type of AI-generated image.
- Face detection may miss faces or produce false detections.
- Model scores are uncalibrated and should not be interpreted as probabilities.
- Video analysis samples a limited number of frames and may miss short-lived manipulations.
- The model was trained on FaceForensics++ C23 and may not generalize to all real-world media.
- EXIF metadata, image statistics and ELA-style differences are supporting clues, not proof.
- A high review score is a heuristic triage signal, not a confidence percentage or forensic verdict.

Always use independent verification and qualified forensic review for consequential decisions.

## Privacy and Security

AuthentiCam is designed for local-first use. Investigation records are stored in a local SQLite database. Review the security and privacy documentation before processing sensitive media or exposing the service to a network.

Upload limits and supported file formats are enforced by the backend.

## Documentation

Additional project documentation is available in `docs/`:

- Architecture and component design.
- Model card and validation information.
- Security and privacy considerations.
- Project roadmap and model roadmap.
- Demonstration and interview walkthrough.

## Portfolio Description

Developed AuthentiCam, a Python-based media-forensics and deepfake screening platform integrating SHA-256 evidence fingerprinting, EXIF metadata inspection, JPEG recompression analysis, an EfficientNet-B0 face-manipulation classifier, sampled-frame video screening, SQLite investigation history, FastAPI REST endpoints and downloadable PDF investigation reports. Built a React dashboard and added automated tests and model-limitation documentation.

---

**Project:** AuthentiCam
**Category:** AI / Machine Learning / Media Forensics
**Purpose:** Research, education and responsible media screening
