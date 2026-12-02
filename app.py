from __future__ import annotations

from io import BytesIO
import json

import pandas as pd
import streamlit as st
from PIL import Image

from authenticam.analyzer import analyze_image
from authenticam.database import (initialize_db, save_scan, recent_scans, get_scan,
                                  delete_scan, clear_history, scan_statistics)
from authenticam.report import create_pdf_report
from authenticam.deepfake_model import load_deepfake_model, predict_face_deepfake, MODEL_CARD_URL, MODEL_REVISION
from authenticam.video import analyze_video_bytes

st.set_page_config(page_title="AuthentiCam | Media Intelligence Lab", page_icon="🔎", layout="wide")

@st.cache_resource(show_spinner=False)
def get_cached_deepfake_model():
    return load_deepfake_model()

initialize_db()

st.markdown("""
<style>
.stApp { background: #0b1220; color: #e8eef8; }
[data-testid="stSidebar"] { background: #111c2e; }
.hero { padding: 1.4rem 1.6rem; border: 1px solid #263750; border-radius: 18px;
        background: linear-gradient(120deg,#14243b,#101827); margin-bottom: 1rem; }
.hero h1 { margin: 0; color: #f4f8ff; font-size: 2.25rem; letter-spacing: .04em; }
.hero p { color: #a9bad1; margin-bottom: 0; }
div[data-testid="stMetric"] { background:#121f33; border:1px solid #263750; padding:12px; border-radius:12px; }
.small-muted { color:#a9bad1; font-size:.88rem; }
</style>
""", unsafe_allow_html=True)
st.markdown("""
<div class="hero"><h1>🔎 AUTHENTICAM</h1>
<p>Media forensics workspace · Face deepfake screening · Evidence-aware reporting</p></div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.title("AUTHENTICAM")
    page = st.radio("Workspace", ["Overview", "Analyze image", "Analyze video", "Scan history", "Model & validation", "About"])
    st.divider()
    stats = scan_statistics()
    st.metric("Saved investigations", stats["total"])
    st.caption("Local-first demo · Model weights downloaded on first AI inference")


def model_or_error():
    try:
        return get_cached_deepfake_model(), None
    except Exception as exc:
        return None, f"Model load failed: {exc}"


def show_image_result(result: dict, ela_preview):
    st.subheader("Investigation result")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Review priority", result["review_priority"])
    c2.metric("Triage score", f'{result["review_score"]}/100')
    c3.metric("Format", result["image_format"])
    c4.metric("Dimensions", f'{result["width"]} × {result["height"]}')
    st.caption("The forensic triage score is rule-based and is not a manipulation probability.")
    tabs = st.tabs(["AI face model", "Forensic findings", "Visual analysis", "Metadata", "Evidence report"])
    ai = result.get("deepfake_model", {})
    with tabs[0]:
        if ai.get("status") == "ANALYZED":
            a, b, c = st.columns(3)
            a.metric("Model screening label", ai["prediction"])
            b.metric("Mean fake-class score", f'{ai["image_fake_score"]:.3f}')
            c.metric("Faces analyzed", ai["face_count"])
            st.dataframe(pd.DataFrame(ai["faces"]), use_container_width=True, hide_index=True)
            st.caption(f'Checkpoint revision: {ai["model_revision"]}')
            st.markdown(f'[Model card]({ai["model_card_url"]})')
        elif ai.get("status") == "NO_FACE_DETECTED":
            st.info("No face detected. The face classifier was not run; image-level forensic checks are still available.")
        elif ai.get("status") == "MODEL_UNAVAILABLE":
            st.error("The pretrained model was unavailable. Forensic analysis still completed.")
            st.code(ai.get("error", "Unknown error"))
        else:
            st.info(ai.get("notice", "AI model was not run."))
        st.warning("A REAL-LIKE result does not prove authenticity. A FAKE-LIKE result is a review signal, not proof of manipulation. Scores are not calibrated real-world probabilities.")
    with tabs[1]:
        for finding in result["findings"]:
            with st.container(border=True):
                st.markdown(f'**{finding["name"]}** · `{finding["status"]}`')
                st.write(finding["explanation"])
                st.caption(finding["value"])
    with tabs[2]:
        st.image(ela_preview, caption="ELA-style recompression difference (contrast enhanced; not proof of editing)", use_container_width=True)
        st.json(result["metrics"])
    with tabs[3]:
        st.json(result["metadata"] or {"message": "No readable EXIF metadata."})
        st.markdown("**SHA-256**")
        st.code(result["sha256"])
    with tabs[4]:
        st.download_button("Download PDF report", create_pdf_report(result), "authenticam_image_report.pdf", "application/pdf", type="primary")
        st.download_button("Download JSON evidence record", json.dumps(result, indent=2), "authenticam_image_analysis.json", "application/json")
        st.caption("Keep the original media file separately. A hash helps identify byte-identical copies; it does not prove provenance.")


if page == "Overview":
    stats = scan_statistics()
    st.subheader("Investigation overview")
    a, b, c = st.columns(3)
    a.metric("Total scans", stats["total"])
    b.metric("High-priority reviews", stats["high_priority"])
    c.metric("Unique file hashes", stats["unique_files"])
    st.markdown("### What this platform combines")
    left, right = st.columns(2)
    with left:
        st.markdown("**Classical media forensics**")
        st.write("SHA-256 fingerprinting, EXIF inspection, JPEG recompression-difference visualization and image statistics.")
    with right:
        st.markdown("**Learned deepfake screening**")
        st.write("Pinned EfficientNet-B0 checkpoint trained on FaceForensics++ C23 for face-manipulation screening.")
    st.info("Start with Analyze image or Analyze video. The AI checkpoint is downloaded the first time you run inference.")
    st.warning("Research/education prototype. Not a certified forensic tool and not suitable as sole evidence for consequential decisions.")

elif page == "Analyze image":
    st.subheader("Image investigation")
    st.warning("The learned model analyzes detected face crops only. It does not classify arbitrary objects or prove that the entire image is genuine or fake.")
    run_ai = st.checkbox("Run pretrained face deepfake model", value=True, help="First use downloads the pinned checkpoint from Hugging Face.")
    upload = st.file_uploader("Choose an image", type=["jpg", "jpeg", "png", "webp", "bmp", "tiff"], help="20 MB maximum; 30 megapixels maximum.")
    if upload:
        raw = upload.getvalue()
        try:
            preview = Image.open(BytesIO(raw))
            l, r = st.columns([1, 1.25])
            with l:
                st.image(preview, caption=upload.name, use_container_width=True)
                st.caption(f"{len(raw)/1024:.1f} KB · {preview.width} × {preview.height}")
            with r:
                if st.button("Run image investigation", type="primary", use_container_width=True):
                    with st.spinner("Running image forensics and model inference..."):
                        result, ela = analyze_image(raw, upload.name)
                        data = result.to_dict()
                        if run_ai:
                            loaded, error = model_or_error()
                            if error:
                                data["deepfake_model"] = {"status":"MODEL_UNAVAILABLE", "error":error,
                                    "model_id":"Xicor9/efficientnet-b0-ffpp-c23", "model_revision":MODEL_REVISION,
                                    "model_card_url":MODEL_CARD_URL}
                            else:
                                model, device = loaded
                                data["deepfake_model"] = predict_face_deepfake(preview, model, device)
                        else:
                            data["deepfake_model"] = {"status":"SKIPPED", "notice":"AI model inference was disabled by user."}
                        scan_id = save_scan(data)
                        st.session_state["last_image_result"] = data
                        st.session_state["last_image_ela"] = ela
                        st.session_state["last_scan_id"] = scan_id
                        st.success(f"Saved investigation #{scan_id}")
        except Exception as exc:
            st.error(str(exc))
    if st.session_state.get("last_image_result"):
        st.divider()
        show_image_result(st.session_state["last_image_result"], st.session_state["last_image_ela"])

elif page == "Analyze video":
    st.subheader("Video frame screening")
    st.warning("Video analysis samples up to 12 frames and checks detected faces. It can miss manipulations between sampled frames and is not a complete video forensic examination.")
    video = st.file_uploader("Choose a video", type=["mp4", "mov", "avi", "mkv", "webm"], help="200 MB maximum. H.264 MP4 is recommended.")
    sample_count = st.slider("Frames to sample", 4, 24, 12)
    if video and st.button("Analyze sampled video frames", type="primary"):
        loaded, error = model_or_error()
        if error:
            st.error(error)
        else:
            model, device = loaded
            try:
                with st.spinner("Decoding video and screening sampled frames..."):
                    report = analyze_video_bytes(video.getvalue(), video.name, model, device, sample_count=sample_count)
                    scan_id = save_scan({
                        "filename": report["filename"], "sha256": report["sha256"],
                        "review_priority": "MODERATE" if report["status"] == "ANALYZED" else "LOW",
                        "review_score": int((report["maximum_frame_fake_score"] or 0) * 100),
                        "disclaimer": report["notice"], "video_analysis": report,
                        "metadata": {}, "metrics": {}, "findings": [],
                        "image_format": "VIDEO", "width": report["width"], "height": report["height"],
                    })
                    st.session_state["last_video_result"] = report
                    st.success(f"Video investigation saved as #{scan_id}")
            except Exception as exc:
                st.error(str(exc))
    report = st.session_state.get("last_video_result")
    if report:
        a,b,c,d = st.columns(4)
        a.metric("Screening", report["screening_label"] or "No faces")
        b.metric("Frames sampled", report["sampled_frames"])
        c.metric("Frames with faces", report["frames_with_faces"])
        d.metric("Max frame score", f'{report["maximum_frame_fake_score"]:.3f}' if report["maximum_frame_fake_score"] is not None else "N/A")
        st.json({k:v for k,v in report.items() if k != "frames"})
        st.dataframe(pd.DataFrame(report["frames"]), use_container_width=True, hide_index=True)
        st.download_button("Download video analysis JSON", json.dumps(report, indent=2), "authenticam_video_report.json", "application/json")
        st.info(report["notice"])

elif page == "Scan history":
    st.subheader("Investigation history")
    rows = recent_scans(limit=200)
    if rows:
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button("Export history CSV", df.to_csv(index=False).encode("utf-8"), "authenticam_history.csv", "text/csv")
        selected_id = st.number_input("Investigation ID to inspect or delete", min_value=1, step=1)
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Load selected investigation"):
                st.session_state["selected_history"] = get_scan(int(selected_id))
        with col2:
            if st.button("Delete selected investigation"):
                if delete_scan(int(selected_id)):
                    st.success("Investigation deleted.")
                    st.rerun()
                else:
                    st.error("Investigation ID not found.")
        if st.session_state.get("selected_history"):
            st.json(st.session_state["selected_history"])
        if st.button("Clear all local history", type="secondary"):
            st.session_state["confirm_clear_history"] = True
        if st.session_state.get("confirm_clear_history"):
            st.warning("This permanently deletes all saved scan records from the local SQLite database.")
            if st.button("Confirm clear history", type="primary"):
                clear_history()
                st.session_state["confirm_clear_history"] = False
                st.success("History cleared.")
                st.rerun()
    else:
        st.info("No investigations saved yet.")

elif page == "Model & validation":
    st.subheader("Pretrained model card and validation")
    st.markdown(f"**Checkpoint:** `Xicor9/efficientnet-b0-ffpp-c23`  ")
    st.markdown(f"**Pinned revision:** `{MODEL_REVISION}`  ")
    st.markdown(f"**Model card:** [{MODEL_CARD_URL}]({MODEL_CARD_URL})")
    st.markdown("**Documented task:** FaceForensics++ C23 face manipulation classification, labels 0=Real and 1=Fake.")
    st.markdown("**Upstream-reported frame metrics:** ROC-AUC 0.933, AP 0.898, accuracy 0.852, F1 0.843. These are model-card claims and have not been independently reproduced in this app environment.")
    st.markdown("**Validation procedure:** use a held-out dataset with source identities/videos separated from training; include at least one real and one fake sample; report confusion matrix, precision, recall, F1, ROC-AUC and average precision.")
    st.code("python scripts/evaluate_model.py --data evaluation_data --threshold 0.5")
    st.warning("The upstream repository metadata and model-card usage statement need license review before commercial use. This integration is for research and education only.")

else:
    st.subheader("About AuthentiCam")
    st.markdown("""
    **Included capabilities**
    - Image file validation, SHA-256 fingerprinting and EXIF metadata extraction.
    - JPEG recompression-difference visualization and basic image statistics.
    - Pinned EfficientNet-B0 face-manipulation screening model.
    - Multiple face-crop scoring and sampled-frame video screening.
    - SQLite investigation history, deletion, CSV export and PDF/JSON reports.
    - Independent evaluation script, automated tests, Docker support and model documentation.

    **Known limitations**
    - Haar-cascade face detection can miss faces or return false detections.
    - The checkpoint was trained on FaceForensics++ C23 and may not generalize to newer generators, different datasets or heavy compression.
    - The score is uncalibrated and threshold 0.5 is only a demo threshold.
    - This is not a certified forensic product, identity verification system or legal evidence service.
    """)
