#!/usr/bin/env python3
# -*- coding: utf-8 -*-

""" Pipeline Stage: Metadata Fetcher:
    Fast workers that fetch video metadata without downloading: """

import sys
import termios
import yt_dlp
import asyncio
import logging
from asyncio import Queue
from typing import Dict, Optional

class MetadataFetcher:
    """Stage 1: Fetch video metadata (title, duration, URL)."""
    
    def __init__(self, input_queue: Queue, output_queue: Queue, logger: logging.Logger, worker_id: int = 0, queue_timeout: int = 300):
        self.input_queue = input_queue
        self.output_queue = output_queue
        self.logger = logger
        self.worker_id = worker_id
        self.queue_timeout = queue_timeout
        self.processed = 0
        
        # ___ terminal state preservation for yt-dlp:
        self._original_tty = None
        if sys.stdin.isatty():
            try:
                self._original_tty = termios.tcgetattr(sys.stdin)
            except (termios.error, AttributeError):
                pass
    
    def _restore_terminal(self):
        """Restore terminal state after yt-dlp operations:"""
        if self._original_tty and sys.stdin.isatty():
            try:
                termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self._original_tty)
            except (termios.error, AttributeError):
                pass
    
    async def run(self):
        """Process URLs from input queue, fetch metadata to output queue: """
        self.logger.debug(f"Metadata worker {self.worker_id} started")
        
        while True:
            try:
                # __ get task from input queue:
                task = await asyncio.wait_for(
                    self.input_queue.get(),
                    timeout=self.queue_timeout
                )
                
                # __ poison pill to stop worker:
                if task is None:
                    self.input_queue.task_done()
                    break
                
                # __ fetch metadata:
                metadata = await self._fetch_metadata(task)
                
                if metadata:
                    await self.output_queue.put(metadata)
                    self.processed += 1
                
                self.input_queue.task_done()
                
            except asyncio.TimeoutError:
                self.logger.error(f"Metadata worker {self.worker_id} queue timeout after {self.queue_timeout}s")
                break
            except Exception as e:
                self.logger.error(f"Metadata worker {self.worker_id} error: {e}")
                self.input_queue.task_done()
        
        self.logger.debug(f"Metadata worker {self.worker_id} stopped (processed {self.processed})")
    
    async def _fetch_metadata(self, task: Dict) -> Optional[Dict]:
        """ Fetch video metadata without downloading: """
        url = task['url']
        index = task.get('index', 0)
        
        try:
            ydl_opts = {'quiet': True, 'no_warnings': True, 'extract_flat': False, 'skip_download': True,}
            # __ run in executor to avoid blocking:
            loop = asyncio.get_running_loop()
            info = await loop.run_in_executor(None, self._sync_extract_info, url, ydl_opts)
            
            if not info:
                return None
            
            # __ extract relevant metadata:
            metadata = {
                'url': url,
                'index': index,
                'id': info.get('id'),
                'title': info.get('title', 'Unknown'),
                'duration': info.get('duration', 0),
                'uploader': info.get('uploader', ''),
                'thumbnail': info.get('thumbnail', ''),
                # __ add yt-dlp info for download stage:
                '_ytdlp_info': info
            }
            
            self.logger.debug(f"Metadata fetched: [{index}] {metadata['title']}")
            return metadata
            
        except Exception as e:
            self.logger.error(f"Failed to fetch metadata for {url}: {e}")
            return None
    
    def _sync_extract_info(self, url: str, ydl_opts: Dict) -> Optional[Dict]:
        """ Synchronous metadata extraction: """
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl_tool:
                return ydl_tool.extract_info(url, download=False)
        except Exception as e:
            self.logger.error(f"yt-dlp extraction failed: {e}")
            return None
        finally:
            # __ terminal restore | after every yt-dlp calls:
            self._restore_terminal()
