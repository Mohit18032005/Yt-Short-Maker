import subprocess
import os
import json
from pathlib import Path
from openai import OpenAI
from app.config import settings

class TranscribeService:
    @staticmethod
    def extract_audio(video_path: Path) -> Path:
        """
        Extracts audio from video file to MP3 format using FFmpeg.
        """
        audio_path = video_path.with_name(f"{video_path.stem}_audio.mp3")
        
        # FFmpeg command: extract audio track, convert to mp3, 16kHz sample rate, mono channel
        command = [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-vn",
            "-acodec", "libmp3lame",
            "-ar", "16000",
            "-ac", "1",
            str(audio_path)
        ]
        
        print(f"Running FFmpeg audio extraction: {' '.join(command)}")
        try:
            result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
            print("FFmpeg audio extraction completed successfully.")
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.decode()
            print(f"FFmpeg error: {error_msg}")
            # If FFmpeg failed, check if the file was created anyway, or raise
            if not audio_path.exists():
                raise RuntimeError(f"FFmpeg audio extraction failed: {error_msg}")
                
        return audio_path

    @staticmethod
    def transcribe_audio(audio_path: Path) -> dict:
        """
        Transcribes audio path using OpenAI Whisper. Falls back to generating a 
        realistic mock transcription if no OPENAI_API_KEY is found in settings.
        """
        api_key = settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY")
        
        if not api_key:
            print("No OpenAI API key found. Falling back to simulated/mock transcription.")
            return TranscribeService.generate_mock_transcript()

        client = OpenAI(api_key=api_key)
        
        print(f"Sending {audio_path.name} to OpenAI Whisper API...")
        with open(audio_path, "rb") as audio_file:
            response = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                response_format="verbose_json"
            )
            
        # Parse output verbose_json response
        # verbose_json contains list of segments under response.segments
        # Each segment has id, start, end, text, and words (if requested)
        # Note: newer OpenAI client returns a dictionary-like object or a model
        # We can extract it as a python dict
        if hasattr(response, "model_dump"):
            return response.model_dump()
        return dict(response)

    @staticmethod
    def generate_mock_transcript() -> dict:
        """
        Generates a high-quality mock transcription with timestamps.
        Simulates a host talking about startup growth, content creation, and scaling.
        """
        # Formatted in the verbose_json structure returned by Whisper
        return {
            "text": "Welcome to the show. Today I want to talk about how you can grow your startup from zero to one million dollars in recurring revenue without raising a single cent of venture capital. First, focus on finding a high-margin problem. Second, validate it by talking to real customers before writing any code. And third, double down on organic video content on platforms like YouTube Shorts and Instagram Reels.",
            "segments": [
                {
                    "id": 0,
                    "seek": 0,
                    "start": 0.0,
                    "end": 8.0,
                    "text": "Welcome to the show. Today I want to talk about how you can grow your startup from zero to one million dollars",
                    "words": [
                        {"word": "Welcome", "start": 0.0, "end": 0.5},
                        {"word": "to", "start": 0.5, "end": 0.7},
                        {"word": "the", "start": 0.7, "end": 0.9},
                        {"word": "show.", "start": 0.9, "end": 1.4},
                        {"word": "Today", "start": 1.8, "end": 2.2},
                        {"word": "I", "start": 2.2, "end": 2.4},
                        {"word": "want", "start": 2.4, "end": 2.6},
                        {"word": "to", "start": 2.6, "end": 2.8},
                        {"word": "talk", "start": 2.8, "end": 3.1},
                        {"word": "about", "start": 3.1, "end": 3.4},
                        {"word": "how", "start": 3.4, "end": 3.7},
                        {"word": "you", "start": 3.7, "end": 3.9},
                        {"word": "can", "start": 3.9, "end": 4.1},
                        {"word": "grow", "start": 4.1, "end": 4.5},
                        {"word": "your", "start": 4.5, "end": 4.7},
                        {"word": "startup", "start": 4.7, "end": 5.2},
                        {"word": "from", "start": 5.2, "end": 5.5},
                        {"word": "zero", "start": 5.5, "end": 6.0},
                        {"word": "to", "start": 6.0, "end": 6.2},
                        {"word": "one", "start": 6.2, "end": 6.6},
                        {"word": "million", "start": 6.6, "end": 7.1},
                        {"word": "dollars", "start": 7.1, "end": 8.0}
                    ]
                },
                {
                    "id": 1,
                    "seek": 800,
                    "start": 8.0,
                    "end": 14.5,
                    "text": "in recurring revenue without raising a single cent of venture capital.",
                    "words": [
                        {"word": "in", "start": 8.0, "end": 8.2},
                        {"word": "recurring", "start": 8.2, "end": 8.8},
                        {"word": "revenue", "start": 8.8, "end": 9.4},
                        {"word": "without", "start": 9.4, "end": 10.0},
                        {"word": "raising", "start": 10.0, "end": 10.5},
                        {"word": "a", "start": 10.5, "end": 10.6},
                        {"word": "single", "start": 10.6, "end": 11.1},
                        {"word": "cent", "start": 11.1, "end": 11.6},
                        {"word": "of", "start": 11.6, "end": 11.8},
                        {"word": "venture", "start": 11.8, "end": 12.3},
                        {"word": "capital.", "start": 12.3, "end": 13.2}
                    ]
                },
                {
                    "id": 2,
                    "seek": 1450,
                    "start": 14.5,
                    "end": 20.0,
                    "text": "First, focus on finding a high-margin problem.",
                    "words": [
                        {"word": "First,", "start": 14.5, "end": 15.2},
                        {"word": "focus", "start": 15.3, "end": 15.8},
                        {"word": "on", "start": 15.8, "end": 16.0},
                        {"word": "finding", "start": 16.0, "end": 16.5},
                        {"word": "a", "start": 16.5, "end": 16.6},
                        {"word": "high-margin", "start": 16.6, "end": 17.5},
                        {"word": "problem.", "start": 17.5, "end": 18.5}
                    ]
                },
                {
                    "id": 3,
                    "seek": 2000,
                    "start": 20.0,
                    "end": 28.5,
                    "text": "Second, validate it by talking to real customers before writing any code.",
                    "words": [
                        {"word": "Second,", "start": 20.0, "end": 20.8},
                        {"word": "validate", "start": 20.9, "end": 21.6},
                        {"word": "it", "start": 21.6, "end": 21.8},
                        {"word": "by", "start": 21.8, "end": 22.0},
                        {"word": "talking", "start": 22.0, "end": 22.5},
                        {"word": "to", "start": 22.5, "end": 22.7},
                        {"word": "real", "start": 22.7, "end": 23.1},
                        {"word": "customers", "start": 23.1, "end": 23.8},
                        {"word": "before", "start": 23.8, "end": 24.3},
                        {"word": "writing", "start": 24.3, "end": 24.8},
                        {"word": "any", "start": 24.8, "end": 25.1},
                        {"word": "code.", "start": 25.1, "end": 26.0}
                    ]
                },
                {
                    "id": 4,
                    "seek": 2850,
                    "start": 28.5,
                    "end": 38.0,
                    "text": "And third, double down on organic video content on platforms like YouTube Shorts and Instagram Reels.",
                    "words": [
                        {"word": "And", "start": 28.5, "end": 28.8},
                        {"word": "third,", "start": 28.8, "end": 29.5},
                        {"word": "double", "start": 29.6, "end": 30.1},
                        {"word": "down", "start": 30.1, "end": 30.4},
                        {"word": "on", "start": 30.4, "end": 30.6},
                        {"word": "organic", "start": 30.6, "end": 31.2},
                        {"word": "video", "start": 31.2, "end": 31.6},
                        {"word": "content", "start": 31.6, "end": 32.2},
                        {"word": "on", "start": 32.2, "end": 32.4},
                        {"word": "platforms", "start": 32.4, "end": 33.0},
                        {"word": "like", "start": 33.0, "end": 33.3},
                        {"word": "YouTube", "start": 33.3, "end": 33.8},
                        {"word": "Shorts", "start": 33.8, "end": 34.3},
                        {"word": "and", "start": 34.3, "end": 34.6},
                        {"word": "Instagram", "start": 34.6, "end": 35.2},
                        {"word": "Reels.", "start": 35.2, "end": 36.2}
                    ]
                }
            ]
        }
