import uuid
import shutil
from pathlib import Path
from fastapi import APIRouter, BackgroundTasks, UploadFile, File, Form, HTTPException
from pydantic import BaseModel
from app.config import settings
from app.services.download_service import DownloadService
from app.services.transcribe_service import TranscribeService
from app.services.highlight_service import HighlightService
from app.services.video_service import VideoService

router = APIRouter()

# In-memory job store for MVP
jobs = {}

class ProcessUrlRequest(BaseModel):
    youtube_url: str

class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    progress: int
    error: str | None = None
    clips: list[dict] = []

def run_processing_pipeline(job_id: str, youtube_url: str | None, uploaded_filename: str | None):
    """
    Background worker pipeline running asynchronously via FastAPI BackgroundTasks.
    """
    try:
        # Step 1: Ingestion / Download
        jobs[job_id]["status"] = "downloading"
        jobs[job_id]["progress"] = 10
        
        video_filename = f"{job_id}_source.mp4"
        if youtube_url:
            print(f"[{job_id}] Downloading YouTube video: {youtube_url}")
            video_path = DownloadService.download_youtube_video(youtube_url, video_filename)
        elif uploaded_filename:
            print(f"[{job_id}] Using uploaded video file: {uploaded_filename}")
            video_path = DownloadService.get_video_path(uploaded_filename)
        else:
            raise ValueError("No video source provided.")

        # Step 2: Extract Audio & Transcribe
        jobs[job_id]["status"] = "transcribing"
        jobs[job_id]["progress"] = 30
        print(f"[{job_id}] Extracting audio & transcribing...")
        
        audio_path = TranscribeService.extract_audio(video_path)
        transcript_data = TranscribeService.transcribe_audio(audio_path)

        # Step 3: Analyze Highlights
        jobs[job_id]["status"] = "detecting_highlights"
        jobs[job_id]["progress"] = 60
        print(f"[{job_id}] Running highlight detection...")
        
        clips_metadata = HighlightService.detect_highlights(transcript_data)
        if not clips_metadata:
            raise ValueError("No highlights could be extracted from the transcript.")

        # Step 4: Video Editing & Subtitle Burn-In
        jobs[job_id]["status"] = "rendering"
        jobs[job_id]["progress"] = 80
        print(f"[{job_id}] Rendering {len(clips_metadata)} shorts in parallel...")
        
        words_list = []
        
        # Flatten words from all segments for subtitle service lookup
        for seg in transcript_data.get("segments", []):
            if "words" in seg:
                words_list.extend(seg["words"])

        from concurrent.futures import ThreadPoolExecutor

        def render_single_clip(idx_clip_tuple):
            idx, clip = idx_clip_tuple
            clip_filename = f"clip_{job_id}_{idx}.mp4"
            start_t = clip["start"]
            end_t = clip["end"]
            
            print(f"[{job_id}] Rendering clip {idx} in background thread: {start_t}s to {end_t}s...")
            clip_path = VideoService.render_short(
                video_path=video_path,
                start_time=start_t,
                end_time=end_t,
                words=words_list,
                output_filename=clip_filename
            )
            
            # Static URL path to serve the video
            clip_url = f"http://localhost:8000/static/{clip_filename}"
            return {
                "clip_id": f"{job_id}_{idx}",
                "title": clip.get("title", f"Highlight #{idx+1}"),
                "hook_score": clip.get("hook_score", 0),
                "reason": clip.get("reason", ""),
                "video_url": clip_url,
                "start": start_t,
                "end": end_t,
                "caption": clip.get("caption", ""),
                "hashtags": clip.get("hashtags", "")
            }

        # Run up to 4 parallel rendering threads to keep CPU utilization optimal and speed up rendering by 4x
        with ThreadPoolExecutor(max_workers=4) as executor:
            rendered_clips = list(executor.map(render_single_clip, enumerate(clips_metadata)))

        # Pipeline complete
        jobs[job_id]["status"] = "completed"
        jobs[job_id]["progress"] = 100
        jobs[job_id]["clips"] = rendered_clips
        print(f"[{job_id}] Pipeline completed successfully in parallel!")

    except Exception as e:
        print(f"[{job_id}] Pipeline error: {str(e)}")
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = str(e)
        jobs[job_id]["progress"] = 100

@router.post("/videos/process", response_model=JobStatusResponse)
def process_video_url(request: ProcessUrlRequest, background_tasks: BackgroundTasks):
    """
    Submits a YouTube video URL to be processed.
    """
    job_id = str(uuid.uuid4())
    jobs[job_id] = {
        "job_id": job_id,
        "status": "pending",
        "progress": 0,
        "error": None,
        "clips": []
    }
    background_tasks.add_task(run_processing_pipeline, job_id, request.youtube_url, None)
    return jobs[job_id]

@router.post("/videos/upload", response_model=JobStatusResponse)
def upload_and_process_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """
    Uploads a raw video file and submits it for processing.
    """
    job_id = str(uuid.uuid4())
    
    # Save the uploaded file locally
    temp_filename = f"{job_id}_temp_{file.filename}"
    temp_path = Path(settings.TEMP_STORAGE_DIR) / temp_filename
    
    try:
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save uploaded file: {str(e)}")
        
    jobs[job_id] = {
        "job_id": job_id,
        "status": "pending",
        "progress": 0,
        "error": None,
        "clips": []
    }
    
    background_tasks.add_task(run_processing_pipeline, job_id, None, temp_filename)
    return jobs[job_id]

@router.get("/videos/status/{job_id}", response_model=JobStatusResponse)
def get_job_status(job_id: str):
    """
    Polls the current progress of a processing job.
    """
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return jobs[job_id]
