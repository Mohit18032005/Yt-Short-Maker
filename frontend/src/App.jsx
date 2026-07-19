import React, { useState, useEffect, useRef } from "react";
import { 
  Video, 
  Upload, 
  Sparkles, 
  CheckCircle, 
  Play, 
  Download, 
  AlertCircle,
  FileVideo,
  Clock,
  ExternalLink
} from "lucide-react";

function Youtube({ size = 24, ...props }) {
  return (
    <svg 
      viewBox="0 0 24 24" 
      width={size} 
      height={size} 
      stroke="currentColor" 
      strokeWidth="2" 
      fill="none" 
      strokeLinecap="round" 
      strokeLinejoin="round" 
      {...props}
    >
      <path d="M22.54 6.42a2.78 2.78 0 0 0-1.94-2C18.88 4 12 4 12 4s-6.88 0-8.6.46a2.78 2.78 0 0 0-1.94 2A29 29 0 0 0 1 11.75a29 29 0 0 0 .46 5.33A2.78 2.78 0 0 0 3.4 19c1.72.46 8.6.46 8.6.46s6.88 0 8.6-.46a2.78 2.78 0 0 0 1.94-2 29 29 0 0 0 .46-5.25 29 29 0 0 0-.46-5.33z" />
      <polygon points="9.75 15.02 15.5 11.75 9.75 8.48 9.75 15.02" fill="currentColor" />
    </svg>
  );
}

export default function App() {
  const [youtubeUrl, setYoutubeUrl] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [isDragActive, setIsDragActive] = useState(false);
  
  const [jobId, setJobId] = useState(null);
  const [jobStatus, setJobStatus] = useState(null); // 'pending' | 'downloading' | 'transcribing' | 'detecting_highlights' | 'rendering' | 'completed' | 'failed'
  const [jobProgress, setJobProgress] = useState(0);
  const [errorMessage, setErrorMessage] = useState(null);
  const [generatedClips, setGeneratedClips] = useState([]);
  const [copiedId, setCopiedId] = useState("");
  
  const copyToClipboard = (text, key) => {
    navigator.clipboard.writeText(text);
    setCopiedId(key);
    setTimeout(() => setCopiedId(""), 1500);
  };
  
  const fileInputRef = useRef(null);
  const pollTimerRef = useRef(null);

  // Poll status endpoint
  useEffect(() => {
    if (!jobId) return;

    const pollStatus = async () => {
      try {
        const response = await fetch(`http://localhost:8000/api/videos/status/${jobId}`);
        if (!response.ok) throw new Error("Failed to poll status");
        
        const data = await response.json();
        setJobStatus(data.status);
        setJobProgress(data.progress);
        
        if (data.status === "completed") {
          setGeneratedClips(data.clips);
          setJobId(null); // Stop polling
          clearInterval(pollTimerRef.current);
        } else if (data.status === "failed") {
          setErrorMessage(data.error || "An unknown error occurred during video processing.");
          setJobId(null); // Stop polling
          clearInterval(pollTimerRef.current);
        }
      } catch (err) {
        console.error(err);
        setErrorMessage("Network issue connecting to processing server.");
        setJobId(null);
        clearInterval(pollTimerRef.current);
      }
    };

    pollStatus(); // run immediately
    pollTimerRef.current = setInterval(pollStatus, 1500);

    return () => {
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
    };
  }, [jobId]);

  // Clean up polling timer on unmount
  useEffect(() => {
    return () => {
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
    };
  }, []);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setIsDragActive(true);
    } else if (e.type === "dragleave") {
      setIsDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const file = e.dataTransfer.files[0];
      if (file.type.startsWith("video/")) {
        setSelectedFile(file);
        setYoutubeUrl(""); // Clear URL input
      } else {
        alert("Please drop an MP4 or valid video file.");
      }
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0]);
      setYoutubeUrl("");
    }
  };

  const triggerFileSelect = () => {
    fileInputRef.current.click();
  };

  // Submission handler
  const handleProcess = async (e) => {
    e.preventDefault();
    setErrorMessage(null);
    setGeneratedClips([]);
    setJobStatus("pending");
    setJobProgress(5);

    try {
      if (selectedFile) {
        // Form data upload
        const formData = new FormData();
        formData.append("file", selectedFile);

        const response = await fetch("http://localhost:8000/api/videos/upload", {
          method: "POST",
          body: formData,
        });

        if (!response.ok) throw new Error("Upload processing request failed.");
        const data = await response.json();
        setJobId(data.job_id);
        setJobStatus(data.status);
      } else if (youtubeUrl) {
        // Link submission
        const response = await fetch("http://localhost:8000/api/videos/process", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ youtube_url: youtubeUrl }),
        });

        if (!response.ok) throw new Error("URL processing request failed.");
        const data = await response.json();
        setJobId(data.job_id);
        setJobStatus(data.status);
      }
    } catch (err) {
      console.error(err);
      setErrorMessage(err.message || "Failed to submit processing job.");
      setJobStatus(null);
      setJobProgress(0);
    }
  };

  const resetForm = () => {
    setYoutubeUrl("");
    setSelectedFile(null);
    setJobId(null);
    setJobStatus(null);
    setJobProgress(0);
    setErrorMessage(null);
    setGeneratedClips([]);
  };

  // Convert seconds to human readable
  const formatTime = (secs) => {
    const m = Math.floor(secs / 60);
    const s = Math.floor(secs % 60);
    return `${m}:${s < 10 ? "0" : ""}${s}`;
  };

  return (
    <div className="app-container">
      {/* Header Bar */}
      <header className="header">
        <div className="logo-container">
          <div className="logo-icon" style={{ borderRadius: "8px" }}>🎬</div>
          <span className="logo-text">Yt Short maker</span>
        </div>
        <div className="user-credentials" style={{ borderColor: "rgba(99, 102, 241, 0.2)", color: "#a855f7", fontWeight: 600 }}>
          HD AI Generator
        </div>
      </header>

      {/* Main Panel */}
      <main className="main-content">
        <div className="dashboard-grid">
          
          {/* Left Panel: Upload Form or Current Progress */}
          <div>
            {!jobStatus && (
              <div className="card-panel">
                <h2 className="card-title">
                  <Video size={24} color="#6366f1" />
                  Upload Source Video
                </h2>

                {/* API Sandbox Info Banner */}
                <div style={{ 
                  background: "rgba(99, 102, 241, 0.05)", 
                  border: "1px dashed rgba(99, 102, 241, 0.35)", 
                  borderRadius: "12px", 
                  padding: "1rem", 
                  marginBottom: "1.5rem" 
                }}>
                  <h4 style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontSize: "0.95rem", color: "white", marginBottom: "0.25rem" }}>
                    <Sparkles size={16} color="#6366f1" />
                    Simulation Sandbox Active
                  </h4>
                  <p style={{ fontSize: "0.8rem", color: "var(--text-secondary)", lineHeight: "1.4" }}>
                    To transcribe and clip your own long videos with AI, create a <strong>.env</strong> file inside the <code>backend/</code> directory and add your <code>GEMINI_API_KEY</code>. Without a key, the backend compiles upscaled HD highlights using a pre-configured timeline template.
                  </p>
                </div>

                <p style={{ color: "var(--text-secondary)", fontSize: "0.9rem", marginBottom: "1.5rem" }}>
                  Paste a link to your own long-form video or upload an MP4 directly. AI will transcribe and extract the most engaging highlights.
                </p>

                <form onSubmit={handleProcess}>
                  {/* YouTube URL input */}
                  <div className="form-group">
                    <label className="form-label" htmlFor="youtubeUrl">
                      YouTube URL (Only ethical for your own long-form content)
                    </label>
                    <div style={{ position: "relative" }}>
                      <input
                        type="url"
                        id="youtubeUrl"
                        className="text-input"
                        placeholder="https://www.youtube.com/watch?v=..."
                        value={youtubeUrl}
                        onChange={(e) => {
                          setYoutubeUrl(e.target.value);
                          setSelectedFile(null); // Clear selected file
                        }}
                        disabled={!!jobId}
                      />
                      <Youtube 
                        size={20} 
                        style={{ position: "absolute", right: "12px", top: "12px", color: "var(--text-muted)" }} 
                      />
                    </div>
                  </div>

                  <div className="divider">OR</div>

                  {/* Drag-and-Drop file uploader */}
                  <div className="form-group">
                    <input
                      type="file"
                      ref={fileInputRef}
                      style={{ display: "none" }}
                      accept="video/*"
                      onChange={handleFileChange}
                    />
                    <div
                      className={`upload-dropzone ${isDragActive ? "drag-active" : ""}`}
                      onDragEnter={handleDrag}
                      onDragOver={handleDrag}
                      onDragLeave={handleDrag}
                      onDrop={handleDrop}
                      onClick={triggerFileSelect}
                    >
                      <div className="upload-icon-container">
                        <Upload size={24} />
                      </div>
                      <div>
                        {selectedFile ? (
                          <p style={{ fontWeight: 600, color: "white" }}>
                            {selectedFile.name} ({(selectedFile.size / (1024 * 1024)).toFixed(1)} MB)
                          </p>
                        ) : (
                          <>
                            <p style={{ fontWeight: 600 }}>Drag & Drop video file here</p>
                            <p style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>or click to browse local files</p>
                          </>
                        )}
                      </div>
                    </div>
                  </div>

                  <button
                    type="submit"
                    className="btn-primary"
                    disabled={!youtubeUrl && !selectedFile}
                  >
                    <Sparkles size={20} />
                    Extract Engaging Shorts
                  </button>
                </form>
              </div>
            )}

            {/* Processing State & Pipeline Monitor */}
            {jobStatus && (
              <div className="card-panel">
                <h2 className="card-title">
                  <Sparkles className="spinning" size={24} color="#a855f7" />
                  Generating Highlights...
                </h2>
                <p style={{ color: "var(--text-secondary)", fontSize: "0.9rem", marginBottom: "1.5rem" }}>
                  Our AI engine is currently dissecting your video to find viral loops.
                </p>

                <div className="timeline-container">
                  {/* Step 1: Downloading */}
                  <div className={`timeline-step ${
                    jobStatus === "downloading" ? "active" : 
                    ["transcribing", "detecting_highlights", "rendering", "completed"].includes(jobStatus) ? "completed" : ""
                  }`}>
                    <div className="timeline-indicator">
                      {["transcribing", "detecting_highlights", "rendering", "completed"].includes(jobStatus) ? "✓" : "1"}
                    </div>
                    <div className="timeline-content">
                      <p className="timeline-title">Downloading Video Ingestion</p>
                      <p className="timeline-desc">Caching video source or pulling from link</p>
                    </div>
                  </div>

                  {/* Step 2: Transcribing */}
                  <div className={`timeline-step ${
                    jobStatus === "transcribing" ? "active" : 
                    ["detecting_highlights", "rendering", "completed"].includes(jobStatus) ? "completed" : ""
                  }`}>
                    <div className="timeline-indicator">
                      {["detecting_highlights", "rendering", "completed"].includes(jobStatus) ? "✓" : "2"}
                    </div>
                    <div className="timeline-content">
                      <p className="timeline-title">Transcribing Audio Track</p>
                      <p className="timeline-desc">Generating word-level speech-to-text logs</p>
                    </div>
                  </div>

                  {/* Step 3: Highlight Detection */}
                  <div className={`timeline-step ${
                    jobStatus === "detecting_highlights" ? "active" : 
                    ["rendering", "completed"].includes(jobStatus) ? "completed" : ""
                  }`}>
                    <div className="timeline-indicator">
                      {["rendering", "completed"].includes(jobStatus) ? "✓" : "3"}
                    </div>
                    <div className="timeline-content">
                      <p className="timeline-title">Hook Detection (LLM)</p>
                      <p className="timeline-desc">Analyzing timestamps for narrative peaks & punchlines</p>
                    </div>
                  </div>

                  {/* Step 4: Render Vertical Crops */}
                  <div className={`timeline-step ${
                    jobStatus === "rendering" ? "active" : 
                    jobStatus === "completed" ? "completed" : ""
                  }`}>
                    <div className="timeline-indicator">
                      {jobStatus === "completed" ? "✓" : "4"}
                    </div>
                    <div className="timeline-content">
                      <p className="timeline-title">Video Cropping & Subtitle Overlay</p>
                      <p className="timeline-desc">Reframing 9:16 vertical outputs and burning captions</p>
                    </div>
                  </div>
                </div>

                <div className="progress-bar-bg">
                  <div className="progress-bar-fill" style={{ width: `${jobProgress}%` }}></div>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem", marginTop: "0.5rem", color: "var(--text-secondary)" }}>
                  <span>Progress Stage</span>
                  <span>{jobProgress}%</span>
                </div>

                {jobStatus === "failed" && (
                  <div style={{ display: "flex", gap: "0.5rem", color: "#f87171", background: "rgba(248, 113, 113, 0.05)", border: "1px solid rgba(248, 113, 113, 0.15)", borderRadius: "8px", padding: "0.75rem", marginTop: "1.5rem" }}>
                    <AlertCircle size={20} />
                    <span style={{ fontSize: "0.85rem" }}>{errorMessage}</span>
                  </div>
                )}

                {jobStatus === "completed" && (
                  <button onClick={resetForm} className="btn-primary" style={{ marginTop: "1.5rem" }}>
                    <CheckCircle size={20} />
                    Process Another Video
                  </button>
                )}
              </div>
            )}
          </div>

          {/* Right Panel: How it works documentation & Setup Hints */}
          <div>
            <div className="card-panel" style={{ height: "100%" }}>
              <h2 className="card-title">
                <Sparkles size={24} color="#ec4899" />
                Pipeline Highlights & Details
              </h2>
              
              <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem", color: "var(--text-secondary)", fontSize: "0.95rem" }}>
                <p>
                  To deliver premium engagement metrics, our automated processing script completes multiple professional editing tasks in a single compilation sweep:
                </p>
                
                <div style={{ borderLeft: "2px solid var(--primary-color)", paddingLeft: "1rem" }}>
                  <h4 style={{ color: "white", marginBottom: "0.25rem" }}>Karaoke Word Highlight Captions</h4>
                  <p style={{ fontSize: "0.85rem" }}>
                    Translates the audio speech file into dynamic visual dialogue blocks. Active words glow bright yellow as they are spoken, matching professional social media formats.
                  </p>
                </div>

                <div style={{ borderLeft: "2px solid var(--primary-color)", paddingLeft: "1rem" }}>
                  <h4 style={{ color: "white", marginBottom: "0.25rem" }}>Aspect Crop & Reframe</h4>
                  <p style={{ fontSize: "0.85rem" }}>
                    FFmpeg analyzes source ratios to automatically crop and center wider aspect files, converting them into optimized vertical outputs.
                  </p>
                </div>

                <div style={{ borderLeft: "2px solid var(--primary-color)", paddingLeft: "1rem" }}>
                  <h4 style={{ color: "white", marginBottom: "0.25rem" }}>Smart Segments (LLM API)</h4>
                  <p style={{ fontSize: "0.85rem" }}>
                    The backend queries AI APIs (Gemini/GPT-4o) with speech transcripts to parse paragraphs into stand-alone hooks, rating scores, and punchy summaries.
                  </p>
                </div>
              </div>
            </div>
          </div>

        </div>

        {/* Bottom Panel: Generated Shorts Gallery */}
        {generatedClips.length > 0 && (
          <section className="gallery-section">
            <h2 className="card-title" style={{ marginBottom: "1.5rem" }}>
              <Sparkles size={24} color="#a855f7" />
              Generated Viral Clips ({generatedClips.length})
            </h2>

            <div className="gallery-grid">
              {generatedClips.map((clip, idx) => (
                <div key={clip.clip_id || idx} className="clip-card">
                  <div style={{ padding: "1.25rem 1.25rem 0 1.25rem" }}>
                    <div className="phone-frame">
                      <div className="phone-notch"></div>
                      <video 
                        className="preview-video" 
                        controls 
                        src={clip.video_url} 
                        preload="metadata"
                      />
                      <span className="hook-badge">
                        Hook: {clip.hook_score}/10
                      </span>
                    </div>
                  </div>

                  <div className="clip-info">
                    <h3 className="clip-title">{clip.title}</h3>
                    <div className="clip-meta">
                      <span style={{ display: "flex", alignItems: "center", gap: "0.25rem" }}>
                        <Clock size={14} />
                        Duration: {formatTime(clip.end - clip.start)}
                      </span>
                      <span>
                        [{formatTime(clip.start)} - {formatTime(clip.end)}]
                      </span>
                    </div>

                    <p className="clip-reason">{clip.reason}</p>

                    {/* Captions and Hashtags copy widgets */}
                    <div className="metadata-section">
                      {clip.caption && (
                        <div className="meta-box">
                          <div className="meta-box-header">
                            <span>YouTube / Instagram Caption</span>
                            <button 
                              onClick={() => copyToClipboard(clip.caption, `${clip.clip_id}_caption`)}
                              className={`btn-copy-small ${copiedId === `${clip.clip_id}_caption` ? 'copied' : ''}`}
                            >
                              {copiedId === `${clip.clip_id}_caption` ? "✓ Copied" : "Copy"}
                            </button>
                          </div>
                          <div className="caption-text-area">{clip.caption}</div>
                        </div>
                      )}

                      {clip.hashtags && (
                        <div className="meta-box">
                          <div className="meta-box-header">
                            <span>Optimized Hashtags</span>
                            <button 
                              onClick={() => copyToClipboard(clip.hashtags, `${clip.clip_id}_hashtags`)}
                              className={`btn-copy-small ${copiedId === `${clip.clip_id}_hashtags` ? 'copied' : ''}`}
                            >
                              {copiedId === `${clip.clip_id}_hashtags` ? "✓ Copied" : "Copy"}
                            </button>
                          </div>
                          <div className="hashtags-area">{clip.hashtags}</div>
                        </div>
                      )}
                    </div>

                    <div className="clip-actions" style={{ marginTop: "1rem" }}>
                      <a 
                        href={clip.video_url} 
                        download={`clip_${idx+1}.mp4`}
                        className="btn-secondary"
                        style={{ textDecoration: "none" }}
                      >
                        <Download size={16} />
                        Download MP4
                      </a>
                      <a 
                        href={clip.video_url} 
                        target="_blank" 
                        rel="noreferrer"
                        className="btn-secondary"
                        style={{ textDecoration: "none", flex: "0 0 50px" }}
                      >
                        <ExternalLink size={16} />
                      </a>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}
