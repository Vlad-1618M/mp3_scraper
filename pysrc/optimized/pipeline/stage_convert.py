#!/usr/bin/env python3
# -*- coding: utf-8 -*-

""" Pipeline Stage: Audio Converter:
    CPU-intensive workers that convert raw audio to .mp3: """

import asyncio
import logging
import subprocess
from pathlib import Path
from asyncio import Queue
from typing import Dict, Optional


class AudioConverter:
    """ Convert raw audio (webm/m4a) to .mp3: """
    
    def __init__(self, input_queue: Queue, output_queue: Queue, output_dir: Path, logger: logging.Logger, worker_id: int = 0, audio_quality: str = "0", queue_timeout: int = 300):
        self.input_queue = input_queue
        self.output_queue = output_queue
        self.output_dir = output_dir
        self.logger = logger
        self.worker_id = worker_id
        self.audio_quality = audio_quality
        self.queue_timeout = queue_timeout
        self.processed = 0
        self.failed = 0
    
    async def run(self):
        """Read download queue | convert audio files: """
        self.logger.debug(f"Convert worker {self.worker_id} started")
        
        while True:
            try:
                # __ get download result from input queue:
                task = await asyncio.wait_for(
                    self.input_queue.get(),
                    timeout=self.queue_timeout
                )
                
                # __ poison pill:
                if task is None:
                    self.input_queue.task_done()
                    break
                
                # __ skip if download failed:
                if task.get('failed'):
                    # __ pass failure to next stage:
                    await self.output_queue.put(task)
                    self.input_queue.task_done()
                    continue
                
                # __ convert audio:
                mp3_file = await self._convert_to_mp3(task)
                
                if mp3_file:
                    # __ unpack task and pass it to next stage:
                    await self.output_queue.put({**task, 'mp3_file': mp3_file})
                    self.processed += 1
                else:
                    # __ send failure to next stage:
                    await self.output_queue.put({**task, 'mp3_file': None, 'failed': True})
                    self.failed += 1
                
                self.input_queue.task_done()
                
            except asyncio.TimeoutError:
                self.logger.error(f"Convert worker {self.worker_id} queue timeout after {self.queue_timeout}s")
                break
            except Exception as e:
                self.logger.error(f"Convert worker {self.worker_id} error: {e}")
                self.input_queue.task_done()
        
        self.logger.debug(f"Convert worker {self.worker_id} stopped:\n(processed {self.processed}, failed {self.failed})")
    
    async def _convert_to_mp3(self, task: Dict) -> Optional[Path]:
        """Convert audio file to MP3 format."""
        audio_file = task['audio_file']
        index = task['index']
        title = task['title']
        duration = task.get('duration', 0)
        
        try:
            # __ sanitize title | used in filenames:
            safe_title = self._sanitize_filename(title)
            mp3_file = self.output_dir / f"{index:04d}_{safe_title}.mp3"
            
            # __ bitrate quality map:
            quality_map = {
                '0': '320k',    # <-- best:
                '320': '320k',
                '256': '256k',
                '192': '192k',
                '128': '128k'
            }
            bitrate = quality_map.get(self.audio_quality, '320k')
            
            # __ calculate adaptive timeout:
            timeout = self._calculate_timeout(duration, audio_file)
            
            self.logger.debug(f"Converting [{index}] {title} (timeout: {timeout}s)")
            
            # __ build ffmpeg args:
            cmd = [
                'ffmpeg',
                '-i', str(audio_file),
                '-vn',              # <-- no video:
                '-ar', '44100',     # <-- sample rate:
                '-ac', '2',         # <-- stereo:
                '-b:a', bitrate,    # <-- bitrate:
                '-y',               # <-- overwrite:
                str(mp3_file)
            ]
            
            # __ run conversion in executor:
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, self._sync_convert, cmd, timeout)
            
            if mp3_file.exists() and mp3_file.stat().st_size > 1000:
                self.logger.debug(f"Converted: [{index}] {title}")
                return mp3_file
            else:
                self.logger.error(f"Conversion failed: [{index}] {title}")
                return None
                
        except Exception as e:
            self.logger.error(f"Conversion error for [{index}] {title}: {e}")
            return None
        finally:
            # __ cleanup temp file regardless of success/failure:
            if audio_file and audio_file.exists():
                try:
                    audio_file.unlink()
                except Exception as e:
                    self.logger.warning(f"Failed to cleanup temp file {audio_file}: {e}")
    
    def _calculate_timeout(self, duration: int, audio_file: Path) -> int:
        """Calculate adaptive timeout based on duration or file size:"""
        # __ assume 1 second of audio takes ~1 second to convert:
        # __ add 60s buffer, minimum 120s, maximum 600s (10 min):
        if duration > 0:
            timeout = min(600, max(120, int(duration) + 60))
        else:
            file_size_mb = audio_file.stat().st_size / (1024 * 1024)    # <-- unknown duration - use file size as proxy:
            timeout = min(600, max(120, int(file_size_mb * 6) + 60))    # <-- ~1 minute per 10MB:
        return timeout
    
    def _sync_convert(self, cmd: list, timeout: int):
        """adaptive timeout + synchronous ffmpeg conversion: """
        try:
            subprocess.run(cmd, capture_output=True,
                timeout=timeout,                # <-- adaptive timeout:
                check=True )
        
        except subprocess.TimeoutExpired:
            raise Exception(f"FFmpeg conversion timed out after {timeout}s")
        except subprocess.CalledProcessError as e:
            raise Exception(f"FFmpeg failed: {e.stderr.decode()}")
    
    def _sanitize_filename(self, title: str, max_length: int = 100) -> str:
        """filenames title sanitization:"""
        import re
        safe = re.sub(r'[^\w\s-]', '_', title)  # <-- remove invalid characters:
        safe = re.sub(r'\s+', '_', safe)        # <-- replace spaces with underscores:
        return safe[:max_length]                # <-- limit length:
