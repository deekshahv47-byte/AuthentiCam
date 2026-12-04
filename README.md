
# AuthentiCam – AI Media Forensics Screening Platform

AuthentiCam is a full-stack AI-powered media forensics application designed to screen images and videos for potential facial manipulation and deepfake indicators.

It combines a React dashboard, FastAPI backend, computer vision, deep learning inference, investigation history, and downloadable PDF reports.

> **Important:** AuthentiCam is a screening tool, not a forensic proof system. Its scores do not establish whether media is authentic or manipulated.

## Features

- Image upload and AI-based screening
- Video analysis using sampled frames
- Face detection and fake-like score analysis
- Video metadata extraction
- SHA-256 file integrity hashing
- Investigation history and search
- PDF investigation report downloads
- REST API with interactive Swagger documentation
- Responsive React dashboard
- Backend automated tests

## Technology Stack

### Frontend
- React
- Vite
- JavaScript
- CSS

### Backend
- Python
- FastAPI
- Uvicorn
- SQL/database-backed investigation history

### AI and Computer Vision
- PyTorch
- EfficientNet-B0
- OpenCV
- NumPy
- Hugging Face model integration

### Reporting and Testing
- ReportLab
- Pytest
- HTTPX

## AI Model

Model: `Xicor9/efficientnet-b0-ffpp-c23`

Architecture: EfficientNet-B0

Training dataset: FaceForensics++ C23

The application screens detected face crops and reports model-generated fake-like scores.

Scores are uncalibrated and should not be interpreted as probabilities. Video analysis uses sampled frames, so short events may be missed.

## Project Structure

```text
AuthentiCam/
├── backend/
│   └── main.py
├── authenticam/
│   ├── report.py
│   └── ...
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── vite.config.js
├── tests/
├── requirements.txt
├── README.md
├── Dockerfile
└── .gitignore
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/AuthentiCam.git
cd AuthentiCam
```

### 2. Set up the Python environment

```bash
python -m venv .venv
```

Activate on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

### 3. Start the backend

From the project root:

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

Backend:
`http://127.0.0.1:8001`

API documentation:
`http://127.0.0.1:8001/docs`

### 4. Start the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend:
`http://localhost:5173`

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Backend health |
| POST | `/api/analyze/image` | Analyze an image |
| POST | `/api/analyze/video` | Analyze a video |
| GET | `/api/history` | Retrieve investigation history |
| GET | `/api/history/{scan_id}` | Retrieve an investigation |
| DELETE | `/api/history/{scan_id}` | Delete an investigation |
| GET | `/api/history/{scan_id}/report` | Download PDF report |

See Swagger UI at `/docs` for request formats and response schemas.

## Testing

Run backend tests from the project root:

```bash
python -m pytest -q
```

Frontend lint:

```bash
cd frontend
npm run lint
```

Frontend production build:

```bash
npm run build
```

## Responsible Use and Limitations

- Screening results do not prove authenticity or manipulation.
- Model scores are not calibrated probabilities.
- Face detection may miss faces or produce false detections.
- Sparse video sampling may miss important events.
- The model may not generalize to every deepfake generation method.
- Human review and independent verification are recommended for consequential decisions.

## Project Purpose

AuthentiCam was developed as an academic and portfolio project to demonstrate full-stack development, AI/ML integration, computer vision, REST API development, automated testing, and report generation.

**Developed for research, learning, and media screening purposes.**
