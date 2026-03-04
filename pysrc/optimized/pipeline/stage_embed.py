#!/usr/bin/env python3
# -*- coding: utf-8 -*-

""" Pipeline Stage: Thumbnail Embedder: 
    Fast I/O workers that embed thumbnails and metadata into MP3 files: """

import asyncio
import logging
from pathlib import Path
from asyncio import Queue
from typing import Dict, Optional

from pysrc.constants import THUMBNAIL_FETCH_TIMEOUT

try:
    from mutagen.mp3 import MP3
    from mutagen.id3 import ID3, APIC, TIT2, TPE1, TALB
    from mutagen import MutagenError
    MUTAGEN_AVAILABLE = True
except ImportError:
    MUTAGEN_AVAILABLE = False
    MutagenError = Exception  # type: ignore

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

try:
    import aiohttp
    AIOHTTP_AVAILABLE = True
except ImportError:
    AIOHTTP_AVAILABLE = False


class ThumbnailEmbedder:
    """Stage 4: Embed thumbnails and metadata into MP3 files."""
    
    def __init__(self, input_queue: Queue, output_queue: Queue, logger: logging.Logger, worker_id: int = 0, queue_timeout: int = 300):
        self.input_queue = input_queue
        self.output_queue = output_queue
        self.logger = logger
        self.worker_id = worker_id
        self.queue_timeout = queue_timeout
        self.processed = 0
        self.failed = 0
    
    async def run(self):
        """ Embed thumbnails from convert queue: """
        self.logger.debug(f"Embed worker {self.worker_id} started")
        
        while True:
            try:
                # __ get converted .mp3 from input queue:
                task = await asyncio.wait_for(
                    self.input_queue.get(),
                    timeout=self.queue_timeout
                )
                
                # __ poison pill:
                if task is None:
                    self.input_queue.task_done()
                    break
                
                # __ skip if conversion failed:
                if task.get('failed'):
                    # __ send failure to done queue:
                    await self.output_queue.put({
                        'index': task['index'],
                        'title': task['title'],
                        'mp3_file': None,
                        'success': False
                    })
                    self.failed += 1
                    self.input_queue.task_done()
                    continue
                
                # __ embed metadata:
                success = await self._embed_metadata(task)
                
                if success:
                    # __ signal completion:
                    await self.output_queue.put({
                        'index': task['index'],
                        'title': task['title'],
                        'mp3_file': task['mp3_file'],
                        'success': True
                    })
                    self.processed += 1
                else:
                    # __ signal failure:
                    await self.output_queue.put({
                        'index': task['index'],
                        'title': task['title'],
                        'mp3_file': task.get('mp3_file'),
                        'success': False
                    })
                    self.failed += 1
                
                self.input_queue.task_done()
                
            except asyncio.TimeoutError:
                self.logger.error(f"Embed worker {self.worker_id} queue timeout after {self.queue_timeout}s")
                break
            except (OSError, IOError, ValueError, KeyError, TypeError) as e:
                self.logger.error(f"Embed worker {self.worker_id} error: {e}")
                self.input_queue.task_done()
            except Exception as e:
                self.logger.error(f"Embed worker {self.worker_id} unexpected error: {e}")
                self.input_queue.task_done()
        
        self.logger.debug(f"Embed worker {self.worker_id} stopped\n(processed {self.processed}, failed {self.failed})")
    
    async def _embed_metadata(self, task: Dict) -> bool:
        """ embed thumbnail and metadata into .mp3 """
        mp3_file = task['mp3_file']
        index = task['index']
        title = task['title']
        
        if not MUTAGEN_AVAILABLE:
            self.logger.warning("\tMutagen not available, skipping metadata embedding")
            return True
        
        # __ fetch thumbnail async (non-blocking) if URL present:
        thumbnail_data = None
        if task.get('thumbnail'):
            thumbnail_data = await self._fetch_thumbnail_async(task['thumbnail'])
        
        # __ merge thumbnail into task for sync embed:
        task_with_thumb = {**task, 'thumbnail_data': thumbnail_data}
        
        try:
            # __ run mutagen/ID3 work in executor (CPU-bound):
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, self._sync_embed, mp3_file, task_with_thumb)
            self.logger.debug(f"Embedded metadata: [{index}] {title}")
            return True
            
        except (OSError, IOError, MutagenError, ValueError) as e:
            self.logger.error(f"Embed error for [{index}] {title}: {e}")
            return False
    
    async def _fetch_thumbnail_async(self, url: str) -> Optional[bytes]:
        """Fetch thumbnail via async HTTP. Returns bytes or None on failure."""
        if AIOHTTP_AVAILABLE:
            try:
                timeout = aiohttp.ClientTimeout(total=THUMBNAIL_FETCH_TIMEOUT)
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    async with session.get(url) as response:
                        if response.status == 200:
                            return await response.read()
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                self.logger.debug(f"Async thumbnail fetch failed: {e}")
                return None
        return None
    
    def _sync_embed(self, mp3_file: Path, task: Dict):
        """ synchronous metadata embedding: """
        try:
            audio = MP3(mp3_file, ID3=ID3)
            
            # __ include ID3 tag if it doesn't exist:
            try:
                audio.add_tags()
            except MutagenError as e:
                self.logger.debug(f"ID3 tags already exist or error adding: {e}")
            
            # __ set title:
            if 'title' in task:
                audio.tags.add(TIT2(encoding=3, text=task['title']))
            
            # __ set artist/uploader:
            if 'uploader' in task:
                audio.tags.add(TPE1(encoding=3, text=task['uploader']))
            
            # __ set album | could be playlist name if available:
            if 'album' in task:
                audio.tags.add(TALB(encoding=3, text=task['album']))
            
            # __ embed thumbnail if available (pre-fetched async or sync fallback):
            thumbnail_data = task.get('thumbnail_data')
            if thumbnail_data:
                try:
                    audio.tags.add(
                        APIC(
                            encoding=3,
                            mime='image/jpeg',
                            type=3,     # __ cover (front):
                            desc='Cover',
                            data=thumbnail_data
                        )
                    )
                except MutagenError as e:
                    self.logger.warning(f"Failed to embed thumbnail: {e}")
            elif 'thumbnail' in task and task['thumbnail'] and REQUESTS_AVAILABLE:
                # __ sync fallback when aiohttp unavailable or fetch failed:
                try:
                    response = requests.get(task['thumbnail'], timeout=THUMBNAIL_FETCH_TIMEOUT)
                    if response.status_code == 200:
                        audio.tags.add(
                            APIC(
                                encoding=3,
                                mime='image/jpeg',
                                type=3,
                                desc='Cover',
                                data=response.content
                            )
                        )
                except (OSError, requests.RequestException) as e:
                    self.logger.warning(f"Failed to embed thumbnail: {e}")
            elif task.get('thumbnail') and not REQUESTS_AVAILABLE and not thumbnail_data:
                self.logger.warning(
                    "Cannot embed thumbnail: 'requests' or 'aiohttp' not installed. "
                    "Install with: pip install requests aiohttp"
                )
            
            audio.save()
            
        except (OSError, IOError, MutagenError) as e:
            raise e
