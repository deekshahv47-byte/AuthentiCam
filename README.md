# AuthentiCam

### AI-Powered Media Forensics & Deepfake Screening Platform

AuthentiCam is a full-stack media-forensics application that helps users
inspect images and videos for potential signs of manipulation. It
combines file-integrity checks, metadata inspection, image-forensics
signals, and face-focused deepfake screening in one investigation
workflow.

> **Important:** AuthentiCam is a screening and triage tool, not an
> authenticity verifier. Its outputs are indicators for further
> review---not proof that media is real, fake, manipulated, or
> AI-generated.

## Live application

-   **Frontend:** https://authenticam-authenticam.vercel.app
-   **Backend API:** https://authenticam-api.onrender.com
-   **Interactive API documentation:**
    https://authenticam-api.onrender.com/docs
-   **API health:** https://authenticam-api.onrender.com/api/health
-   **Source code:** https://github.com/deekshahv47-byte/AuthentiCam

The frontend is deployed on Vercel and the FastAPI backend is deployed
on Render. The Vercel preview deployment used during verification is
also available at:
https://authenticam-authenticam-git-app-platform-ribs4.vercel.app

## Key capabilities

-   **Image screening:** Upload an image and review forensic indicators
    and face-focused model output.
-   **Video screening:** Analyze selected video frames and review
    frame-level findings and video metadata.
-   **Investigation history:** Browse saved investigations and revisit
    prior results.
-   **PDF reports:** Generate downloadable reports for image and video
    investigations.
-   **File integrity:** Calculate SHA-256 hashes to identify exact file
    changes.
-   **Metadata and forensic clues:** Surface available metadata and
    image-level indicators such as Error Level Analysis (ELA).
-   **Responsible result presentation:** Display screening labels and
    review priority as triage signals rather than definitive
    authenticity claims.

## Architecture

``` mermaid
flowchart LR
    U[User] --> FE[React + Vite frontend]
    FE -->|HTTP requests| API[FastAPI backend]
    API --> IMG[Image analysis pipeline]
    API --> VID[Video frame sampling pipeline]
    IMG --> ML[EfficientNet-B0 screening model]
    VID --> ML
    API --> DB[(SQLite investigation history)]
    API --> PDF[PDF report generator]
    FE -->|Download report| API
```

### Technology stack

  -----------------------------------------------------------------------
  Layer                               Technologies
  ----------------------------------- -----------------------------------
  Frontend                            React, Vite, JavaScript, CSS

  Backend                             Python, FastAPI, Uvicorn

  Machine learning                    PyTorch, torchvision,
                                      EfficientNet-B0

  Computer vision / media processing  OpenCV and image/video processing
                                      utilities

  Data persistence                    SQLite, SQLAlchemy

  Reports                             PDF generation

  Testing                             pytest

  Deployment                          Vercel (frontend), Render (backend)
  -----------------------------------------------------------------------

### Model information

The deepfake-screening component uses the
`Xicor9/efficientnet-b0-ffpp-c23` EfficientNet-B0 model. The current
workflow performs face-focused screening; it is not a universal detector
for every type of synthetic image or video.

Model outputs are scores from the screening model and should **not** be
interpreted as calibrated probabilities of authenticity.

## How an investigation works

1.  The user uploads an image or video through the web interface.
2.  The frontend sends the file to the FastAPI service.
3.  The backend computes file-level information and runs the applicable
    analysis pipeline.
4.  For video, selected frames are sampled and analyzed.
5.  Results and investigation metadata are saved for later review.
6.  The user can revisit the investigation and download a PDF report.

## API overview

The backend exposes interactive documentation at `/docs`.

  ---------------------------------------------------------------------------------
  Method                  Endpoint                          Purpose
  ----------------------- --------------------------------- -----------------------
  GET                     `/api/health`                     Service and database
                                                            health

  GET                     `/api/model`                      Model
                                                            information/status

  POST                    `/api/analyze/image`              Analyze an uploaded
                                                            image

  POST                    `/api/analyze/video`              Analyze an uploaded
                                                            video

  GET                     History endpoints                 Retrieve saved
                                                            investigations

  GET                     `/api/history/{scan_id}/report`   Download an
                                                            investigation PDF
  ---------------------------------------------------------------------------------

For the complete request/response schemas, use the live Swagger UI:
https://authenticam-api.onrender.com/docs

## Run locally

### Prerequisites

-   Python 3.10+ (use a version compatible with the pinned packages in
    `requirements.txt`)
-   Node.js and npm
-   Git

### 1. Clone the repository

``` bash
git clone https://github.com/deekshahv47-byte/AuthentiCam.git
cd AuthentiCam
```

Use the `app-platform` branch, which contains the current React frontend
and FastAPI backend:

``` bash
git checkout app-platform
```

### 2. Set up the Python backend

Create and activate a virtual environment.

**Windows PowerShell**

``` powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Start the API from the repository root:

``` powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

The API will be available at `http://127.0.0.1:8001` and its
documentation at `http://127.0.0.1:8001/docs`.

### 3. Set up the React frontend

Open a second terminal:

``` powershell
cd frontend
npm install
```

Create a `frontend/.env` file for local development:

``` env
VITE_API_URL=http://127.0.0.1:8001
```

Start the frontend:

``` powershell
npm run dev
```

Open the local Vite URL shown in the terminal (normally
`http://localhost:5173`).

For PowerShell environments where the `npm` script is blocked by
execution policy, use `npm.cmd` in place of `npm`.

### 4. Production build and checks

From the `frontend` directory:

``` bash
npm run lint
npm run build
```

From the repository root, run backend tests:

``` bash
python -m pytest -q
```

## Deployment configuration

### Frontend --- Vercel

Configure the Vercel project with:

  -----------------------------------------------------------------------------------------
  Setting                             Value
  ----------------------------------- -----------------------------------------------------
  Framework preset                    Vite

  Root directory                      `frontend`

  Build command                       `npm run build`

  Output directory                    `dist`

  Environment variable                `VITE_API_URL=https://authenticam-api.onrender.com`
  -----------------------------------------------------------------------------------------

Deploy from the `app-platform` branch.

### Backend --- Render

Deploy the FastAPI service from the repository using the project's
backend start configuration. The public API base URL is:

`https://authenticam-api.onrender.com`

If you change frontend domains, ensure the backend CORS allowlist
includes the exact deployed frontend origin.

## Project structure

``` text
AuthentiCam/
├── backend/             # FastAPI application and API routes
├── authenticam/         # Core analysis, model, and report modules
├── frontend/            # React + Vite application
│   ├── src/
│   └── package.json
├── tests/               # Backend tests
├── sample_media/        # Sample media for testing, if included
├── docs/                # Project documentation
├── requirements.txt     # Python dependencies
├── Dockerfile
└── README.md
```

## Responsible use and known limitations

-   A screening label or review score is **not proof** of manipulation
    or authenticity.
-   Model scores are not calibrated probabilities and should not be
    presented as certainty.
-   Face-focused analysis may not work well when a face is absent, too
    small, obscured, or poorly lit.
-   Face detection can miss faces or detect them incorrectly.
-   Video analysis samples selected frames; brief events between sampled
    frames may be missed.
-   Metadata can be missing, altered, or stripped during normal editing
    and sharing.
-   ELA and other forensic indicators can produce ambiguous results and
    should be interpreted with context.
-   Model performance can vary across datasets, compression levels,
    camera types, demographics, and manipulation methods.
-   Use multiple independent sources of evidence and qualified human
    review for consequential decisions.

## Testing status

The project has been exercised in its deployed environment for: -
Frontend deployment and backend connectivity - Image analysis - Video
analysis - Investigation history persistence after refresh - PDF report
downloads

Backend automated tests and frontend lint/build checks are also part of
the development workflow. Re-run them after making changes.

## Future improvements

-   Add a richer evaluation suite with clearly documented datasets and
    reproducible metrics.
-   Add explainability views that show which evidence contributed to
    each screening indicator.
-   Improve robustness testing across codecs, resolutions, compression,
    and unseen manipulation types.
-   Add role-based access, audit logging, and configurable retention
    controls for sensitive media.
-   Add background processing and progress updates for longer video
    investigations.

## Author

**Deeksha HV**\
BCA --- Artificial Intelligence & Machine Learning

-   GitHub: https://github.com/deekshahv47-byte
-   LinkedIn: https://linkedin.com/in/deeksha-hv-8906923b3
-   Portfolio: https://deekshahv.netlify.app/

------------------------------------------------------------------------

*Built as an AI and full-stack engineering project focused on
responsible media screening and investigation workflows.*
