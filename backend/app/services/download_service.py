import os
import shutil
from pathlib import Path
import yt_dlp
from app.config import settings

class DownloadService:
    @staticmethod
    def get_video_path(filename: str) -> Path:
        return Path(settings.TEMP_STORAGE_DIR) / filename

    @staticmethod
    def download_youtube_video(url: str, output_filename: str) -> Path:
        """
        Downloads a YouTube video to the temp storage directory using yt-dlp.
        Returns the Path to the downloaded file.
        """
        output_path = DownloadService.get_video_path(output_filename)
        
        # Define a checklist of configuration parameters to try sequentially to bypass blocks/403s.
        # Often, specifying player_client=['default', '-android_sdkless'] or using android/ios clients
        # without cookies is sufficient to bypass 403 Forbidden blocks.
        class QuietLogger:
            def debug(self, msg): pass
            def warning(self, msg): pass
            def error(self, msg): pass

        configs = [
            # 1. default,-android_sdkless player client without cookies (the most successful 403 bypass in 2025/2026)
            {'cookies': None, 'player_client': ['default', '-android_sdkless']},
            # 2. android player client without cookies
            {'cookies': None, 'player_client': ['android']},
            # 3. ios player client without cookies
            {'cookies': None, 'player_client': ['ios']},
            # 4. default,-android_sdkless player client with Chrome cookies
            {'cookies': 'chrome', 'player_client': ['default', '-android_sdkless']},
            # 5. default,-android_sdkless player client with Safari cookies
            {'cookies': 'safari', 'player_client': ['default', '-android_sdkless']},
            # 6. Chrome cookies only
            {'cookies': 'chrome', 'player_client': None},
            # 7. Safari cookies only
            {'cookies': 'safari', 'player_client': None},
            # 8. Clean run with no special arguments
            {'cookies': None, 'player_client': None}
        ]
        
        last_exception = None
        print(f"Downloading YouTube video: {url} into {output_path}")
        
        for i, config in enumerate(configs, 1):
            cookies_opt = config['cookies']
            client_opt = config['player_client']
            
            ydl_opts = {
                'format': 'best[ext=mp4]/best',
                'outtmpl': str(output_path.with_suffix('')) + '.%(ext)s',
                'noplaylist': True,
                'quiet': True,
                'logger': QuietLogger(),
                'nocheckcertificate': True,
            }
            
            if cookies_opt:
                ydl_opts['cookiesfrombrowser'] = cookies_opt
            if client_opt:
                ydl_opts['extractor_args'] = {
                    'youtube': {
                        'player_client': client_opt
                    }
                }
                
            desc = f"Attempt #{i} (cookies: {cookies_opt}, client: {client_opt})"
            print(f"Running download: {desc}")
            
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    ext = info.get('ext', 'mp4')
                    actual_path = output_path.with_suffix(f".{ext}")
                    
                    # If the extension differs from the requested name, rename it to maintain consistency
                    if actual_path != output_path:
                        if os.path.exists(actual_path):
                            if os.path.exists(output_path):
                                os.remove(output_path)
                            os.rename(actual_path, output_path)
                print(f"Download succeeded using: {desc}")
                return output_path
            except Exception as e:
                print(f"Download attempt #{i} failed: {e}")
                last_exception = e
                # Clean up any partially downloaded files to start fresh next time
                actual_path = output_path.with_suffix('.mp4')
                if actual_path.exists():
                    try:
                        actual_path.unlink()
                    except Exception:
                        pass
                if output_path.exists():
                    try:
                        output_path.unlink()
                    except Exception:
                        pass
                continue

        # If we got here, all attempts failed
        if last_exception:
            raise last_exception
        raise FileNotFoundError(f"Failed to download video from {url}.")

    @staticmethod
    def save_uploaded_file(file_content: bytes, original_filename: str, output_filename: str) -> Path:
        """
        Saves a raw uploaded file chunk to the temp storage directory.
        """
        output_path = DownloadService.get_video_path(output_filename)
        with open(output_path, "wb") as buffer:
            buffer.write(file_content)
        return output_path
