# ___ Tests for MP3Classifier filename logic:

import pytest
from pysrc.classifier.mp3_classifier import MP3Classifier


class TestClassifierFilenameValidation:
    """Classifier normalize_filename and validate_filename."""

    @pytest.fixture
    def classifier(self):
        """___ Classifier with default config."""
        return MP3Classifier(source_dir=".")

    def test_normalize_collapses_underscores(self, classifier):
        """___ Multiple underscores collapsed to single."""
        result = classifier.normalize_filename("artist___title.mp3")
        assert "___" not in result
        assert ".mp3" in result

    def test_validate_accepts_simple_filename(self, classifier):
        """___ Simple valid filename passes."""
        assert classifier.validate_filename("Artist - Title.mp3") is True

    def test_validate_rejects_path_separators(self, classifier):
        """___ Path separators rejected."""
        assert classifier.validate_filename("artist/title.mp3") is False
        assert classifier.validate_filename("artist\\title.mp3") is False

    def test_validate_requires_mp3_extension(self, classifier):
        """___ Non-mp3 extension rejected."""
        assert classifier.validate_filename("artist - title.txt") is False
