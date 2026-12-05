
from __future__ import annotations

from io import BytesIO
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from PIL import Image, UnidentifiedImageError

from authenticam.analyzer import analyze_image
from authenticam.database import (
    initialize_db,
    save_scan,
    recent_scans,
    get_scan,
    delete_scan,
    clear_history,
    scan_statistics,
)
from authenticam.deepfake_model import (
    load_deepfake_model,
    predict_face_deepfake,
    MODEL_REVISION,
    MODEL_CARD_URL,
)
from authenticam.video import analyze_video_bytes
from authenticam.report import create_pdf_report


APP_NAME = "AuthentiCam API"

MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_VIDEO_BYTES = 200 * 1024 * 1024

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}

app = FastAPI(
    title=APP_NAME,
    description="Media forensics and face deepfake screening API.",
    version="1.0.0",
)

# CORS: allow local development and deployed Vercel frontend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://authenticam-authenticam-git-app-platform-ribs4.vercel.app",
        "https://authenticam-authenticam.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_model = None
_model_lock = Lock()


@app.on_event("startup")
def startup():
    initialize_db()


def get_model():
    global _model

    if _model is None:
        with _model_lock:
            if _model is None:
                _model = load_deepfake_model()

    return _model


def safe_filename(filename: str | None) -> str:
    return Path(filename or "upload").name[:180]


async def read_upload(upload: UploadFile, maximum: int) -> bytes:
    data = await upload.read(maximum + 1)

    if not data:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    if len(data) > maximum:
        raise HTTPException(
            status_code=413,
            detail="Uploaded file exceeds the size limit.",
        )

    return data


@app.get("/")
def root():
    return {
        "name": APP_NAME,
        "status": "running",
        "docs": "/docs",
        "health": "/api/health",
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "service": APP_NAME,
        "database": "initialized",
        "model": "loaded" if _model is not None else "not_loaded",
    }


@app.get("/api/model")
def model_information():
    return {
        "model_id": "Xicor9/efficientnet-b0-ffpp-c23",
        "revision": MODEL_REVISION,
        "model_card": MODEL_CARD_URL,
        "loaded": _model is not None,
        "warning": (
            "Model scores are uncalibrated screening signals, "
            "not proof of manipulation or authenticity."
        ),
    }


@app.post("/api/analyze/image")
async def analyze_image_endpoint(
    file: UploadFile = File(...),
    run_ai: bool = Query(default=True),
):
    filename = safe_filename(file.filename)

    if Path(filename).suffix.lower() not in IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail="Unsupported image format.",
        )

    raw = await read_upload(file, MAX_IMAGE_BYTES)

    try:
        preview = Image.open(BytesIO(raw))
        preview.load()

        if preview.width * preview.height > 30_000_000:
            raise HTTPException(
                status_code=413,
                detail="Image exceeds the 30-megapixel limit.",
            )

        result, _ela_preview = analyze_image(raw, filename)
        data = result.to_dict()

        if run_ai:
            try:
                model, device = get_model()
                data["deepfake_model"] = predict_face_deepfake(
                    preview.convert("RGB"),
                    model,
                    device,
                )
            except Exception as exc:
                data["deepfake_model"] = {
                    "status": "MODEL_UNAVAILABLE",
                    "error": str(exc),
                    "model_revision": MODEL_REVISION,
                    "model_card_url": MODEL_CARD_URL,
                }
        else:
            data["deepfake_model"] = {
                "status": "SKIPPED",
                "notice": "AI inference was disabled by the user.",
            }

        scan_id = save_scan(data)

        return {
            "scan_id": scan_id,
            "result": data,
            "notice": (
                "Research screening only. Results are not "
                "certified forensic conclusions."
            ),
        }

    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError):
        raise HTTPException(
            status_code=400,
            detail="The uploaded image could not be decoded.",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Image analysis failed: {exc}",
        )


@app.post("/api/analyze/video")
async def analyze_video_endpoint(
    file: UploadFile = File(...),
    sample_count: int = Query(default=12, ge=4, le=24),
):
    filename = safe_filename(file.filename)

    if Path(filename).suffix.lower() not in VIDEO_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail="Unsupported video format.",
        )

    raw = await read_upload(file, MAX_VIDEO_BYTES)

    try:
        model, device = get_model()

        report = analyze_video_bytes(
            raw,
            filename,
            model,
            device,
            sample_count=sample_count,
        )

        score = report.get("maximum_frame_fake_score")

        scan_data = {
            "filename": report["filename"],
            "sha256": report["sha256"],
            "review_priority": (
                "MODERATE" if report["status"] == "ANALYZED" else "LOW"
            ),
            "review_score": int((score or 0) * 100),
            "disclaimer": report["notice"],
            "video_analysis": report,
        }

        scan_id = save_scan(scan_data)

        return {
            "scan_id": scan_id,
            "result": report,
            "notice": (
                "Video analysis samples selected frames. "
                "It is not a complete forensic examination."
            ),
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Video analysis failed: {exc}",
        )


@app.get("/api/history")
def history(limit: int = Query(default=50, ge=1, le=200)):
    return {
        "items": recent_scans(limit),
        "statistics": scan_statistics(),
    }


@app.get("/api/history/{scan_id}")
def history_detail(scan_id: int):
    result = get_scan(scan_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Investigation not found.",
        )

    return {
        "scan_id": scan_id,
        "result": result,
    }


@app.delete("/api/history/{scan_id}")
def remove_history_item(scan_id: int):
    if not delete_scan(scan_id):
        raise HTTPException(
            status_code=404,
            detail="Investigation not found.",
        )

    return {
        "deleted": True,
        "scan_id": scan_id,
    }


@app.delete("/api/history")
def remove_all_history():
    deleted = clear_history()

    return {
        "deleted_count": deleted,
    }


@app.get("/api/history/{scan_id}/report")
def download_report(scan_id: int):
    result = get_scan(scan_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Investigation not found.",
        )

    try:
        pdf_bytes = create_pdf_report(result)

        media_type = (
            "video"
            if isinstance(result.get("video_analysis"), dict)
            else "image"
        )

        report_filename = (
            f"AuthentiCam_{media_type}_report_{scan_id}.pdf"
        )

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="{report_filename}"'
                )
            },
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Report generation failed: {exc}",
        )
