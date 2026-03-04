# ___ Tests for existing MP3 directories (youtube_audio_downloads, etc.):
# ___ Config: pyproject.toml [tool.mp3_scraper.test] mp3_dirs, or env MP3_TEST_DIRS

import pytest
from pysrc.classifier.mp3_classifier import MP3Classifier


class TestMp3Directories:
    """___ Scan and validate configured dirs with .mp3 files."""

    def test_mp3_dirs_exist_or_skip(self, mp3_test_dirs):
        """___ All configured dirs exist (skip if none configured)."""
        if not mp3_test_dirs:
            pytest.skip("No mp3_dirs configured")
        for d in mp3_test_dirs:
            assert d.exists(), f"Configured mp3 dir missing: {d}"
            assert d.is_dir(), f"Not a directory: {d}"

    def test_mp3_dirs_contain_files(self, mp3_test_dirs):
        """___ Dirs with .mp3 files report count; skip if empty."""
        if not mp3_test_dirs:
            pytest.skip("No mp3_dirs configured")
        total = 0
        for d in mp3_test_dirs:
            if not d.exists():
                continue
            mp3s = list(d.rglob("*.mp3"))
            total += len(mp3s)
            if mp3s:
                print(f"\n  {d.name}: {len(mp3s)} .mp3 files")
        if total == 0:
            pytest.skip("No .mp3 files in configured dirs")

    def test_classifier_validates_sample_filenames(self, mp3_test_dirs):
        """___ Classifier validates filename format for a sample of .mp3 files."""
        if not mp3_test_dirs:
            pytest.skip("No mp3_dirs configured")
        classifier = MP3Classifier(source_dir=".")
        all_mp3s = []
        for d in mp3_test_dirs:
            if d.exists():
                all_mp3s.extend(d.rglob("*.mp3"))
        if not all_mp3s:
            pytest.skip("No .mp3 files in configured dirs")
        # ___ Test first 5 filenames:
        sample = all_mp3s[:5]
        for p in sample:
            valid = classifier.validate_filename(p.name)
            assert isinstance(valid, bool)
            if valid:
                print(f"\n  Valid: {p.name}")
            else:
                print(f"\n  Invalid: {p.name}")
