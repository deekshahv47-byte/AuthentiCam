```jsx
import { useEffect, useMemo, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8001";
const PAGE_SIZE = 5;

// Safely read the first available property.
function firstDefined(object, keys, fallback = null) {
  for (const key of keys) {
    if (object?.[key] !== undefined && object?.[key] !== null) {
      return object[key];
    }
  }
  return fallback;
}

function formatScore(value) {
  if (value === null || value === undefined || value === "") {
    return "N/A";
  }

  const number = Number(value);

  if (!Number.isFinite(number)) {
    return "N/A";
  }

  const percentage = number <= 1 ? number * 100 : number;

  return percentage.toFixed(2) + "%";
}

function formatDuration(value) {
  if (value === null || value === undefined) return "N/A";

  const seconds = Number(value);

  if (!Number.isFinite(seconds)) return "N/A";

  return `${seconds.toFixed(2)} sec`;
}

function getVideoAnalysis(response) {
  return (
    response?.result?.video_analysis ||
    response?.video_analysis ||
    response?.result ||
    response
  );
}

function getFrameValue(frame, keys, fallback = null) {
  return firstDefined(frame, keys, fallback);
}

function getFrameScore(frame) {
  return getFrameValue(frame, [
    "fake_score",
    "image_fake_score",
    "fake_probability",
    "score",
  ]);
}

function getFrameNumber(frame, index) {
  return getFrameValue(
    frame,
    ["frame_index", "frame", "frame_number", "index"],
    index
  );
}

function getFrameTimestamp(frame) {
  return getFrameValue(frame, [
    "timestamp_seconds",
    "timestamp",
    "time_seconds",
    "time",
  ]);
}

function getFrameFaces(frame) {
  return (
    Number(
      getFrameValue(
        frame,
        ["face_count", "faces", "faces_detected"],
        0
      )
    ) || 0
  );
}

function getFrameLabel(frame, score) {
  return getFrameValue(
    frame,
    ["prediction", "label", "result", "screening_label", "status"],
    score === null || score === undefined
      ? "NOT ANALYZED"
      : "ANALYZED"
  );
}

function App() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [result, setResult] = useState(null);

  const [videoFile, setVideoFile] = useState(null);
  const [videoPreview, setVideoPreview] = useState("");
  const [videoResult, setVideoResult] = useState(null);
  const [sampleCount, setSampleCount] = useState(12);
  const [videoLoading, setVideoLoading] = useState(false);

  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [connected, setConnected] = useState(false);
  const [page, setPage] = useState("dashboard");

  const [searchTerm, setSearchTerm] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("ALL");
  const [sortOrder, setSortOrder] = useState("newest");
  const [currentPage, setCurrentPage] = useState(1);

  async function loadHistory() {
    try {
      const response = await fetch(`${API}/api/history`, {
        cache: "no-store",
      });

      if (!response.ok) {
        throw new Error("History unavailable");
      }

      const data = await response.json();
      setHistory(data.items || []);
    } catch (err) {
      console.error("History loading error:", err);
      setError(
        "Cannot connect to AuthentiCam API. Check that the backend is running."
      );
    }
  }

  async function checkAPI() {
    try {
      const response = await fetch(`${API}/api/health`, {
        method: "GET",
        cache: "no-store",
      });

      if (!response.ok) {
        throw new Error("API health check failed");
      }

      const data = await response.json();
      setConnected(data.status === "healthy");
    } catch (err) {
      console.error("AuthentiCam API connection:", err);
      setConnected(false);
    }
  }

  useEffect(() => {
    let cancelled = false;

    async function initializeApp() {
      const [healthResult, historyResult] = await Promise.allSettled([
        fetch(`${API}/api/health`, {
          method: "GET",
          cache: "no-store",
        }).then(async (response) => {
          if (!response.ok) {
            throw new Error("API health check failed");
          }
          return response.json();
        }),

        fetch(`${API}/api/history`, {
          cache: "no-store",
        }).then(async (response) => {
          if (!response.ok) {
            throw new Error("History unavailable");
          }
          return response.json();
        }),
      ]);

      if (cancelled) return;

      if (healthResult.status === "fulfilled") {
        setConnected(healthResult.value.status === "healthy");
      } else {
        setConnected(false);
        console.error(
          "AuthentiCam API connection:",
          healthResult.reason
        );
      }

      if (historyResult.status === "fulfilled") {
        setHistory(historyResult.value.items || []);
      } else {
        console.error(
          "History loading error:",
          historyResult.reason
        );
        setError(
          "Cannot connect to AuthentiCam API. Check that the backend is running."
        );
      }
    }

    initializeApp();

    const interval = setInterval(checkAPI, 5000);

    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, []);

  useEffect(() => {
    return () => {
      if (preview) URL.revokeObjectURL(preview);
      if (videoPreview) URL.revokeObjectURL(videoPreview);
    };
  }, [preview, videoPreview]);

  function selectFile(selected) {
    if (!selected) return;

    setFile(selected);
    setPreview(URL.createObjectURL(selected));
    setResult(null);
    setError("");
  }

  function selectVideo(selected) {
    if (!selected) return;

    setVideoFile(selected);
    setVideoPreview(URL.createObjectURL(selected));
    setVideoResult(null);
    setError("");
  }

  async function analyzeImage() {
    if (!file) {
      setError("Please select an image first.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const form = new FormData();
      form.append("file", file);

      const response = await fetch(
        `${API}/api/analyze/image?run_ai=true`,
        {
          method: "POST",
          body: form,
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Image analysis failed.");
      }

      setResult(data);
      await loadHistory();
    } catch (err) {
      setError(err.message || "Image analysis failed.");
    } finally {
      setLoading(false);
    }
  }

  async function analyzeVideo() {
    if (!videoFile) {
      setError("Please select a video first.");
      return;
    }

    setVideoLoading(true);
    setError("");
    setVideoResult(null);

    try {
      const form = new FormData();
      form.append("file", videoFile);

      const response = await fetch(
        `${API}/api/analyze/video?sample_count=${sampleCount}`,
        {
          method: "POST",
          body: form,
        }
      );

      const data = await response.json();

      if (!response.ok) {
        const message =
          typeof data.detail === "string"
            ? data.detail
            : JSON.stringify(data.detail || data);

        throw new Error(message || "Video analysis failed.");
      }

      setVideoResult(data);
      await loadHistory();
    } catch (err) {
      setError(err.message || "Video analysis failed.");
    } finally {
      setVideoLoading(false);
    }
  }

  async function downloadReport(scanId) {
    try {
      setError("");

      const response = await fetch(
        `${API}/api/history/${scanId}/report`
      );

      if (!response.ok) {
        throw new Error("Unable to generate forensic report.");
      }

      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");

      link.href = url;
      link.download = `AuthentiCam_Report_${scanId}.pdf`;

      document.body.appendChild(link);
      link.click();
      link.remove();

      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) {
      setError(err.message);
    }
  }

  function resetImageScan() {
    setFile(null);
    setPreview("");
    setResult(null);
    setError("");
  }

  function resetVideoScan() {
    setVideoFile(null);
    setVideoPreview("");
    setVideoResult(null);
    setError("");
  }

  function changePage(nextPage) {
    setPage(nextPage);
    setError("");

    if (nextPage === "history") {
      setCurrentPage(1);
      loadHistory();
    }
  }

  function resetHistoryFilters() {
    setSearchTerm("");
    setPriorityFilter("ALL");
    setSortOrder("newest");
    setCurrentPage(1);
  }

  const filteredHistory = useMemo(() => {
    return history
      .filter((item) => {
        const filename = (item.filename || "").toLowerCase();
        const search = searchTerm.trim().toLowerCase();

        return (
          filename.includes(search) ||
          String(item.id).includes(search)
        );
      })
      .filter((item) => {
        if (priorityFilter === "ALL") return true;

        return (
          (item.review_priority || "").toUpperCase() ===
          priorityFilter
        );
      })
      .sort((a, b) => {
        const dateA =
          new Date(a.created_at || 0).getTime() || 0;
        const dateB =
          new Date(b.created_at || 0).getTime() || 0;

        return sortOrder === "newest"
          ? dateB - dateA
          : dateA - dateB;
      });
  }, [history, searchTerm, priorityFilter, sortOrder]);

  const totalPages = Math.max(
    1,
    Math.ceil(filteredHistory.length / PAGE_SIZE)
  );

  const paginatedHistory = filteredHistory.slice(
    (currentPage - 1) * PAGE_SIZE,
    currentPage * PAGE_SIZE
  );

  const details = result?.result;
  const deepfake = details?.deepfake_model;

  const uniqueFiles = new Set(
    history.map((item) => item.sha256).filter(Boolean)
  ).size;

  // Video response normalization.
  const videoData = videoResult
    ? getVideoAnalysis(videoResult)
    : null;

  const videoMetadata =
    videoData?.video_metadata ||
    videoData?.metadata ||
    videoData?.video_info ||
    videoData ||
    {};

  // The API returns frames as an array.
  const videoFrames = firstDefined(
    videoData,
    ["frames", "frame_results", "samples"],
    []
  );

  const safeFrames = Array.isArray(videoFrames)
    ? videoFrames
    : [];

  const videoModel =
    videoData?.model ||
    videoData?.model_info ||
    videoData?.deepfake_model ||
    {};

  const meanVideoScore = firstDefined(
    videoData,
    ["mean_frame_fake_score", "mean_fake_score", "mean_score"],
    null
  );

  const maximumVideoScore = firstDefined(
    videoData,
    [
      "maximum_frame_fake_score",
      "max_frame_fake_score",
      "maximum_fake_score",
      "max_score",
    ],
    null
  );

  const videoLabel = firstDefined(
    videoData,
    ["screening_label", "label", "result_label"],
    "ANALYSIS COMPLETE"
  );

  const videoPriority = firstDefined(
    videoData,
    ["review_priority", "priority"],
    null
  );

  // Review score is not currently included in the video API response.
  const videoReviewScore = firstDefined(
    videoData,
    ["review_score"],
    null
  );

  const videoFaceFrames = firstDefined(
    videoData,
    ["frames_with_faces", "face_frames_count"],
    safeFrames.filter((frame) => getFrameFaces(frame) > 0).length
  );

  const videoModelName = firstDefined(
    videoModel,
    ["model_id", "model_name", "name", "model"],
    firstDefined(videoData, ["model_id", "model_name"], "Not provided")
  );

  const videoModelRevision = firstDefined(
    videoModel,
    ["revision", "model_revision"],
    firstDefined(videoData, ["model_revision", "revision"], "Not provided")
  );

  const videoDuration = firstDefined(
    videoMetadata,
    ["duration_seconds", "duration"],
    null
  );

  const videoFps = firstDefined(
    videoMetadata,
    ["fps", "frame_rate", "frame_rate_fps"],
    null
  );

  const videoWidth = firstDefined(videoMetadata, ["width"], null);
  const videoHeight = firstDefined(videoMetadata, ["height"], null);

  // FIX: The backend returns total_frames_reported.
  const videoTotalFrames = firstDefined(
    videoMetadata,
    [
      "total_frames_reported",
      "total_frames",
      "frame_count",
      "total_frame_count",
    ],
    null
  );

  const videoFilename = firstDefined(
    videoData,
    ["filename", "file_name"],
    videoFile?.name || "Video file"
  );

  const videoHash = firstDefined(
    videoData,
    ["sha256", "file_sha256"],
    null
  );

  const videoSampleCount = firstDefined(
    videoData,
    ["sampled_frames", "sample_count", "frames_sampled"],
    safeFrames.length
  );

  const videoScanId =
    videoResult?.scan_id ??
    videoResult?.id ??
    videoResult?.result?.scan_id ??
    null;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">A</div>
          <div>
            <h2>AuthentiCam</h2>
            <span>MEDIA INTELLIGENCE</span>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <button
          className={
            page === "dashboard" ? "nav-item active" : "nav-item"
          }
          onClick={() => changePage("dashboard")}
        >
          <span>▦</span> Dashboard
        </button>

        <button
          className={
            page === "history" ? "nav-item active" : "nav-item"
          }
          onClick={() => changePage("history")}
        >
          <span>◷</span> Scan history
        </button>

        <div className="sidebar-bottom">
          <div className="connection-card">
            <span
              className={
                connected ? "status-dot" : "status-dot offline"
              }
            />
            <div>
              <strong>
                {connected ? "API Connected" : "API Offline"}
              </strong>
              <small>
                {connected
                  ? "All systems operational"
                  : "Check backend server"}
              </small>
            </div>
          </div>

          <p className="sidebar-version">
            AUTHENTICAM · VERSION 1.0
          </p>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <span className="eyebrow">
              MEDIA FORENSICS PLATFORM
            </span>
            <h1>
              {page === "dashboard" ? "Analysis Dashboard" : "Scan History"}
            </h1>
          </div>

          <div className="topbar-right">
            <span className="live-indicator">
              <i />
              SYSTEM {connected ? "ONLINE" : "OFFLINE"}
            </span>
            <div className="avatar">A</div>
          </div>
        </header>

        {page === "dashboard" ? (
          <>
            <section className="welcome">
              <div>
                <span className="eyebrow">
                  WELCOME TO AUTHENTICAM
                </span>
                <h2>See beyond what meets the eye.</h2>
                <p>
                  Screen images and videos for forensic signals and
                  manipulated-media indicators with AI-assisted analysis.
                </p>
              </div>
              <div className="welcome-art">◈</div>
            </section>

            <section className="stats-grid">
              <div className="stat-card">
                <span className="stat-icon">◉</span>
                <span className="stat-label">TOTAL SCANS</span>
                <strong>{history.length}</strong>
                <small>Recorded analyses</small>
              </div>

              <div className="stat-card">
                <span className="stat-icon">◇</span>
                <span className="stat-label">UNIQUE FILES</span>
                <strong>{uniqueFiles}</strong>
                <small>Distinct file hashes</small>
              </div>

              <div className="stat-card">
                <span className="stat-icon">✓</span>
                <span className="stat-label">API STATUS</span>
                <strong
                  className={connected ? "healthy-text" : "offline-text"}
                >
                  {connected ? "Healthy" : "Offline"}
                </strong>
                <small>Backend connection</small>
              </div>
            </section>

            <section className="workspace">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">IMAGE FORENSICS</span>
                  <h2>Analyze your media</h2>
                </div>
                <span className="secure-tag">⌑ SECURE PROCESSING</span>
              </div>

              <div className="upload-panel">
                <div className="upload-area">
                  {!preview ? (
                    <label className="dropzone">
                      <input
                        type="file"
                        accept="image/jpeg,image/png,image/webp"
                        onChange={(e) => selectFile(e.target.files[0])}
                      />
                      <div className="upload-icon">↑</div>
                      <h3>Upload an image to analyze</h3>
                      <p>
                        Choose an image from your device to begin screening.
                      </p>
                      <span className="browse-button">Choose image</span>
                      <small>
                        Supported image formats · JPG, PNG, WEBP
                      </small>
                    </label>
                  ) : (
                    <div className="preview-box">
                      <img src={preview} alt="Selected image preview" />
                      <div className="preview-info">
                        <strong>{file?.name}</strong>
                        <span>
                          {file ? (file.size / 1024).toFixed(1) : "0"} KB
                        </span>
                        <button
                          className="text-button"
                          onClick={resetImageScan}
                        >
                          Remove image
                        </button>
                      </div>
                    </div>
                  )}
                </div>

                <div className="analysis-info">
                  <span className="eyebrow">ANALYSIS ENGINE</span>
                  <h3>AI-assisted image screening</h3>
                  <p>
                    Evaluates image properties and, when a face is detected,
                    runs the configured deepfake screening model.
                  </p>

                  <div className="feature-line">
                    <span>✓</span> Image metadata inspection
                  </div>
                  <div className="feature-line">
                    <span>✓</span> Error-level analysis (ELA)
                  </div>
                  <div className="feature-line">
                    <span>✓</span> Pixel and texture measurements
                  </div>
                  <div className="feature-line">
                    <span>✓</span> Face deepfake screening
                  </div>

                  <button
                    className="analyze-button"
                    disabled={!file || loading || !connected}
                    onClick={analyzeImage}
                  >
                    {loading ? "Analyzing image..." : "✦  Start image analysis"}
                  </button>

                  {!connected && (
                    <small className="loading-note">
                      Waiting for backend connection...
                    </small>
                  )}

                  {loading && (
                    <small className="loading-note">
                      Please wait while the analysis runs.
                    </small>
                  )}
                </div>
              </div>

              {details && (
                <section className="result-panel">
                  <div className="section-heading">
                    <div>
                      <span className="eyebrow">
                        ANALYSIS COMPLETE · SCAN #{result.scan_id}
                      </span>
                      <h2>Forensic screening results</h2>
                    </div>
                    <span className="priority-tag">
                      {details.review_priority} PRIORITY
                    </span>
                  </div>

                  <div className="result-grid">
                    <div className="result-card">
                      <span className="stat-label">REVIEW SCORE</span>
                      <strong>{details.review_score}</strong>
                      <small>Heuristic screening score</small>
                    </div>

                    <div className="result-card">
                      <span className="stat-label">IMAGE DIMENSIONS</span>
                      <strong>
                        {details.width} × {details.height}
                      </strong>
                      <small>
                        {details.image_format} · {details.mode}
                      </small>
                    </div>

                    <div className="result-card">
                      <span className="stat-label">FACE SCREENING</span>
                      <strong>{deepfake?.face_count ?? "N/A"}</strong>
                      <small>{deepfake?.status || "Not available"}</small>
                    </div>
                  </div>

                  {deepfake?.image_fake_score != null && (
                    <div className="metric-row">
                      <span>Model fake score</span>
                      <strong>
                        {(deepfake.image_fake_score * 100).toFixed(2)}%
                      </strong>
                    </div>
                  )}

                  <h3 className="subheading">Forensic findings</h3>

                  <div className="findings-list">
                    {(details.findings || []).map((finding, index) => (
                      <div className="finding" key={index}>
                        <div>
                          <strong>{finding.name}</strong>
                          <p>{finding.explanation}</p>
                        </div>
                        <span>{finding.status}</span>
                      </div>
                    ))}
                  </div>

                  <p className="disclaimer">{details.disclaimer}</p>

                  <button
                    className="analyze-button"
                    onClick={() => downloadReport(result.scan_id)}
                  >
                    ↓ Download PDF Forensic Report
                  </button>
                </section>
              )}
            </section>

            <section className="workspace video-workspace">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">VIDEO FORENSICS</span>
                  <h2>Analyze a video</h2>
                  <p className="history-subtitle">
                    Submit a video for frame-sampled forensic screening.
                  </p>
                </div>
                <span className="secure-tag">⌑ FRAME ANALYSIS</span>
              </div>

              <div className="video-upload-panel">
                <div className="video-upload-area">
                  {!videoPreview ? (
                    <label className="dropzone video-dropzone">
                      <input
                        type="file"
                        accept="video/mp4,video/quicktime,video/x-msvideo,video/webm,video/*"
                        onChange={(e) => selectVideo(e.target.files[0])}
                      />
                      <div className="upload-icon">▶</div>
                      <h3>Upload a video to analyze</h3>
                      <p>Select a video file from your device.</p>
                      <span className="browse-button">Choose video</span>
                      <small>
                        Supported formats depend on backend decoder support.
                      </small>
                    </label>
                  ) : (
                    <div className="video-preview-box">
                      <video src={videoPreview} controls />
                      <div className="preview-info">
                        <strong>{videoFile?.name}</strong>
                        <span>
                          {videoFile
                            ? (videoFile.size / (1024 * 1024)).toFixed(2)
                            : "0"}{" "}
                          MB
                        </span>
                        <button
                          className="text-button"
                          onClick={resetVideoScan}
                        >
                          Remove video
                        </button>
                      </div>
                    </div>
                  )}
                </div>

                <div className="analysis-info">
                  <span className="eyebrow">VIDEO ANALYSIS ENGINE</span>
                  <h3>Frame-based screening</h3>
                  <p>
                    The backend samples frames from your video and returns
                    its available forensic analysis results.
                  </p>

                  <label className="sample-count-label" htmlFor="sampleCount">
                    Frames to sample: <strong>{sampleCount}</strong>
                  </label>

                  <input
                    id="sampleCount"
                    className="sample-count-slider"
                    type="range"
                    min="4"
                    max="24"
                    step="1"
                    value={sampleCount}
                    onChange={(e) =>
                      setSampleCount(Number(e.target.value))
                    }
                  />

                  <div className="sample-count-range">
                    <span>4 frames</span>
                    <span>24 frames</span>
                  </div>

                  <button
                    className="analyze-button"
                    disabled={!videoFile || videoLoading || !connected}
                    onClick={analyzeVideo}
                  >
                    {videoLoading
                      ? "Analyzing video..."
                      : "▶  Start video analysis"}
                  </button>

                  {videoLoading && (
                    <small className="loading-note">
                      Video analysis is running. Larger files may take longer.
                    </small>
                  )}

                  {!connected && (
                    <small className="loading-note">
                      Waiting for backend connection...
                    </small>
                  )}
                </div>
              </div>

              {videoResult && (
                <section className="result-panel video-result-panel">
                  <div className="section-heading">
                    <div>
                      <span className="eyebrow">
                        VIDEO ANALYSIS COMPLETE
                        {videoScanId != null ? ` · SCAN #${videoScanId}` : ""}
                      </span>
                      <h2>Video investigation overview</h2>
                    </div>
                    <span className="priority-tag">
                      {videoPriority || "SCREENING"}
                    </span>
                  </div>

                  <div className="video-result-banner">
                    <div>
                      <span className="eyebrow">SCREENING OUTCOME</span>
                      <h3>{String(videoLabel).replaceAll("_", " ")}</h3>
                      <p>
                        This is a model-assisted screening result. It is not
                        a determination of authenticity.
                      </p>
                    </div>
                    <div className="video-result-symbol">▶</div>
                  </div>

                  <h3 className="subheading">Video metadata</h3>

                  <div className="video-metadata-grid">
                    <div className="video-metadata-card">
                      <span>FILE NAME</span>
                      <strong title={videoFilename}>{videoFilename}</strong>
                    </div>

                    <div className="video-metadata-card">
                      <span>DURATION</span>
                      <strong>{formatDuration(videoDuration)}</strong>
                    </div>

                    <div className="video-metadata-card">
                      <span>FRAME RATE</span>
                      <strong>
                        {videoFps != null
                          ? `${Number(videoFps).toFixed(2)} FPS`
                          : "N/A"}
                      </strong>
                    </div>

                    <div className="video-metadata-card">
                      <span>RESOLUTION</span>
                      <strong>
                        {videoWidth != null && videoHeight != null
                          ? `${videoWidth} × ${videoHeight}`
                          : "N/A"}
                      </strong>
                    </div>

                    <div className="video-metadata-card">
                      <span>TOTAL FRAMES</span>
                      <strong>{videoTotalFrames ?? "N/A"}</strong>
                    </div>

                    <div className="video-metadata-card">
                      <span>SAMPLED FRAMES</span>
                      <strong>{videoSampleCount ?? "N/A"}</strong>
                    </div>

                    <div className="video-metadata-card">
                      <span>FRAMES WITH FACES</span>
                      <strong>{videoFaceFrames}</strong>
                    </div>

                    <div className="video-metadata-card">
                      <span>REVIEW SCORE</span>
                      <strong>
                        {videoReviewScore != null
                          ? `${videoReviewScore}/100`
                          : "N/A"}
                      </strong>
                      <small>Heuristic triage score</small>
                    </div>
                  </div>

                  <h3 className="subheading">Model screening metrics</h3>

                  <div className="video-metrics-grid">
                    <div className="video-metric-card">
                      <span>MEAN FRAME FAKE SCORE</span>
                      <strong>{formatScore(meanVideoScore)}</strong>
                      <small>Average across analyzed frames</small>
                    </div>

                    <div className="video-metric-card">
                      <span>MAXIMUM FRAME FAKE SCORE</span>
                      <strong>{formatScore(maximumVideoScore)}</strong>
                      <small>Highest score among analyzed frames</small>
                    </div>
                  </div>

                  <p className="metric-explanation">
                    These are uncalibrated model screening scores, not
                    real-world probabilities. Frames without detected faces
                    may not have a model score.
                  </p>

                  <h3 className="subheading">Sampled-frame timeline</h3>

                  {safeFrames.length > 0 ? (
                    <div className="frame-timeline">
                      {safeFrames.map((frame, index) => {
                        const score = getFrameScore(frame);
                        const faces = getFrameFaces(frame);
                        const frameNumber = getFrameNumber(frame, index);
                        const timestamp = getFrameTimestamp(frame);
                        const label = getFrameLabel(frame, score);

                        const hasScore =
                          score !== null &&
                          score !== undefined &&
                          Number.isFinite(Number(score));

                        const actualStatus = String(
                          frame.status || ""
                        ).toUpperCase();

                        return (
                          <div
                            className={`frame-card ${
                              hasScore
                                ? "frame-analyzed"
                                : "frame-no-face"
                            }`}
                            key={`${frameNumber}-${index}`}
                          >
                            <div className="frame-card-top">
                              <strong>FRAME {frameNumber}</strong>
                              <span
                                className={
                                  hasScore
                                    ? "frame-status analyzed"
                                    : "frame-status unavailable"
                                }
                              >
                                {actualStatus === "NO_FACE_DETECTED"
                                  ? "NO FACE"
                                  : hasScore
                                    ? "ANALYZED"
                                    : "NO SCORE"}
                              </span>
                            </div>

                            <div className="frame-time">
                              {timestamp != null
                                ? `${Number(timestamp).toFixed(3)} sec`
                                : "Time unavailable"}
                            </div>

                            <div className="frame-card-metrics">
                              <div>
                                <span>FACES</span>
                                <strong>{faces}</strong>
                              </div>
                              <div>
                                <span>FAKE SCORE</span>
                                <strong>
                                  {hasScore ? formatScore(score) : "N/A"}
                                </strong>
                              </div>
                            </div>

                            {hasScore && (
                              <div className="frame-score-track">
                                <div
                                  className="frame-score-fill"
                                  style={{
                                    width: `${Math.min(
                                      100,
                                      Math.max(
                                        0,
                                        Number(score) <= 1
                                          ? Number(score) * 100
                                          : Number(score)
                                      )
                                    )}%`,
                                  }}
                                />
                              </div>
                            )}

                            <small className="frame-label">
                              {String(label).replaceAll("_", " ")}
                            </small>
                          </div>
                        );
                      })}
                    </div>
                  ) : (
                    <p className="empty-state">
                      No sampled-frame details were returned by the
                      analysis endpoint.
                    </p>
                  )}

                  <div className="video-model-info">
                    <h3>Model information</h3>
                    <div className="model-info-row">
                      <span>Model</span>
                      <strong>{videoModelName}</strong>
                    </div>
                    <div className="model-info-row">
                      <span>Revision</span>
                      <strong className="revision-value">
                        {videoModelRevision}
                      </strong>
                    </div>
                  </div>

                  {videoHash && (
                    <div className="video-hash">
                      <span>SHA-256 FILE FINGERPRINT</span>
                      <code>{videoHash}</code>
                    </div>
                  )}

                  <details className="raw-response">
                    <summary>View raw technical API response</summary>
                    <pre className="video-json-result">
                      {JSON.stringify(videoResult, null, 2)}
                    </pre>
                  </details>

                  {videoScanId != null && (
                    <button
                      className="analyze-button"
                      onClick={() => downloadReport(videoScanId)}
                    >
                      ↓ Download PDF Forensic Report
                    </button>
                  )}

                  <p className="disclaimer">
                    Sampled-frame face-manipulation screening only. Sparse
                    frame sampling can miss events. Model scores are
                    uncalibrated and do not establish whether a video is
                    authentic, manipulated, or AI-generated. Seek expert
                    review for consequential decisions.
                  </p>
                </section>
              )}
            </section>

            {error && <div className="error-message">{error}</div>}
          </>
        ) : (
          <section className="history-panel">
            <div className="section-heading">
              <div>
                <span className="eyebrow">YOUR ANALYSIS RECORDS</span>
                <h2>Recent scans</h2>
                <p className="history-subtitle">
                  Search, organize and download your forensic reports.
                </p>
              </div>

              <button className="refresh-button" onClick={loadHistory}>
                ↻ Refresh
              </button>
            </div>

            {error && <div className="error-message">{error}</div>}

            <div className="history-controls">
              <input
                type="search"
                placeholder="Search filename or scan ID..."
                value={searchTerm}
                onChange={(e) => {
                  setSearchTerm(e.target.value);
                  setCurrentPage(1);
                }}
              />

              <select
                value={priorityFilter}
                onChange={(e) => {
                  setPriorityFilter(e.target.value);
                  setCurrentPage(1);
                }}
              >
                <option value="ALL">All priorities</option>
                <option value="LOW">Low priority</option>
                <option value="MODERATE">Moderate priority</option>
                <option value="HIGH">High priority</option>
              </select>

              <select
                value={sortOrder}
                onChange={(e) => {
                  setSortOrder(e.target.value);
                  setCurrentPage(1);
                }}
              >
                <option value="newest">Newest first</option>
                <option value="oldest">Oldest first</option>
              </select>

              <button
                className="refresh-button"
                onClick={resetHistoryFilters}
              >
                Clear filters
              </button>
            </div>

            <div className="history-summary">
              <span>
                <strong>{filteredHistory.length}</strong> matching scans
              </span>
              <span>
                <strong>{history.length}</strong> total records
              </span>
            </div>

            {history.length === 0 ? (
              <p className="empty-state">
                No scan records found. Analyze an image or video to get
                started.
              </p>
            ) : filteredHistory.length === 0 ? (
              <p className="empty-state">
                No scans match your search or selected filter.
              </p>
            ) : (
              <>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>SCAN ID</th>
                        <th>FILE NAME</th>
                        <th>PRIORITY</th>
                        <th>SCORE</th>
                        <th>DATE</th>
                        <th>REPORT</th>
                      </tr>
                    </thead>

                    <tbody>
                      {paginatedHistory.map((item) => (
                        <tr key={item.id}>
                          <td>#{item.id}</td>

                          <td title={item.filename}>
                            {item.filename || "Unknown file"}
                          </td>

                          <td>
                            <span
                              className={`table-priority ${
                                (item.review_priority || "").toLowerCase()
                              }`}
                            >
                              {item.review_priority || "N/A"}
                            </span>
                          </td>

                          <td>{item.review_score ?? "N/A"}</td>

                          <td>
                            {item.created_at
                              ? new Date(
                                  item.created_at
                                ).toLocaleString()
                              : "N/A"}
                          </td>

                          <td>
                            <button
                              className="refresh-button"
                              onClick={() => downloadReport(item.id)}
                              title={`Download report for scan ${item.id}`}
                            >
                              ↓ PDF
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="pagination">
                  <span>
                    Showing {(currentPage - 1) * PAGE_SIZE + 1}
                    {" – "}
                    {Math.min(
                      currentPage * PAGE_SIZE,
                      filteredHistory.length
                    )}
                    {" of "}
                    {filteredHistory.length} scans
                  </span>

                  <div className="pagination-actions">
                    <button
                      className="refresh-button"
                      disabled={currentPage === 1}
                      onClick={() =>
                        setCurrentPage((p) => Math.max(1, p - 1))
                      }
                    >
                      ← Previous
                    </button>

                    <strong>
                      {currentPage} / {totalPages}
                    </strong>

                    <button
                      className="refresh-button"
                      disabled={currentPage >= totalPages}
                      onClick={() =>
                        setCurrentPage((p) =>
                          Math.min(totalPages, p + 1)
                        )
                      }
                    >
                      Next →
                    </button>
                  </div>
                </div>
              </>
            )}
          </section>
        )}

        <footer className="footer">
          <span>
            © 2026 AuthentiCam · Media forensics & AI screening
          </span>
          <span>Built for responsible media verification</span>
        </footer>
      </main>
    </div>
  );
}

export default App;
```