# ___ Pipeline tests with mocked yt-dlp, ffmpeg, mutagen:
# ___ No real downloads or conversions.

import asyncio
import logging
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from pysrc.optimized.core.config import Config
from pysrc.optimized.utils.output import OutputHelper
from pysrc.optimized.pipeline.stage_metadata import MetadataFetcher
from pysrc.optimized.pipeline.stage_convert import AudioConverter
from pysrc.optimized.pipeline.orchestrator import DownloadPipeline


# ___ Fake metadata for yt-dlp mock:
FAKE_INFO = {
    "id": "dQw4w9WgXcQ",
    "title": "Test Video Title",
    "duration": 212,
    "uploader": "TestChannel",
    "thumbnail": "https://example.com/thumb.jpg",
}


class TestOutputHelper:
    """___ OutputHelper without rich."""

    def test_info_prints(self):
        """___ info() does not raise."""
        out = OutputHelper()
        out.info("test message")

    def test_error_prints(self):
        """___ error() does not raise."""
        out = OutputHelper()
        out.error("test error")

    def test_success_prints(self):
        """___ success() does not raise."""
        out = OutputHelper()
        out.success("done")


class TestMetadataFetcherMocked:
    """___ MetadataFetcher with mocked yt-dlp."""

    def test_fetch_metadata_returns_dict_when_mocked(self):
        """___ Mocked extract_info returns metadata."""
        async def _run():
            input_q = asyncio.Queue()
            output_q = asyncio.Queue()
            logger = logging.getLogger("test")

            with patch("pysrc.optimized.pipeline.stage_metadata.yt_dlp") as mock_ytdl:
                mock_ydl = MagicMock()
                mock_ydl.extract_info.return_value = FAKE_INFO
                mock_ydl.__enter__ = MagicMock(return_value=mock_ydl)
                mock_ydl.__exit__ = MagicMock(return_value=None)
                mock_ytdl.YoutubeDL.return_value = mock_ydl

                fetcher = MetadataFetcher(input_q, output_q, logger, worker_id=0, queue_timeout=2)
                task = {"url": "https://youtube.com/watch?v=xxx", "index": 1}
                return await fetcher._fetch_metadata(task)

        result = asyncio.run(_run())
        assert result is not None
        assert result["id"] == FAKE_INFO["id"]
        assert result["title"] == FAKE_INFO["title"]
        assert result["duration"] == FAKE_INFO["duration"]


class TestAudioConverterLogic:
    """___ AudioConverter pure logic (no ffmpeg)."""

    def test_sanitize_filename(self):
        """___ _sanitize_filename removes invalid chars."""
        input_q = asyncio.Queue()
        output_q = asyncio.Queue()
        logger = logging.getLogger("test")
        converter = AudioConverter(input_q, output_q, Path("/tmp"), logger)
        assert converter._sanitize_filename("Normal Title") == "Normal_Title"
        assert converter._sanitize_filename("Bad/chars\\here") == "Bad_chars_here"
        assert " " not in converter._sanitize_filename("a b c")

    def test_calculate_timeout_from_duration(self):
        """___ _calculate_timeout uses duration when available."""
        input_q = asyncio.Queue()
        output_q = asyncio.Queue()
        logger = logging.getLogger("test")
        converter = AudioConverter(input_q, output_q, Path("/tmp"), logger)
        # ___ 212 sec + 60 buffer = 272, clamped to 120-600
        t = converter._calculate_timeout(212, Path("/tmp/fake.webm"))
        assert 120 <= t <= 600


class TestDownloadPipelineMocked:
    """___ DownloadPipeline init and structure."""

    def test_pipeline_init(self):
        """___ Pipeline initializes with config."""
        config = Config()
        config.metadata_workers = 1
        config.download_workers = 1
        config.convert_workers = 2
        config.embed_workers = 1
        pipeline = DownloadPipeline(config, OutputHelper(), logging.getLogger("test"))
        assert pipeline.total_tasks == 0
        assert pipeline.completed == 0
        assert pipeline.failed == 0
