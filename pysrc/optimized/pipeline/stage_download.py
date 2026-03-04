#!/usr/bin/env python3
# -*- coding: utf-8 -*-

""" Pipeline Stage: Audio Downloader:
    Rate-limited workers that download raw audio (no conversion yet): """

import sys
import termios
import yt_dlp
import asyncio
import logging
from pathlib import Path
from asyncio import Queue
from typing import Dict, Optional

class AudioDownloader:
    """Stage 2: Download raw audio files (webm/m4a) without conversion:"""
    
    def __init__(self, input_queue: Queue, output_queue: Queue, temp_dir: Path, logger: logging.Logger, worker_id: int = 0, max_retries: int = 3, download_delay: float = 0.5, queue_timeout: int = 300):
        self.input_queue = input_queue
        self.output_queue = output_queue
        self.temp_dir = temp_dir
        self.logger = logger
        self.worker_id = worker_id
        self.max_retries = max_retries
        self.download_delay = download_delay
        self.queue_timeout = queue_timeout
        self.processed = 0
        self.failed = 0
        
# Memo: yt-dlp causing terminal corruption during runtime:
#       Reason:  
#               yt-dlp manipulates terminal settings directly to handle items like:
#               Progress bars with \r (carriage return) overwrites:
#               Live download speed updates:
#               Interactive prompts, etc.. 
#       ------------------------------------------------------------------------------------------------------------------------
#       Python's termios module is used in yt-dlp to put terminal in "raw mode" or (disables icrnl flag) so it can control cursor positioning for progress updates:
#       The issue is: 
#                   yt-dlp tends to fail to restore terminal settings on exit, especially when:
#                   Downloads complete too quickly:
#                   Errors occur in mid-download:
#                   Multiple instances run concurrently | such as pipeline workers:
#       ------------------------------------------------------------------------------------------------------------------------
#       Example: 
#              With 2 download workers in parallel with 'quiet': True ( see line # 107) below:
#              yt-dlp still modifies terminal state internally for buffering/error handling, even without visible progress bars:
#              that results in the following conundrum: 
#                   1.Fresh terminal session == get_mp3_main.py https://some_youtube_url470214912038 -v 
#                   2. gets to prompt message --> (How many videos to download? (1-18) [10]:) 
#                   3. User Input (18) - all goes well. 
#              However on the second run or rerun using same terminal sesison the ^M carrot appears | blocks user enter key to continue:
#       ------------------------------------------------------------------------------------------------------------------------
#              Terminal Corruption Example: How many videos to download? (1-18) [10]: 18^M  | ^M suggests two things: 
#                       possible issue # 1 - Ether this was a Windows based line ending (\r\n) instead of linux (\n):
#                            Vim helps to see if ^M is somewhere inthe file: (e.g vim -b some_python_file.py) then in vim session (:set list) and see if ^M is shown: 
#                       possible issue # 2 - or the ssty (icrnl) flag is disabled:   | (e.g. ssty icrnl) - which was true in this case casued by yt-dlp's raw mode setting:
#              The manual fix: -  is to reset terminal back to normal state ( e.g ssty icrnl )
#              Code fix:       -  is to reset it back to normal with self._restore_terminal() Line # 185:
#       ------------------------------------------------------------------------------------------------------------------------
        
        # ___ THis is to avoid terminal state corruption caused by 'yt_dlp' (e.g stty -a) and fixing it bakc to normal state with (stty icrnl) call: 
        self._original_tty = None
        if sys.stdin.isatty():
            try:
                self._original_tty = termios.tcgetattr(sys.stdin)
            except (termios.error, AttributeError):
                pass
    
    def _restore_terminal(self):
        """Restore terminal state (stty icrnl) after yt-dlp messes with it:"""
        if self._original_tty and sys.stdin.isatty():
            try:
                termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self._original_tty)
            except (termios.error, AttributeError):
                pass
    
    async def run(self):
        """Download audio from metadata queue:"""
        self.logger.debug(f"Download worker {self.worker_id} started")
        
        while True:
            try:
                # ___ get metadata from input queue:
                metadata = await asyncio.wait_for(
                    self.input_queue.get(),
                    timeout=self.queue_timeout
                )
                
                # ___ poison pill:
                if metadata is None:
                    self.input_queue.task_done()
                    break
                
                # ___ download audio:
                audio_file = await self._download_audio(metadata)
                
                if audio_file:
                    # ___ unpack and pass it to next stage:
                    await self.output_queue.put({**metadata, 'audio_file': audio_file})
                    self.processed += 1
                else:
                    # ___ send failure to done queue for proper progress tracking:
                    await self.output_queue.put({**metadata, 'audio_file': None, 'failed': True})
                    self.failed += 1
                
                self.input_queue.task_done()
                
            except asyncio.TimeoutError:
                self.logger.error(f"Download worker {self.worker_id} queue timeout after {self.queue_timeout}s")
                break
            except Exception as e:
                self.logger.error(f"Download worker {self.worker_id} error: {e}")
                self.input_queue.task_done()
        
        self.logger.debug(f"Download worker {self.worker_id} stopped\n(processed {self.processed}, failed {self.failed})")
    
    async def _download_audio(self, metadata: Dict) -> Optional[Path]:
        """raw audio file download:"""
        url = metadata['url']
        index = metadata['index']
        title = metadata['title']
        
        # ___ avoid rate limits | delay between downloads:
        await asyncio.sleep(self.download_delay)
        
        for attempt in range(1, self.max_retries + 1):
            try:
                # ___ output to temp directory:
                output_template = str(self.temp_dir / f"{index:04d}_{{id}}.{{ext}}")
                ydl_opts = {
                    'format': 'bestaudio/best',
                    'outtmpl': output_template,
                    'quiet': True,
                    'no_warnings': True,
                    # __ do not convert - just download raw audio:
                    'postprocessors': [],
                    # __ http options:
                    'http_chunk_size': 10485760,
                    'retries': 10,
                    'fragment_retries': 10,
                    'http_headers': {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                                    'AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36'
                    },
                }
                
                # __ cookies check:
                cookies_file = Path.home() / '.config' / 'yt-dlp' / 'cookies.txt'
                if cookies_file.exists():
                    ydl_opts['cookiefile'] = str(cookies_file)
                
                # __ download:
                loop = asyncio.get_running_loop()
                downloaded_file = await loop.run_in_executor(None, self._sync_download, url, ydl_opts)
                if downloaded_file and downloaded_file.exists():
                    self.logger.debug(f"Downloaded: [{index}] {title}")
                    return downloaded_file
                
            except Exception as e:
                error_msg = str(e).lower()
                
                if '403' in error_msg or 'forbidden' in error_msg:
                    self.logger.warning(f"HTTP 403 on attempt {attempt} for [{index}] {title}")
                    if attempt < self.max_retries:
                        await asyncio.sleep(5 * attempt)
                    else:
                        self.logger.error(f"Persistent 403 error for [{index}] {title}")
                        return None
                else:
                    self.logger.warning(f"Download attempt {attempt} failed for [{index}] {title}: {e}")
                    if attempt >= self.max_retries:
                        return None
        
        return None
    
    def _sync_download(self, url: str, ydl_opts: Dict) -> Optional[Path]:
        """ synchronous download: """
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl_tool:
                info = ydl_tool.extract_info(url, download=True)
                
                if info:
                    # __ find the downloaded file:
                    filename = ydl_tool.prepare_filename(info)
                    file_path = Path(filename)
            
                    if file_path.exists():
                        return file_path
            return None
            
        except Exception as e:
            raise e
        finally:
            # __ terminal restore | after every yt-dlp calls:
            self._restore_terminal()
