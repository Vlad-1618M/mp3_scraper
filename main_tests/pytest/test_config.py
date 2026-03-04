# ___ Tests for pipeline Config dataclass:

import pytest
from pysrc.optimized.core.config import Config


class TestConfig:
    """Config dataclass defaults and properties."""

    def test_config_default_directories(self):
        """___ Default dirs are Path objects."""
        config = Config()
        assert config.download_dir.name == "youtube_audio_downloads"
        assert config.failed_dir.name == "failed_downloads"
        assert config.log_dir.name == "download_logs"
        assert config.temp_dir.name == "temp_downloads"

    def test_config_worker_defaults(self):
        """___ Worker counts within expected range."""
        config = Config()
        assert config.metadata_workers >= 1
        assert config.download_workers >= 1
        assert config.convert_workers >= 2
        assert config.embed_workers >= 1

    def test_config_audio_settings(self):
        """___ Audio format and quality."""
        config = Config()
        assert config.audio_format == "mp3"
        assert config.audio_quality in ("0", "128", "192", "256", "320")

    def test_config_pipeline_enabled(self):
        """___ Pipeline mode always enabled."""
        config = Config()
        assert config.pipeline_enabled is True
