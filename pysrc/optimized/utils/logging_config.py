#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Logging configuration."""

import logging
from pathlib import Path
from datetime import datetime


def setup_logging(log_dir: Path, verbose: bool = False) -> logging.Logger:
    """Configure logging with timestamp."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = log_dir / f"download_{timestamp}.log"
    
    # ___ file handler | always detailed:
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s')
    file_handler.setFormatter(file_formatter)
    
    # ___ console handler + verbose flag if true:
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING if not verbose else logging.INFO)
    
    # ___ setup root logger:
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.DEBUG)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    # ___ suppress yt-dlp verbose output | unless verbose=True:
    yt_dlp_logger = logging.getLogger('yt_dlp')
    yt_dlp_logger.setLevel(logging.ERROR if not verbose else logging.WARNING)
    
    return logger
