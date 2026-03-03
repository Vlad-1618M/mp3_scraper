# YouTube Audio Downloader & MP3 Organizer

A complete pipeline for downloading audio from YouTube and organizing MP3 files with intelligent artist detection, duplicate handling, and configurable directory structures.

---

## Table of Contents

1. [Overview](#overview)
2. [Project Components](#project-components)
3. [Architecture & Design Decisions](#architecture--design-decisions)
4. [Installation](#installation)
5. [Quick Start](#quick-start)
6. [Detailed Usage](#detailed-usage)
7. [Configuration](#configuration)
8. [Troubleshooting](#troubleshooting)

---

## Overview

This project consists of two main components:

1. **Shell Script (Bash)**: `get_youtube_audio.sh` - Downloads audio from YouTube
2. **Python Script**: `mp3_organizer_enhanced.py` - Organizes MP3 files intelligently

### Why This Architecture?

**Shell for Download:**
- Direct system tool integration (yt-dlp, ffmpeg)
- Minimal overhead for I/O operations
- Simple process management (cleanup, signals)
- Native interaction with filesystem and external binaries

**Python for Organization:**
- Complex data structures (hash maps, decision trees)
- Advanced string processing (Unicode, regex)
- JSON manipulation and config management
- Algorithm implementation (duplicate detection, categorization)

---

## Project Components

### 1. get_youtube_audio.sh

**Purpose:** Download audio from YouTube videos/playlists

**Key Features:**
- Single video or full playlist downloads
- Album detection (5-30 tracks or contains "album"/"full")
- Selective track downloading (specific numbers, ranges, first X, last X)
- Automatic MP3 conversion with metadata
- Thumbnail embedding
- Numbered track naming for albums
- Cleanup on exit/interrupt
- Color-coded status messages

**Dependencies:**
- `yt-dlp` - YouTube download tool
- `ffmpeg` - Audio conversion and metadata handling

**What is yt-dlp?**

[yt-dlp](https://github.com/yt-dlp/yt-dlp) is a feature-rich command-line audio/video downloader forked from youtube-dl with:
- Active development and bug fixes
- Support for 1000+ websites
- Regular updates for YouTube changes
- Advanced filtering and format selection
- Metadata extraction and embedding

**Installation:**
```bash
# macOS (Homebrew)
brew install yt-dlp ffmpeg

# Linux (apt)
sudo apt install yt-dlp ffmpeg

# pip (cross-platform)
pip install yt-dlp
```

**Official Links:**
- GitHub: https://github.com/yt-dlp/yt-dlp
- Documentation: https://github.com/yt-dlp/yt-dlp#readme
- Installation Guide: https://github.com/yt-dlp/yt-dlp#installation

---

### 2. mp3_organizer_enhanced.py

**Purpose:** Organize MP3 files by artist with intelligent processing

**Key Features:**
- Hash-based duplicate detection (MD5)
- Unicode filename support (all languages)
- Fullwidth character normalization (Asian keyboards)
- Multiple artist extraction patterns
- Configurable directory structures
- Timestamped collection management
- Comprehensive logging and reporting
- JSON metadata consolidation

**Dependencies:**
- Python 3.7+ (standard library only, no external packages)

---

## Architecture & Design Decisions

### Why Shell for Downloads?

**1. Direct Tool Integration**
```bash
# Shell: One line, direct execution
yt-dlp --extract-audio --audio-format mp3 "$URL"

# Python equivalent: subprocess overhead
import subprocess
subprocess.run(['yt-dlp', '--extract-audio', '--audio-format', 'mp3', url])
```

**2. Native Process Management**
```bash
# Shell: Built-in signal handling
trap cleanup_temp_files EXIT INT TERM

# Python: Requires signal module, more complex
import signal
signal.signal(signal.SIGINT, cleanup_handler)
```

**3. Filesystem Operations**
```bash
# Shell: Native and fast
mkdir -p "$DIR" && cd "$DIR"
[ -f "$FILE" ] && echo "exists"

# Python: More verbose
from pathlib import Path
Path(dir).mkdir(parents=True, exist_ok=True)
```

**4. Text Processing for Simple Tasks**
```bash
# Shell: Perfect for line-by-line processing
while IFS= read -r line; do
    process_line "$line"
done < file.txt
```

---

### Why Python for Organization?

**1. Complex Data Structures**
```python
# Hash registry for duplicate detection
hash_registry = defaultdict(list)  # hash -> [file_paths]

# Decision tree with lambda conditions
decision_tree = {
    'rules': [
        {'condition': lambda f: f['artist'] != 'Unknown', 'action': 'organize_by_artist'}
    ]
}
```

**2. Unicode and Internationalization**
```python
# Fullwidth character normalization
FULLWIDTH_MAP = {
    '：': ':',  # U+FF1A
    '｜': '|',  # U+FF5C
}

# Regex with Unicode support
re.compile(r'^[\w\s._\-()[\]&,!\']+\.mp3$', re.UNICODE)
```

**3. JSON Configuration Management**
```python
# Deep merge config files
def deep_merge(base, update):
    for key, value in update.items():
        if isinstance(base[key], dict) and isinstance(value, dict):
            deep_merge(base[key], value)
        else:
            base[key] = value
```

**4. Algorithm Implementation**
```python
# MD5 hash calculation with chunking
def calculate_file_hash(file_path):
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()
```

**5. Metadata Extraction with Pattern Matching**
```python
# Priority-based artist extraction
patterns = [
    ('artist_dash_title', r'^(.+) - (.+)$'),
    ('title_parenthesis_artist', r'^(.+)\(([^)]+)\)$'),
    ('fullwidth_pipe', r'^(.+)｜(.+)$')
]
```

---

## Installation

### Prerequisites

```bash
# Check Python version (requires 3.7+)
python3 --version

# Install yt-dlp and ffmpeg
brew install yt-dlp ffmpeg  # macOS
# OR
sudo apt install yt-dlp ffmpeg  # Linux
```

### Project Setup

```bash
# 1. Clone or download the project
cd /path/to/your/music/directory

# 2. Make shell script executable
chmod +x get_youtube_audio.sh

# 3. Verify Python script
python3 -m py_compile mp3_organizer_enhanced.py
```

---

## Quick Start

### Step 1: Download Audio from YouTube

```bash
# Single video
./get_youtube_audio.sh https://youtube.com/watch?v=VIDEO_ID

# Full playlist
./get_youtube_audio.sh https://youtube.com/playlist?list=PLAYLIST_ID
```

**Output:** MP3 files in `youtube_audio_downloads/`

---

### Step 2: Create Configuration

```bash
python3 mp3_organizer_enhanced.py --create-config
```

**Output:** `mp3_organizer_config.json`

---

### Step 3: Edit Configuration (Optional)

Edit `mp3_organizer_config.json`:

```json
{
    "output_directories": {
        "custom_base_name": "youtube_mp3_library",
        "organized_by_first_char": true
    }
}
```

---

### Step 4: Preview Organization

```bash
python3 mp3_organizer_enhanced.py --config mp3_organizer_config.json --preview
```

**Output:** Shows what will happen (no changes made)

---

### Step 5: Organize Files

```bash
python3 mp3_organizer_enhanced.py --config mp3_organizer_config.json
```

**Output:** Organized structure in `youtube_mp3_library/`

---

## Detailed Usage

### get_youtube_audio.sh

#### Basic Usage

```bash
./get_youtube_audio.sh <URL>
```

#### Interactive Features

**Album Detection:**
- Detects playlists with 5-30 tracks
- Detects titles containing "album" or "full"
- Offers selective track download

**Selection Options:**
```
1. All tracks
2. Specific numbers (e.g., 1 3 5)
3. Range (e.g., 1-5)
4. First X tracks (e.g., first 10)
5. Last X tracks (e.g., last 5)
```

#### Output Structure

```
youtube_audio_downloads/
├── 01_Artist - Title.mp3
├── 02_Artist - Title.mp3
└── download_logs/
    └── download_YYYYMMDD_HHMMSS.log
```

#### Status Messages

- `JOB (INFO):` - Information
- `JOB (SUCCESS):` - Successful operation
- `JOB (DOWNLOAD):` - Download in progress
- `JOB (ERROR):` - Error occurred
- `JOB (WARNING):` - Warning message

---

### mp3_organizer_enhanced.py

#### Command Line Arguments

```bash
# Show help
python3 mp3_organizer_enhanced.py --help

# Preview (dry run)
python3 mp3_organizer_enhanced.py --preview

# Use config
python3 mp3_organizer_enhanced.py --config FILE

# Create default config
python3 mp3_organizer_enhanced.py --create-config

# Organize specific directory
python3 mp3_organizer_enhanced.py /path/to/music

# Export metadata
python3 mp3_organizer_enhanced.py --export library.json

# Import metadata
python3 mp3_organizer_enhanced.py --import library.json

# Custom log file
python3 mp3_organizer_enhanced.py --log custom_log.json
```

#### Output Structure

```
youtube_mp3_library/
├── A/
│   ├── ACDC/
│   │   └── song.mp3
│   └── Adele/
├── B/
├── L/
│   └── Limp_Bizkit/
├── Unknown_Artist/
│   └── (files with no artist marker)
├── metadata/
│   ├── invalid_files.mp3
│   └── original_json_files.json
└── logged_data/
    ├── consolidated_metadata_*.json
    ├── organization_summary_*.json
    ├── organization_details_*.json
    └── organizer_log.json
```

---

## Configuration

### Complete Configuration Reference

```json
{
    "filename_cleaning": {
        "normalize_fullwidth_chars": true,
        "replace_multiple_underscores": true
    },
    "invalid_patterns": {
        "forbidden_sequences": ["___", "---", "//", "\\\\"],
        "forbidden_chars": "[\\x00-\\x1f\\x7f]"
    },
    "artist_extraction": {
        "priority_order": [
            "artist_dash_title",
            "title_parenthesis_artist",
            "fullwidth_pipe_separator",
            "title_only"
        ],
        "unknown_artist_directory": "Unknown_Artist",
        "min_title_length": 3
    },
    "output_directories": {
        "metadata_dir": "metadata",
        "log_dir": "logged_data",
        "organized_by_first_char": true,
        "custom_base_name": "youtube_mp3_library",
        "use_timestamp_suffix": false
    },
    "duplicate_handling": {
        "check_hash": true,
        "skip_identical_files": true,
        "rename_pattern": "_duplicate_{count}"
    }
}
```

### Artist Extraction Patterns

**Pattern 1: Artist - Title**
```
Input:  "Pink Floyd - Comfortably Numb.mp3"
Output: Artist: "Pink Floyd", Title: "Comfortably Numb"
```

**Pattern 2: Title (Artist)**
```
Input:  "Formidable (Stromae).mp3"
Output: Artist: "Stromae", Title: "Formidable"
```

**Pattern 3: Title ｜ Artist** (Fullwidth pipe)
```
Input:  "Как работает РЭБ ｜ Андрей Масалович.mp3"
Output: Artist: "Андрей Масалович", Title: "Как работает РЭБ"
```

**Pattern 4: Title only**
```
Input:  "Some Random Title.mp3"
Output: Artist: "Unknown", Title: "Some Random Title"
        → Goes to Unknown_Artist directory
```

### Directory Naming Options

**Option 1: Default (in-place organization)**
```json
"custom_base_name": null
```
Result: Organizes directly in source directory

**Option 2: Custom parent directory**
```json
"custom_base_name": "youtube_mp3_library"
```
Result: All organized files inside `youtube_mp3_library/`

**Option 3: Timestamped collections**
```json
"custom_base_name": "Music_Collection",
"use_timestamp_suffix": true
```
Result: `Music_Collection_20260123_143052/`

**Option 4: Unicode naming**
```json
"custom_base_name": "חלל_זה_חשוב"
"custom_base_name": "Космос_важен"
"custom_base_name": "L'espace_compte"
```
Supports all languages and scripts

---

## Workflow Examples

### Workflow 1: Download and Organize Playlist

```bash
# Step 1: Download playlist
./get_youtube_audio.sh "https://youtube.com/playlist?list=PLAYLIST_ID"
# Output: 50 MP3 files in youtube_audio_downloads/

# Step 2: Preview organization
python3 mp3_organizer_enhanced.py --config youtube_mp3_config.json --preview
# Shows: 45 files by artist, 5 in Unknown_Artist

# Step 3: Organize
python3 mp3_organizer_enhanced.py --config youtube_mp3_config.json
# Creates: youtube_mp3_library/ with organized structure
```

---

### Workflow 2: Incremental Updates

```bash
# Initial run: Organize 500 files
python3 mp3_organizer_enhanced.py --config youtube_mp3_config.json
# Output: 500 files organized

# Download more audio
./get_youtube_audio.sh "https://youtube.com/watch?v=NEW_VIDEO"
# Output: 10 new MP3 files added

# Rerun organizer
python3 mp3_organizer_enhanced.py --config youtube_mp3_config.json
# Output: Organizes 10 new files, skips 500 existing duplicates
# JOB (SKIP): Skipped 500 duplicate files
```

---

### Workflow 3: Different Collections

```bash
# Collection 1: Rock music
# Edit config: "custom_base_name": "Rock_Collection"
python3 mp3_organizer_enhanced.py --config rock_config.json

# Collection 2: Classical music  
# Edit config: "custom_base_name": "Classical_Collection"
python3 mp3_organizer_enhanced.py --config classical_config.json

# Result:
# Rock_Collection/
# Classical_Collection/
```

---

## Troubleshooting

### yt-dlp Issues

**Error: "yt-dlp: command not found"**
```bash
# Install yt-dlp
brew install yt-dlp  # macOS
pip install yt-dlp   # Cross-platform
```

**Error: "Unable to download"**
```bash
# Update yt-dlp (YouTube changes frequently)
pip install -U yt-dlp
# OR
brew upgrade yt-dlp
```

**Error: "Requested format not available"**
```bash
# Check available formats
yt-dlp -F "URL"

# The script uses best audio quality automatically
# If issues persist, check yt-dlp GitHub issues
```

---

### ffmpeg Issues

**Error: "ffmpeg: command not found"**
```bash
# Install ffmpeg
brew install ffmpeg  # macOS
sudo apt install ffmpeg  # Linux
```

**Error: "Conversion failed"**
```bash
# Check ffmpeg version
ffmpeg -version

# Update if old
brew upgrade ffmpeg
```

---

### Python Script Issues

**Error: "No module named 'X'"**
```bash
# Script uses only standard library, no installs needed
# Check Python version
python3 --version  # Must be 3.7+
```

**Error: "Permission denied"**
```bash
# Make script executable
chmod +x mp3_organizer_enhanced.py
```

**Error: "Files not found"**
```bash
# Check you're in the right directory
pwd
ls youtube_audio_downloads/  # Should show MP3 files
```

---

### Configuration Issues

**Files not going to youtube_mp3_library/**
```bash
# Check config file
cat youtube_mp3_config.json | grep custom_base_name
# Should show: "custom_base_name": "youtube_mp3_library"

# If null or missing:
python3 mp3_organizer_enhanced.py --create-config
# Edit the generated config
```

**Duplicates being created**
```bash
# Check duplicate handling in config
{
    "duplicate_handling": {
        "check_hash": true,         ← Must be true
        "skip_identical_files": true ← Must be true
    }
}
```

**Wrong directory names**
```bash
# Edit config to rename directories
"metadata_dir": "your_name_here",
"log_dir": "your_name_here",
"custom_base_name": "your_name_here"
```

---

## Advanced Features

### Hash-Based Duplicate Detection

The organizer uses MD5 hashing to detect identical files:

1. **On first run:** Calculates hash for each MP3 file
2. **On reruns:** Builds registry of existing organized files
3. **Comparison:** Skips files with matching hashes
4. **Collision handling:** Different content with same name gets renamed

**Benefits:**
- No duplicates across multiple runs
- Detects identical files even with different names
- Saves disk space
- Fast comparison (hash vs byte-by-byte)

---

### Unicode Support

Supports filenames in any language:

- **Latin:** English, Spanish, French, German
- **Cyrillic:** Russian, Ukrainian, Bulgarian
- **Hebrew:** עברית
- **Arabic:** العربية
- **CJK:** Chinese (中文), Japanese (日本語), Korean (한국어)
- **Greek:** Ελληνικά
- **And more...**

**Technical:** Uses Python's `re.UNICODE` flag and `\w` character class

---

### Fullwidth Character Normalization

Converts fullwidth Unicode (common in Asian keyboards) to ASCII:

| Fullwidth | ASCII | Code Point |
|-----------|-------|------------|
| ： | : | U+FF1A |
| ｜ | \| | U+FF5C |
| （ | ( | U+FF08 |
| ） | ) | U+FF09 |
| ！ | ! | U+FF01 |

**Why:** Prevents these characters from being flagged as invalid

---

## Performance Notes

### Shell Script Performance

- **Minimal overhead:** Direct process execution
- **I/O efficient:** Native filesystem operations
- **Parallel capable:** Can run multiple instances

### Python Script Performance

- **Hash calculation:** 4KB chunks for memory efficiency
- **Lazy evaluation:** Only processes files when needed
- **Scalable:** Tested with 10,000+ files
- **Memory usage:** ~50MB for 10,000 files

**Benchmark (10,000 files):**
- First run: ~2-3 minutes (hash calculation + organization)
- Subsequent runs: ~30-60 seconds (duplicate detection + new files)

---

## Project Structure

```
project/
├── get_youtube_audio.sh           # Download script
├── mp3_organizer_enhanced.py      # Organization script
├── youtube_mp3_config.json        # Configuration
├── README.md                      # This file
├── SETUP_GUIDE.md                 # Quick setup guide
├── CONFIG_GUIDE.md                # Detailed config reference
├── youtube_audio_downloads/       # Downloaded files (created by shell script)
└── youtube_mp3_library/           # Organized files (created by Python script)
    ├── A/, B/, C/, ...
    ├── Unknown_Artist/
    ├── metadata/
    └── logged_data/
```

---

## Contributing

This is a personal project, but suggestions and improvements are welcome.

### Reporting Issues

When reporting issues, include:
1. Operating system and version
2. Python version (`python3 --version`)
3. yt-dlp version (`yt-dlp --version`)
4. Full error message
5. Configuration file (if relevant)

---

## License

This project uses:
- **yt-dlp:** Unlicense (Public Domain)
- **ffmpeg:** LGPL/GPL
- **Project scripts:** Use freely, modify as needed

---

## Credits

- **yt-dlp:** https://github.com/yt-dlp/yt-dlp
- **ffmpeg:** https://ffmpeg.org/
- **Developed for:** Personal music library management

---

## Version History

- **v1.0** - Initial release
  - Shell script for YouTube downloads
  - Basic Python organizer
  
- **v2.0** - Enhanced version
  - Hash-based duplicate detection
  - Unicode support
  - Configurable directory structures
  - Comprehensive logging
  - Fullwidth character normalization

---

## FAQ

**Q: Why not use a Python library for YouTube downloads?**
A: Shell + yt-dlp is simpler, more maintainable, and benefits from yt-dlp's active development and bug fixes.

**Q: Can I use this for video files?**
A: The shell script downloads audio only. Modify `--extract-audio` flag for video support.

**Q: Does this work on Windows?**
A: The shell script requires bash (use Git Bash or WSL). Python script works natively on Windows.

**Q: How do I update yt-dlp?**
A: `pip install -U yt-dlp` or `brew upgrade yt-dlp`

**Q: Can I organize existing MP3 files (not from YouTube)?**
A: Yes! Point the Python script to any directory with MP3 files.

**Q: What if artist extraction fails?**
A: Files go to `Unknown_Artist/` directory for manual review.

**Q: How do I backup my organization?**
A: Use `--export library.json` to save metadata, copy the organized directory.

---

## Support

For issues or questions:
1. Check Troubleshooting section
2. Review CONFIG_GUIDE.md
3. Check yt-dlp documentation for download issues
4. Review Python script logs in `logged_data/`

---

**Happy organizing!**