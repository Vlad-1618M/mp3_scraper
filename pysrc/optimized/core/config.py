#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Configuration management for YouTube audio downloader:"""

import multiprocessing
from pathlib import Path
from dataclasses import dataclass

@dataclass
class Config:
    """Application configuration with pipeline settings:"""
    
    # __ directories:
    download_dir: Path = Path("youtube_audio_downloads")
    failed_dir: Path = Path("failed_downloads")
    log_dir: Path = Path("download_logs")
    temp_dir: Path = Path("temp_downloads")
    
    # __ pipeline workers per stage:
    metadata_workers: int = 10      # <-- Stage 1: Fast, no rate limit:
    download_workers: int = 2       # <-- Stage 2: YouTube rate-limited:
    convert_workers: int = None     # <-- Stage 3: CPU cores (auto-detect):
    embed_workers: int = 5          # <-- Stage 4: Fast I/O:
    
    # __ legacy compatibility:
    max_workers: int = 2
    max_retries: int = 3
    
    # __ audio settings:
    audio_format: str = "mp3"
    audio_quality: str = "0"        # <--  0 = best:
    
    # __ queue sizes (buffering between stages):
    metadata_queue_size: int = 100
    download_queue_size: int = 20
    convert_queue_size: int = 50
    
    # __ rate limiting:
    download_delay: float = 0.5     # <-- delay between downloads to avoid rate limits:
    queue_timeout: int = 300        # <-- timeout for queue operations (5 min):
    
    # __ logging:
    verbose: bool = False
    
    def __post_init__(self):
        """Create directories and auto-detect CPU cores."""
        self.download_dir.mkdir(exist_ok=True)
        self.failed_dir.mkdir(exist_ok=True)
        self.log_dir.mkdir(exist_ok=True)
        self.temp_dir.mkdir(exist_ok=True)
        
        # __ auto-detect CPU cores for conversion:
        if self.convert_workers is None:
            try:
                cpu_count = multiprocessing.cpu_count()
                # __ use all cores minus 1, minimum 2:
                self.convert_workers = max(2, cpu_count - 1)
            except NotImplementedError:
                self.convert_workers = 2
    
    @property
    def pipeline_enabled(self) -> bool:
        """Check if pipeline mode should be used."""
        # __ use pipeline for better performance:
        return True
