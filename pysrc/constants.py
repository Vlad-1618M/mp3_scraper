#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Shared constants across mp3_scraper modules."""

# YouTube video ID length (standard format)
YOUTUBE_VIDEO_ID_LENGTH = 11

# Hash calculation chunk size (bytes)
HASH_CHUNK_SIZE = 4096

# HTTP timeout for thumbnail fetch (seconds)
THUMBNAIL_FETCH_TIMEOUT = 10

# Confidence thresholds for file-to-directory matching (0-100 scale)
CONFIDENCE_HIGH = 80
CONFIDENCE_MEDIUM = 70
CONFIDENCE_LOW = 50
