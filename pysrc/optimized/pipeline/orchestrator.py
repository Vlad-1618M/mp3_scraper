#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Pipeline orchestrator - coordinates all stages:"""

import asyncio
import logging
from pathlib import Path
from asyncio import Queue
from typing import List, Dict
from .stage_metadata import MetadataFetcher
from .stage_download import AudioDownloader
from .stage_convert import AudioConverter
from .stage_embed import ThumbnailEmbedder

try:
    from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False


class DownloadPipeline:
    """Orchestrate the 4-stage download pipeline."""

    def __init__(self, config, output_helper, logger: logging.Logger):
        self.config = config
        self.output = output_helper
        self.logger = logger

        # __ create queues:
        self.metadata_queue = Queue(maxsize=config.metadata_queue_size)
        self.download_queue = Queue(maxsize=config.download_queue_size)
        self.convert_queue = Queue(maxsize=config.convert_queue_size)
        self.done_queue = Queue()
        self.input_queue = Queue()  # <-- create input queue for urls:

        # __ statistics:
        self.total_tasks = 0
        self.completed = 0
        self.failed = 0

    async def process_urls(self, urls: List[str], output_dir: Path, playlist_name: str = "Downloads") -> int:
        """Pipeline video urls list Process :"""
        import time
        pipeline_start = time.time()
        self.total_tasks = len(urls)

        self.output.info(f"Starting pipeline for {self.total_tasks} videos")
        self.output.info(
            f"Workers: metadata={self.config.metadata_workers}, "
            f"download={self.config.download_workers}, "
            f"convert={self.config.convert_workers}, "
            f"embed={self.config.embed_workers}"
        )

        # __ populate input queue:
        for idx, url in enumerate(urls, 1):
            await self.input_queue.put({'url': url, 'index': idx})

        # __ add poison pills for metadata workers:
        for _ in range(self.config.metadata_workers):
            await self.input_queue.put(None)

        # __ all pipeline stages starts here:
        tasks = []

        # __ stage 1: | metadata fetchers:
        for wkr_id in range(self.config.metadata_workers):
            fetcher = MetadataFetcher(
                self.input_queue,
                self.metadata_queue,
                self.logger,
                worker_id=wkr_id,
                queue_timeout=self.config.queue_timeout
            )
            tasks.append(asyncio.create_task(fetcher.run()))

        # __ stage 2: | audio downloaders:
        for wkr_id in range(self.config.download_workers):
            downloader = AudioDownloader(
                self.metadata_queue,
                self.download_queue,
                self.config.temp_dir,
                self.logger,
                worker_id=wkr_id,
                max_retries=self.config.max_retries,
                download_delay=self.config.download_delay,
                queue_timeout=self.config.queue_timeout
            )
            tasks.append(asyncio.create_task(downloader.run()))

        # __ stage 3: | audio converters:
        for wkr_id in range(self.config.convert_workers):
            converter = AudioConverter(
                self.download_queue,
                self.convert_queue,
                output_dir,
                self.logger,
                worker_id=wkr_id,
                audio_quality=self.config.audio_quality,
                queue_timeout=self.config.queue_timeout
            )
            tasks.append(asyncio.create_task(converter.run()))

        # __ stage 4: | thumbnail embedders:
        for wkr_id in range(self.config.embed_workers):
            embedder = ThumbnailEmbedder(
                self.convert_queue,
                self.done_queue,
                self.logger,
                worker_id=wkr_id,
                queue_timeout=self.config.queue_timeout
            )
            tasks.append(asyncio.create_task(embedder.run()))

        # __ progress monitor: ___________________________________________________________________________
        if RICH_AVAILABLE:
            monitor_task = asyncio.create_task(self._rich_progress_monitor(playlist_name))
        else:
            monitor_task = asyncio.create_task(self._simple_progress_monitor())
        tasks.append(monitor_task)
        await self.input_queue.join()                   # <-- wait for all metadata to be fetched:
        
        for _ in range(self.config.download_workers):   # <-- signal downloaders to stop:
            await self.metadata_queue.put(None)
        
        await self.metadata_queue.join()                # <-- wait for all downloads:
        for _ in range(self.config.convert_workers):    # <-- Signal converters to stop:
            await self.download_queue.put(None)
        
        await self.download_queue.join()                # <-- wait for all conversions:
        for _ in range(self.config.embed_workers):      # <-- Signal embedders to stop:
            await self.convert_queue.put(None)
        
        await self.convert_queue.join()                 # <-- wait for all embedding:
        await self.done_queue.put(None)                 # <-- stop progress monitor:
        await asyncio.gather(*tasks)                    # <-- wait for all tasks to complete:

        # __ calculate | show total time: ________________________________________________________________
        total_seconds = int(time.time() - pipeline_start)
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        self.output.success(f"Pipeline completed in {hours}:{minutes:02d}:{seconds:02d}\n({self.completed} succeeded, {self.failed} failed)")
        return self.completed

    # __ progress bars logic: ____________________________________________________________________________
    async def _rich_progress_monitor(self, playlist_name: str):
        """Monitor progress with rich progress bar."""
        import time
        start_time = time.time()
        with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
                TextColumn("({task.completed}/{task.total})"),
                TextColumn("[cyan bold]{task.fields[elapsed]}"),  # <-- elapsed time:
                TextColumn("[yellow_bright] {task.fields[eta]}"),  # <-- ETA:
                transient=False,
        ) as progress:

            task = progress.add_task(f"[cyan]Pipeline: {playlist_name}", total=self.total_tasks, elapsed="0:00:00", eta="calculating ...")
            while True:
                result = await self.done_queue.get()
                
                if result is None:
                    break

                if result.get('success'):
                    self.completed += 1
                else:
                    self.failed += 1

                # __ get elapsed time:
                elapsed_seconds = int(time.time() - start_time)
                hours = elapsed_seconds // 3600
                minutes = (elapsed_seconds % 3600) // 60
                seconds = elapsed_seconds % 60
                elapsed_str = f"{hours}:{minutes:02d}:{seconds:02d}"

                # __ get ETA:
                if self.completed > 0:
                    avg_time_per_item = elapsed_seconds / self.completed
                    remaining_items = self.total_tasks - self.completed
                    eta_seconds = int(avg_time_per_item * remaining_items)

                    eta_hours = eta_seconds // 3600
                    eta_minutes = (eta_seconds % 3600) // 60
                    eta_seconds_part = eta_seconds % 60
                    eta_str = f"ETA: {eta_hours}:{eta_minutes:02d}:{eta_seconds_part:02d}"
                else:
                    eta_str = "calculating..."

                # __ progress update:
                progress.update(task, completed=self.completed + self.failed, description=f"[cyan][{self.completed}/{self.total_tasks}] {result.get('title', 'Processing')[:40]}", elapsed=elapsed_str, eta=eta_str)
                self.done_queue.task_done()

    async def _simple_progress_monitor(self):
        """progress output | no rich """
        while True:
            result = await self.done_queue.get()
            if result is None:
                break

            if result.get('success'):
                self.completed += 1
                print(f"\t[{self.completed}/{self.total_tasks}]\n{result['title'][:60]}")
            else:
                self.failed += 1
                print(f"\t[{self.completed + self.failed}/{self.total_tasks}]\nFailed: {result.get('title', 'Unknown')[:60]}")
            self.done_queue.task_done()
