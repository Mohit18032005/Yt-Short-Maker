import subprocess
import os
from pathlib import Path
from app.config import settings

class VideoService:
    @staticmethod
    def format_ass_time(seconds: float) -> str:
        """
        Converts seconds to ASS time format: H:MM:SS.cs
        """
        if seconds < 0:
            seconds = 0.0
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        cs = int(round((seconds - int(seconds)) * 100))
        if cs == 100:
            cs = 99
        return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

    @staticmethod
    def generate_ass_subtitles(words: list[dict], segment_start: float, segment_end: float, output_ass_path: Path):
        """
        Generates an ASS subtitle file with word-by-word active highlighting.
        The words list contains dictionaries with keys: word, start, end.
        """
        # Filter words in segment and adjust timestamps relative to the cut
        seg_words = []
        for w in words:
            w_start = w["start"]
            w_end = w["end"]
            if w_start >= segment_start and w_end <= segment_end:
                seg_words.append({
                    "word": w["word"],
                    "start": w_start - segment_start,
                    "end": w_end - segment_start
                })

        # Group words into blocks of 2-4 words to prevent long subtitles overflowing 9:16 screen
        blocks = []
        current_block = []
        max_words_per_block = 3
        max_char_len = 16
        
        current_char_len = 0
        for w in seg_words:
            word_len = len(w["word"])
            if len(current_block) >= max_words_per_block or (current_block and current_char_len + word_len > max_char_len):
                blocks.append(current_block)
                current_block = []
                current_char_len = 0
            current_block.append(w)
            current_char_len += word_len + 1
        if current_block:
            blocks.append(current_block)

        # Build ASS contents
        # Style details: Arial, size 80, bold, outline 6, shadow 0, alignment 5 (middle center)
        # Primary color: White (&H00FFFFFF), Highlight color: Yellow (&H0000FFFF)
        ass_content = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,80,&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,8,0,5,10,10,10,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

        # Generate dialogue events for each block
        # For each block, we highlight one word at a time when active
        for block in blocks:
            if not block:
                continue
            block_start = block[0]["start"]
            block_end = block[-1]["end"]
            
            # 1. Render dialogue for each word in the block while it's being spoken
            for idx, active_word in enumerate(block):
                start_str = VideoService.format_ass_time(active_word["start"])
                end_str = VideoService.format_ass_time(active_word["end"])
                
                # Assemble text with only the active word colored yellow
                text_parts = []
                for j, w in enumerate(block):
                    if j == idx:
                        # Highlight tag: {\c&H0000FFFF&}word{\c}
                        text_parts.append(f"{{\\c&H0000FFFF&}}{w['word']}{{\\c}}")
                    else:
                        text_parts.append(w["word"])
                
                dialogue_line = " ".join(text_parts)
                ass_content += f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{dialogue_line}\n"

            # 2. Add an optional buffer line before the first word if needed, showing all white
            # (To show the text group slightly early or just cleanly transitions)
            # In our case, word-by-word cuts are clean and direct.

        with open(output_ass_path, "w", encoding="utf-8") as f:
            f.write(ass_content)

    @staticmethod
    def render_short(
        video_path: Path,
        start_time: float,
        end_time: float,
        words: list[dict],
        output_filename: str
    ) -> Path:
        """
        Cuts a segment, center-crops to 9:16, generates/burns subtitles, and exports to MP4.
        """
        output_path = Path(settings.TEMP_STORAGE_DIR) / output_filename
        
        # Get video duration using ffprobe
        duration = 40.0 # fallback default
        try:
            probe_cmd = [
                "ffprobe", "-v", "error", 
                "-show_entries", "format=duration", 
                "-of", "default=noprint_wrappers=1:nokey=1", 
                str(video_path)
            ]
            probe_result = subprocess.run(probe_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
            duration = float(probe_result.stdout.strip())
            print(f"Probed video duration: {duration}s")
        except Exception as e:
            print(f"Failed to probe video duration: {e}. Using default 40.0s")

        # Wrap timestamps to prevent out-of-bounds rendering
        clip_duration = end_time - start_time
        if start_time >= duration:
            start_time = start_time % duration
        end_time = start_time + clip_duration
        if end_time > duration:
            end_time = duration
            start_time = max(0.0, end_time - clip_duration)

        print(f"Adjusted rendering timestamps: start={start_time:.2f}s, end={end_time:.2f}s (duration={clip_duration:.2f}s)")

        ass_filename = f"{Path(output_filename).stem}.ass"
        ass_path = Path(settings.TEMP_STORAGE_DIR) / ass_filename

        # 1. Generate the ASS file
        VideoService.generate_ass_subtitles(words, start_time, end_time, ass_path)
        # 2. Compile and run the FFmpeg command
        # We run the command with working directory as the temp storage directory to avoid absolute path escaping bugs in FFmpeg subtitles filter
        input_rel_path = video_path.relative_to(settings.TEMP_STORAGE_DIR) if video_path.is_relative_to(settings.TEMP_STORAGE_DIR) else video_path
        
        # FFmpeg filters:
        # crop: center-crop landscape to 9:16 vertical (ensuring output width is even)
        # scale: upscale to 1080x1920 Full HD
        # subtitles: burn the ASS subtitles onto the high-resolution frames
        filter_str = f"crop=floor(ih*9/16/2)*2:ih,scale=1080:1920,subtitles={ass_filename}"
        
        command = [
            "ffmpeg", "-y",
            "-ss", f"{start_time:.3f}",
            "-to", f"{end_time:.3f}",
            "-i", str(input_rel_path),
            "-vf", filter_str,
            "-c:v", "libx264",
            "-preset", "superfast",
            "-crf", "20",
            "-c:a", "aac",
            "-b:a", "256000",
            output_filename
        ]
        
        print(f"Running FFmpeg render in {settings.TEMP_STORAGE_DIR}: {' '.join(command)}")
        try:
            result = subprocess.run(
                command,
                cwd=settings.TEMP_STORAGE_DIR,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True
            )
            print(f"Successfully generated short: {output_filename}")
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.decode()
            print(f"FFmpeg render error: {error_msg}")
            
            # Fallback to simple crop and scale if subtitles filter is not available or errors out
            if "No such filter" in error_msg or "subtitles" in error_msg:
                print("FFmpeg subtitles filter failed. Attempting fallback to center-crop and scale only...")
                fallback_filter = "crop=floor(ih*9/16/2)*2:ih,scale=1080:1920"
                fallback_command = command.copy()
                try:
                    vf_idx = fallback_command.index("-vf")
                    fallback_command[vf_idx + 1] = fallback_filter
                    print(f"Running fallback FFmpeg command: {' '.join(fallback_command)}")
                    subprocess.run(
                        fallback_command,
                        cwd=settings.TEMP_STORAGE_DIR,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        check=True
                    )
                    print(f"Successfully generated cropped short (no subtitles): {output_filename}")
                    return output_path
                except Exception as fallback_err:
                    print(f"Fallback crop command also failed: {fallback_err}")
                    
            raise RuntimeError(f"FFmpeg render failed: {error_msg}")
        finally:
            # Clean up the .ass file to keep storage clean
            if ass_path.exists():
                try:
                    os.remove(ass_path)
                except Exception:
                    pass

        return output_path
