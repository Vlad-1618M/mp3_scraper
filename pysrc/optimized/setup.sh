#!/bin/bash

# YouTube Downloader Pipeline - Quick Setup
# This script helps you get started quickly

set -e

echo "=========================================="
echo "YouTube Audio Downloader - Pipeline Setup"
echo "=========================================="
echo ""

# Check if extracted
if [ ! -d "youtube_downloader" ]; then
    echo "ERROR: youtube_downloader directory not found"
    echo ""
    echo "Please extract the tarball first:"
    echo "  tar -xzf youtube_downloader_pipeline.tar.gz"
    exit 1
fi

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "ERROR: python3 not found"
    echo "Please install Python 3.7+"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "✓ Python $PYTHON_VERSION found"

# Check dependencies
echo ""
echo "Checking dependencies..."

# yt-dlp
if python3 -c "import yt_dlp" 2>/dev/null; then
    YT_DLP_VERSION=$(python3 -c "import yt_dlp; print(yt_dlp.version.__version__)")
    echo "✓ yt-dlp $YT_DLP_VERSION installed"
else
    echo "✗ yt-dlp not installed"
    echo "  Installing: pip3 install yt-dlp"
    pip3 install yt-dlp
fi

# ffmpeg
if command -v ffmpeg &> /dev/null; then
    FFMPEG_VERSION=$(ffmpeg -version 2>&1 | head -1 | awk '{print $3}')
    echo "✓ ffmpeg $FFMPEG_VERSION installed"
else
    echo "✗ ffmpeg not installed"
    echo ""
    echo "Please install ffmpeg:"
    echo "  macOS:   brew install ffmpeg"
    echo "  Ubuntu:  sudo apt install ffmpeg"
    echo "  Windows: Download from https://ffmpeg.org/download.html"
    exit 1
fi

# Optional: rich
if python3 -c "import rich" 2>/dev/null; then
    echo "✓ rich (better UI) installed"
else
    echo "! rich (optional) not installed"
    echo "  For better UI: pip3 install rich"
fi

# Optional: mutagen
if python3 -c "import mutagen" 2>/dev/null; then
    echo "✓ mutagen (metadata) installed"
else
    echo "! mutagen (optional) not installed"
    echo "  For metadata embedding: pip3 install mutagen requests"
fi

echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Quick Start:"
echo ""
echo "  1. Single video:"
echo "     python3 youtube_downloader/main.py \"https://youtube.com/watch?v=VIDEO_ID\""
echo ""
echo "  2. Playlist:"
echo "     python3 youtube_downloader/main.py \"https://youtube.com/playlist?list=PLAYLIST_ID\""
echo ""
echo "  3. Channel videos:"
echo "     python3 youtube_downloader/main.py \"https://youtube.com/@Channel/videos\""
echo ""
echo "  4. Custom performance:"
echo "     python3 youtube_downloader/main.py --download-workers 3 --convert-workers 12 \"URL\""
echo ""
echo "For help:"
echo "  python3 youtube_downloader/main.py --help"
echo ""
echo "For full documentation:"
echo "  cat youtube_downloader/README.md"
echo ""
