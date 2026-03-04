# YouTube Audio Archiver + MP3 Classifier:

**A complete pipeline for reducing YouTube's digital footprint while building a personalized, offline audio library with intelligent organization.**

---

## Table of Contents

1. [Why This Project Exists](#why-this-project-exists)
2. [What It Does](#what-it-does)
3. [Architecture & Design Philosophy](#architecture--design-philosophy)
4. [Algorithms & Techniques](#algorithms--techniques)
5. [Installation](#installation)
6. [Quick Start](#quick-start)
7. [Detailed Usage](#detailed-usage)
8. [Configuration](#configuration)
9. [Troubleshooting](#troubleshooting)

---

## Why Did I do this ?

### Problem:

**YouTube's recommendation algorithm optimizes for engagement ( e.g endelss scroll), not for your actual interests.**<br>
As someone who primarily **listens to YouTube content** (lectures, music, podcasts) rather than watches, I faced several issues and got tired of it:

1. **Digital Footprint Growth**: Every view, pause, and skip trains YouTube's algorithm:
2. **Algorithmic Manipulation**: Recommendations driven by engagement metrics, not genuine interest:
3. **Content Volatility**: Videos disappear, channels get deleted, content becomes unavailable:
4. **Privacy Concerns**: Persistent tracking of listening habits:
5. **Forced Interface**: Must use YouTube's interface even when only audio is needed:

### Solution:

**Download audio content, organize it intelligently offline, and regain control over your media consumption, reduce recommendations,keep it clean:**

This project provides:
- **Zero algorithmic influence**: No recommendations, no tracking, no manipulation:
- **Permanent archive**: Content stays available regardless of YouTube's decisions:
- **Privacy**: Listen offline without revealing behavior patterns:
- **Efficient storage**: Audio-only files are 10x smaller than video:
- **Smart organization**: Automated classification by artist/speaker:
- **Flexible access**: Use any audio player, sync to devices, no internet required:

### Personal Use Case

> "I don't watch YouTube—I listen to it. <br>
Lectures, music, interviews, educational content. <br>
YouTube doesn't distinguish between viewers and listeners. <br>
The recommendation algorithm kept pulling me into irrelevant content, and valuable videos would disappear:<br> 
I needed a way to archive what matters to me, organize it intelligently, and listen without feeding the algorithm with my prefs as data choices:"

This tool solves that problem:

---

## What It Does:

### Two-Stage Pipeline:

```
Stage 1: Download          Stage 2: Classify & Organize
┌─────────────┐            ┌──────────────────┐
│   YouTube   │            │   Downloads/     │
│   Videos    │──────────> │   928 MP3 files  │
│ Playlists   │  (bash)    │   (unsorted)     │
└─────────────┘            └──────────────────┘
                                    │
                                    │ (python)
                                    │
                           ┌────────▼─────────┐
                           │  MP3Classifier   │
                           │  Decision Tree   │
                           │  Hash Registry   │
                           │  Unicode Handler │
                           └────────┬─────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
            ┌───────▼────────┐            ┌────────▼────────┐
            │   Organized/   │            │   Metadata/     │
            │   580 files    │            │   Invalid files │
            │   By Artist    │            │   Logs          │
            └────────────────┘            └─────────────────┘
```

### Component 1: Audio Downloader (Bash)

**What:** Downloads audio from YouTube with intelligent selection:

- Single video or full playlist support:
- Album detection (5-30 tracks or keyword "album"):
- Selective track download (specific numbers, ranges, first/last N):
- Automatic MP3 conversion with metadata:
- Thumbnail embedding as album art:
- Sequential numbering for playlists:
- Progress tracking and logging:

**Output:** Raw MP3 files in `youtube_audio_downloads/`

---

### Component 2: MP3Classifier (Python)

**What:** Classifies and organizes MP3 files using decision tree logic and multiple algorithms:

- **Decision Tree Classification**: Multi-rule priority system for file routing:
- **Hash-Based Deduplication**: MD5 fingerprinting to detect identical content:
- **Unicode Normalization**: Handles filenames in any language (Cyrillic, CJK, Hebrew, Arabic):
- **Pattern Matching**: Multiple artist extraction strategies with fallback:
- **Configurable Routing**: Flexible directory structures and naming schemes:
- **Metadata Consolidation**: Aggregates JSON metadata from downloads:
- **Comprehensive Logging**: Detailed reports for every operation:

**Output:** Organized library (default: `processed_mp3_library/` in source dir, configurable via `custom_base_name`)

---

## Architecture & Design Philosophy:

### Why Bash for Downloads?

**Downloads are I/O-bound operations that benefit from direct system tool integration.**

```bash
# Bash: Direct execution, zero overhead
yt-dlp --extract-audio --audio-format mp3 "$URL"

# Python equivalent: subprocess overhead + error handling complexity
import subprocess
result = subprocess.run(['yt-dlp', '--extract-audio', '--audio-format', 'mp3', url], capture_output=True, check=True)
```

**Advantages:**
1. **Native process management**: `trap` for cleanup, signal handling built-in
2. **Filesystem operations**: `mkdir`, `cd`, `mv` are primitive operations
3. **Text stream processing**: `grep`, `sed`, `awk` for logs and output parsing
4. **Simple dependencies**: Just needs `yt-dlp` and `ffmpeg` in PATH
5. **Maintainability**: 200 lines vs 500+ lines in Python for same functionality

**When to use Bash:**
- Orchestrating external tools
- File operations and movement
- Simple conditional logic
- I/O-heavy workflows

---

### Why Python for Classification?

**Organization requires some algorithms, data structures, and string processing:**

```python
# Python: Natural expression of complex logic
decision_tree = {
    'rules': [
        {
            'condition': lambda f: not f['valid_filename'],
            'priority': 1,
            'action': 'move_to_metadata'
        },
        {
            'condition': lambda f: f['artist'] != 'Unknown' and f['valid_filename'],
            'priority': 2,
            'action': 'organize_by_artist'
        }
    ]
}
```

**Advantages:**
1. **Data structures**: Hash maps, decision trees, priority queues
2. **Unicode handling**: Native UTF-8, regex with `\w` includes all scripts
3. **Algorithm implementation**: MD5 hashing, pattern matching, normalization
4. **JSON manipulation**: Deep merge, config validation, report generation
5. **Object-oriented design**: `MP3Classifier` encapsulates state and behavior

**When to use Python:**
- Complex decision logic
- Data transformation and normalization
- Algorithm implementation
- Structured configuration
- Comprehensive error handling

---

## Algorithms & Techniques

### 1. Decision Tree Classification

**Algorithm:** Priority-based rule evaluation with lambda predicates

**How it works:**
```python
class MP3Classifier:
    def build_decision_tree(self) -> Dict:
        """
        Constructs a priority-ordered decision tree for file routing.
        Rules are evaluated in priority order; first match wins.
        """
        return {
            'rules': [
                # Priority 1: Invalid filenames → metadata
                {
                    'condition': lambda f: not f['valid_filename'],
                    'priority': 1,
                    'action': 'move_to_metadata',
                    'description': 'Move files with invalid characters to metadata'
                },
                # Priority 2: Known artist → organize by artist
                {
                    'condition': lambda f: f['artist'] != 'Unknown' and f['valid_filename'],
                    'priority': 2,
                    'action': 'organize_by_artist',
                    'description': 'Organize by known artist'
                },
                # Priority 3: Unknown artist → Unknown_Artist directory
                {
                    'condition': lambda f: f['artist'] == 'Unknown' and f['valid_filename'],
                    'priority': 3,
                    'action': 'organize_unknown_artist',
                    'description': 'Organize to Unknown Artist directory'
                },
                # Priority 99: Catch-all → metadata
                {
                    'condition': lambda f: True,
                    'priority': 99,
                    'action': 'move_to_metadata',
                    'description': 'Move unrecognized files to metadata'
                }
            ]
        }
```

**Why this approach:**
- **Explicit priority**: Higher-priority rules evaluated first
- **Lambda predicates**: Flexible conditions without if/elif chains
- **Extensible**: Add new rules without modifying core logic
- **Testable**: Each rule is independent and can be unit tested
- **Auditable**: Logs show which rule matched for each file

**Time Complexity:** O(n × r) where n = files, r = rules (typically r = 4)

---

### 2. Hash-Based Duplicate Detection

**Algorithm:** MD5 fingerprinting with collision-resistant registry

**How it works:**
```python
def calculate_file_hash(self, file_path: Path) -> str:
    """
    Calculates MD5 hash of file content using chunked reading.
    
    Why MD5?
    - Fast: 150-300 MB/s on modern hardware
    - Sufficient: Collision probability negligible for local library
    - Standard: 128-bit digest, widely supported
    - Memory-efficient: 4KB chunks avoid loading entire file
    
    Time Complexity: O(n) where n = file size
    Space Complexity: O(1) - constant memory regardless of file size
    """
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        # Read in 4KB chunks for memory efficiency
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def build_hash_registry(self):
    """
    Builds hash --> file paths mapping for O(1) duplicate detection.
    
    Registry structure:
    {
        'a1b2c3...': ['/path/to/file1.mp3'],
        'd4e5f6...': ['/path/to/file2.mp3', '/path/to/duplicate.mp3']
    }
    
    Why defaultdict(list)?
    - Multiple files can have same hash (legitimate duplicates)
    - O(1) lookup for duplicate detection
    - O(1) insertion for new hashes
    """
    hash_registry = defaultdict(list)
    for file_path in organized_files:
        file_hash = self.calculate_file_hash(file_path)
        hash_registry[file_hash].append(str(file_path))
    return hash_registry
```

**Duplicate Detection Strategy:**

1. **First run:** Calculate hash for each new file
2. **Registry check:** O(1) lookup in hash registry
3. **Collision handling:**
   - Same hash + same name → Skip (true duplicate)
   - Same hash + different name → Skip with warning
   - Different hash + same name → Rename with suffix

**Why not SHA-256?**
- MD5 is 2-3x faster than SHA-256
- Cryptographic security not required (local library, no adversarial input)
- Collision resistance sufficient for < 1 million files

**Performance:**
- **Hash calculation:** 150-300 MB/s on SSD
- **Lookup:** O(1) average case
- **Memory:** ~100 bytes per file (hash + path)
- **Benchmark:** 10,000 files hashed in ~30 seconds on modern hardware

---

### 3. Unicode Normalization & Validation

**Algorithm:** Fullwidth character mapping + permissive regex validation

**Problem:**
YouTube filenames contain Unicode characters from many scripts:
- **CJK fullwidth:** `：？！` (common on Asian keyboards)
- **Typographic quotes:** `" " ' '` (U+201C, U+201D, U+2018, U+2019)
- **Special dashes:** `– —` (EN DASH U+2013, EM DASH U+2014)
- **Cyrillic, Hebrew, Arabic:** All valid but need proper handling

**Solution:**

```python
# Fullwidth → ASCII mapping (30+ characters)
FULLWIDTH_MAP = {
    '\uff1a': ':',   # ： → :
    '\uff1f': '?',   # ？ → ?
    '\uff01': '!',   # ！ → !
    '\uff5c': '|',   # ｜ → |
    '\uff0a': '*',   # ＊ → *
    '\u2013': '-',   # – → - (EN DASH)
    '\u2014': '-',   # — → - (EM DASH)
    '\u2018': "'",   # ' → ' (LEFT SINGLE QUOTE)
    '\u2019': "'",   # ' → ' (RIGHT SINGLE QUOTE)
    '\u201c': '"',   # " → " (LEFT DOUBLE QUOTE)
    '\u201d': '"',   # " → " (RIGHT DOUBLE QUOTE)
    # ... 20+ more mappings
}

def normalize_filename(self, filename: str) -> str:
    """
    Normalizes Unicode characters to ASCII equivalents.
    
    Algorithm:
    1. Replace fullwidth characters (O(n × m) where m = map size)
    2. Collapse long sequences: _{10,} → _ (regex O(n))
    3. Collapse multiple underscores: __ → _ (regex O(n))
    
    Why not Unicode NFD/NFC normalization?
    - NFD/NFC handles combining characters (e.g., é → e + ´)
    - Doesn't handle fullwidth CJK characters
    - Custom mapping gives us control over edge cases
    
    Time Complexity: O(n) where n = filename length
    """
    normalized = filename
    
    # Step 1: Fullwidth → ASCII
    for fullwidth, ascii_char in self.FULLWIDTH_MAP.items():
        normalized = normalized.replace(fullwidth, ascii_char)
    
    # Step 2: Collapse extremely long sequences (prevents rejection)
    normalized = re.sub(r'_{10,}', '_', normalized)
    normalized = re.sub(r'-{10,}', '-', normalized)
    
    # Step 3: Collapse multiple underscores
    normalized = re.sub(r'__+', '_', normalized)
    
    return normalized

def validate_filename(self, filename: str) -> bool:
    """
    Validates filename using permissive regex.
    
    Philosophy: "Allow everything except known dangerous characters"
    
    Excludes ONLY:
    - Control characters: \x00-\x1f (null, tab, newline, etc.)
    - Delete character: \x7f
    - Path separators: / \ (prevent directory traversal)
    
    Allows:
    - All Unicode scripts (\w with re.UNICODE flag)
    - Punctuation: | : ; , . ! ? * " ' # @ % + = - _ ( ) [ ] { }
    - Spaces and printable ASCII
    
    Why permissive?
    - YouTube uses diverse character sets globally
    - Better to organize first, clean later if needed
    - Restrictive regex caused 108 files to fail → reduced to 10-20
    
    Time Complexity: O(n) where n = filename length (regex match)
    """
    normalized = self.normalize_filename(filename)
    
    # Check forbidden sequences (_____, ----, //, \\)
    if self.invalid_pattern.search(normalized):
        return False
    
    # Permissive validation: exclude only dangerous chars
    valid_pattern = re.compile(
        r'^[^\x00-\x1f\x7f/\\]+\.mp3$',
        re.IGNORECASE | re.UNICODE
    )
    
    return bool(valid_pattern.match(normalized))
```

**Before & After:**

| Original Filename | Normalized | Result |
|-------------------|------------|--------|
| `НА БАЗЕ： вопрос？.mp3` | `НА БАЗЕ: вопрос?.mp3` | Valid |
| `＊free＊ nu metal.mp3` | `*free* nu metal.mp3` |  Valid |
| `Artist – Title.mp3` | `Artist - Title.mp3` | Valid |
| `Title ｜ Artist.mp3` | `Title \| Artist.mp3` |  Valid |
| `_______________1_file.mp3` | `_1_file.mp3` |  Valid (collapsed) |

**Impact:**
- **Before fix:** 108 files rejected to metadata
- **After fix:** 10-20 files rejected (truly invalid)
- **Success rate:** 88% → 98%

---

### 4. Pattern-Based Artist Extraction

**Algorithm:** Priority-ordered regex patterns with fallback chain

**How it works:**
```python
def extract_audio_metadata(self, filename: str) -> Dict[str, Any]:
    """
    Extracts artist and title using multiple extraction strategies.
    
    Algorithm:
    1. Try patterns in priority order (configurable)
    2. First successful extraction wins
    3. Fallback to "Unknown" if all fail
    
    Why priority order?
    - Some patterns are more reliable (e.g., "Artist - Title")
    - User can customize priority based on their collection
    - Handles edge cases gracefully
    
    Time Complexity: O(p × n) where p = patterns, n = filename length
                     Typically p = 4, so effectively O(n)
    """
    
    # Priority order from config (user-customizable)
    patterns = self.config['artist_extraction']['priority_order']
    
    for pattern_name in patterns:
        
        # Pattern 1: "Artist - Title.mp3" (most common)
        if pattern_name == "artist_dash_title":
            if ' - ' in filename:
                parts = filename.split(' - ', 1)
                return {
                    'artist': parts[0].strip(),
                    'title': parts[1].strip()
                }
        
        # Pattern 2: "Title (Artist).mp3" (common for singles)
        elif pattern_name == "title_parenthesis_artist":
            match = re.search(r'\(([^)]+)\)\s*$', filename)
            if match:
                return {
                    'artist': match.group(1).strip(),
                    'title': filename[:match.start()].strip()
                }
        
        # Pattern 3: "Title ｜ Artist.mp3" (CJK convention)
        elif pattern_name == "fullwidth_pipe_separator":
            if '|' in filename:  # Normalized from ｜
                parts = filename.split('|', 1)
                if len(parts) == 2:
                    return {
                        'title': parts[0].strip(),
                        'artist': parts[1].strip()
                    }
        
        # Pattern 4: Fallback - treat entire filename as title
        elif pattern_name == "title_only":
            return {
                'artist': 'Unknown',
                'title': filename.strip()
            }
    
    # Should never reach here (title_only catches all)
    return {'artist': 'Unknown', 'title': filename}
```

**Pattern Examples:**

```
Input:  "Pink Floyd - Comfortably Numb.mp3"
Match:  artist_dash_title
Output: artist="Pink Floyd", title="Comfortably Numb"
Route:  youtube_mp3_library/Pink_Floyd/

Input:  "Formidable (Stromae).mp3"
Match:  title_parenthesis_artist
Output: artist="Stromae", title="Formidable"
Route:  youtube_mp3_library/Stromae/

Input:  "Как работает РЭБ ｜ Андрей Масалович.mp3"
Match:  fullwidth_pipe_separator
Output: artist="Андрей Масалович", title="Как работает РЭБ"
Route:  youtube_mp3_library/Андрей_Масалович/

Input:  "Random Lecture About Science.mp3"
Match:  title_only
Output: artist="Unknown", title="Random Lecture About Science"
Route:  youtube_mp3_library/Unknown_Artist/
```

**Why not metadata tags (ID3)?**
- YouTube downloads often lack proper ID3 tags
- Filename is more reliable source of truth
- yt-dlp extracts metadata to filename
- Parsing filename is faster than reading ID3 tags

**Customization:**
Users can reorder patterns in config based on their collection:
```json
"priority_order": [
    "fullwidth_pipe_separator",  // Try CJK format first
    "artist_dash_title",          // Then Western format
    "title_parenthesis_artist",   // Then parenthesis format
    "title_only"                  // Final fallback
]
```

---

### 5. Directory Structure Generation

**Algorithm:** Hierarchical path construction with Unicode safety

**How it works:**
```python
def generate_target_directory(self, file_info: Dict, action: str) -> Path:
    """
    Generates target directory path based on classification action.
    
    Directory hierarchy:
    1. Base directory (custom_base_name or source directory)
    2. Optional first-character grouping (A/, B/, C/)
    3. Artist directory (cleaned, underscored)
    
    Example paths:
    - organized_by_first_char=true:  youtube_mp3_library/P/Pink_Floyd/
    - organized_by_first_char=false: youtube_mp3_library/Pink_Floyd/
    
    Algorithm complexity: O(1) - just string operations
    """
    
    if action == 'move_to_metadata':
        return self.metadata_dir
    
    if action == 'organize_by_artist':
        artist = file_info['artist']
        
        # Clean artist name: remove special chars, replace spaces
        artist_clean = re.sub(r'[^\w\s-]', '', artist).strip()
        artist_clean = re.sub(r'\s+', '_', artist_clean)
        
        if self.config['output_directories']['organized_by_first_char']:
            # Two-level hierarchy: A/Artist/
            first_char = self.get_artist_directory_char(artist)
            return self.organized_root / first_char / artist_clean
        else:
            # Flat hierarchy: Artist/
            return self.organized_root / artist_clean
    
    if action == 'organize_unknown_artist':
        unknown_dir = self.config['artist_extraction']['unknown_artist_directory']
        return self.organized_root / unknown_dir
    
    return self.metadata_dir  # Fallback

def get_artist_directory_char(self, artist: str) -> str:
    """
    Extracts first character for directory grouping.
    
    Logic:
    - Latin alphabet: A-Z
    - Numbers: 0-9
    - Other Unicode: Use first character as-is (Cyrillic, CJK, etc.)
    - Special characters: '_'
    
    Examples:
    - "Pink Floyd" → "P"
    - "Адель" → "А" (Cyrillic A)
    - "中島美嘉" → "中"
    - "2Pac" → "0-9"
    - "#hashtag" → "_"
    """
    if not artist or artist == 'Unknown':
        return self.config['artist_extraction']['unknown_artist_directory']
    
    first_char = artist[0].upper()
    
    if first_char.isalpha():
        return first_char
    elif first_char.isdigit():
        return '0-9'
    else:
        return '_'
```

**Directory Structures:**

**Option 1: Grouped by first character** (organized_by_first_char: true)
```
youtube_mp3_library/
├── A/
│   ├── ACDC/
│   ├── Adele/
│   └── Alicia_Keys/
├── B/
│   └── Beatles/
├── L/
│   └── Linkin_Park/
├── А/  (Cyrillic A)
│   └── Адель/
├── 中/
│   └── 中島美嘉/
├── 0-9/
│   └── 2Pac/
└── Unknown_Artist/
```

**Option 2: Flat structure** (organized_by_first_char: false)
```
youtube_mp3_library/
├── ACDC/
├── Adele/
├── Beatles/
├── Linkin_Park/
├── Адель/
├── 中島美嘉/
├── 2Pac/
└── Unknown_Artist/
```

**Unicode safety:**
- All paths use UTF-8 encoding
- `Path` objects handle Unicode natively
- Works on macOS, Linux, Windows (with proper locale)

---

## Installation:

### Prerequisites

**System Requirements:**
- Python 3.10+ (uses pathlib, typing, asyncio patterns)
- Bash 4.0+ (macOS/Linux native, Windows WSL/Git Bash)
- 100MB+ free disk space per hour of audio

**External Tools:**
```bash
# Check Python version
python3 --version  # Must be 3.10+

# Install yt-dlp (YouTube downloader)
brew install yt-dlp      # macOS
pip install yt-dlp       # Cross-platform
sudo apt install yt-dlp  # Linux

# Install ffmpeg (audio conversion)
brew install ffmpeg      # macOS
sudo apt install ffmpeg  # Linux
```

**What is yt-dlp?**

[yt-dlp](https://github.com/yt-dlp/yt-dlp) is a fork of youtube-dl with active development:
- **Supports:** 1000+ websites (YouTube, SoundCloud, Vimeo, etc.)
- **Features:** Format selection, metadata extraction, playlist support
- **Updates:** Weekly releases to handle YouTube API changes
- **License:** Public Domain (Unlicense)

---

### Project Setup

Run from **project root** (where `pysrc/` and `shell_scripts/` live):

```bash
# 1. Ensure scripts are executable
chmod +x shell_scripts/get_youtube_audio.sh

# 2. Verify classifier runs
python3 pysrc/classifier/mp3_classifier.py --help
```

---

## Quick Start and HOw To:

### Step 1: Download Audio

```bash
# Single video
./shell_scripts/get_youtube_audio.sh https://youtube.com/watch?v=VIDEO_ID

# Full playlist
./shell_scripts/get_youtube_audio.sh https://youtube.com/playlist?list=PLAYLIST_ID

# Album detection: If playlist has 5-30 tracks or "album" in title,
# you'll be prompted to select specific tracks or download all
```

**Output:** MP3 files in `youtube_audio_downloads/`

---

### Step 2: Configuration (Optional)

You can run without a config file (uses built-in defaults), or create one:

```bash
# Create default config file (classifier_config.json)
python3 pysrc/classifier/mp3_classifier.py --dir /path/to/mp3s --create-config
```

**Output:** `classifier_config.json` in the specified directory. You can also create configs manually with different names (e.g. `my_config.json`) and pass them via `--config`. See [Config Options](#config-options).

---

### Step 3: Customize Configuration (Optional)

Edit `classifier_config.json` (or your config file):

```json
{
    "output_directories": {
        "custom_base_name": "processed_mp3_library",
        "organized_by_first_char": false
    }
}
```

---

### Step 4: Preview Classification

```bash
python3 pysrc/classifier/mp3_classifier.py --dir /path/to/mp3s --config classifier_config.json --preview
```

**Output:**
```
JOB (ORGANIZE): Applying Decision Tree Logic to 928 files
JOB (STATS): Organization Statistics
   Total files processed: 928
   Files organized by artist: 580
   Files in Unknown_Artist: 320
   Invalid files moved to metadata: 28
   Duplicate files skipped: 0
```

---

### Step 5: Organize Files

```bash
python3 pysrc/classifier/mp3_classifier.py --dir /path/to/mp3s --config classifier_config.json
```

**Output:** Organized structure (e.g. `processed_mp3_library/` in source dir)

---

## Detailed Usage

### Download Script: get_youtube_audio.sh

#### Command Line Usage

```bash
./shell_scripts/get_youtube_audio.sh <YOUTUBE_URL>
```

#### Interactive Features

**1. Album Detection**

When downloading playlists, the script detects albums:
- **Track count:** 5-30 tracks
- **Keywords:** Title contains "album", "full album", "compilation"

**2. Selective Track Download**

Options when album detected:
```
Album detected: "Best of Pink Floyd" (15 tracks)

Selection options:
  all           - Download all 15 tracks
  1 5 10        - Download tracks 1, 5, and 10
  1-5           - Download tracks 1 through 5
  first 10      - Download first 10 tracks
  last 5        - Download last 5 tracks

Your selection:
```

**3. Automatic Numbering**

Tracks are numbered sequentially:
```
01_Pink_Floyd_-_Comfortably_Numb.mp3
02_Pink_Floyd_-_Another_Brick_in_the_Wall.mp3
03_Pink_Floyd_-_Wish_You_Were_Here.mp3
```

#### Output Structure

```
youtube_audio_downloads/
├── 01_Artist_-_Title.mp3
├── 02_Artist_-_Title.mp3
├── 03_Artist_-_Title.mp3
└── download_logs/
    └── download_20260125_143052.log
```

#### Status Messages

| Prefix | Meaning | Example |
|--------|---------|---------|
| `JOB (INFO):` | Information | Video details, track count |
| `JOB (SUCCESS):` | Success | Download complete |
| `JOB (DOWNLOAD):` | In progress | Downloading track 5/10 |
| `JOB (ERROR):` | Error | Download failed, check log |
| `JOB (WARNING):` | Warning | Low disk space |

---

### Classification Script: mp3_classifier.py

#### Command Line Arguments

Run from **project root**:

```bash
# Show help
python3 pysrc/classifier/mp3_classifier.py --help

# Preview (dry run - no changes)
python3 pysrc/classifier/mp3_classifier.py --dir /path/to/mp3s --preview

# Use custom config
python3 pysrc/classifier/mp3_classifier.py --dir /path/to/mp3s --config classifier_config.json

# Create default config
python3 pysrc/classifier/mp3_classifier.py --dir /path/to/mp3s --create-config

# Organize specific directory
python3 pysrc/classifier/mp3_classifier.py --dir /path/to/downloads

# Export metadata for backup
python3 pysrc/classifier/mp3_classifier.py --dir /path/to/mp3s --export library_backup.json

# Import metadata from backup
python3 pysrc/classifier/mp3_classifier.py --dir /path/to/mp3s --import library_backup.json

# Custom log file
python3 pysrc/classifier/mp3_classifier.py --dir /path/to/mp3s --log classification_20260125.json
```

#### Classification Flow

```
1. Scan Directory
   ├─ Find all .mp3 files
   ├─ Find all .json files (metadata)
   └─ Count: 928 MP3 files found

2. Extract Features
   ├─ Normalize filename (Unicode → ASCII)
   ├─ Calculate MD5 hash
   ├─ Extract artist/title (pattern matching)
   ├─ Validate filename (regex check)
   └─ Build feature vector

3. Build Decision Tree
   ├─ Priority 1: Invalid filenames → metadata
   ├─ Priority 2: Known artist → organize by artist
   ├─ Priority 3: Unknown artist → Unknown_Artist
   └─ Priority 99: Catch-all → metadata

4. Build Hash Registry (if duplicate detection enabled)
   ├─ Scan existing organized files
   ├─ Calculate hashes
   └─ Registry: 500 unique hashes

5. Apply Decision Tree
   ├─ For each file:
   │   ├─ Evaluate rules by priority
   │   ├─ First matching rule wins
   │   └─ Determine target directory
   └─ Generate action plan

6. Execute Actions
   ├─ Check for duplicates (hash lookup)
   ├─ Generate unique filenames if collision
   ├─ Copy files to target directories
   └─ Update hash registry

7. Consolidate Metadata
   ├─ Aggregate all .json files
   ├─ Save to consolidated_metadata.json
   └─ Move originals to metadata directory

8. Generate Reports
   ├─ Organization summary
   ├─ Detailed action log
   ├─ Artist distribution
   └─ Error report
```

#### Output Structure

```
processed_mp3_library/   # or custom_base_name from config
├── Linkin_Park/
│   ├── Somewhere_I_Belong.mp3
│   ├── Breaking_the_Habit.mp3
│   └── Numb.mp3
├── Pink_Floyd/
│   ├── Comfortably_Numb.mp3
│   └── Wish_You_Were_Here.mp3
├── Адель/  (Cyrillic - Adele in Russian)
│   └── Hello.mp3
├── Unknown_Artist/
│   ├── Random_Lecture_01.mp3
│   └── Podcast_Episode_42.mp3
├── __coroutine_metadata/
│   ├── invalid_filename_with_控制字符.mp3
│   └── original_download_metadata.json
└── __process_logged_data/
    ├── organizer_log.json
    ├── organization_summary_20260125_143052.json
    ├── organization_details_20260125_143052.json
    └── consolidated_metadata_20260125_143052.json
```

---

## Configuration

### Config Options

The classifier supports three ways to configure behavior:

1. **Built-in defaults** — Run without `--config` to use the default configuration embedded in the code.

```bash
python3 pysrc/classifier/mp3_classifier.py --dir /path/to/mp3s
```

2. **Create config file** — Use `--create-config` to write `classifier_config.json` in the source directory.

```bash
python3 pysrc/classifier/mp3_classifier.py --create-config
```

3. **Custom config files** — Use `--config` with any filename. Create or copy configs manually (e.g. `strict_config.json`, `playlist_config.json`).

```bash
python3 pysrc/classifier/mp3_classifier.py --dir /path/to/mp3s --config my_config.json
```

### Complete Configuration Reference

Create the default config file and view it:

```bash
python3 pysrc/classifier/mp3_classifier.py --create-config
cat classifier_config.json
```

**Default structure:**

```json
{
    "filename_cleaning": {
        "normalize_fullwidth_chars": true,
        "replace_multiple_underscores": true
    },
    "invalid_patterns": {
        "forbidden_sequences": ["____", "----", "//", "\\\\"],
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
        "metadata_dir": "__coroutine_metadata",
        "log_dir": "__process_logged_data",
        "organized_by_first_char": false,
        "custom_base_name": "processed_mp3_library",
        "use_timestamp_suffix": false
    },
    "duplicate_handling": {
        "check_hash": true,
        "skip_identical_files": true,
        "rename_pattern": "_duplicate_{count}"
    }
}
```

### Configuration Explained

#### Section 1: Filename Cleaning

```json
"filename_cleaning": {
    "normalize_fullwidth_chars": true,
    "replace_multiple_underscores": true
}
```

**normalize_fullwidth_chars:**
- Converts fullwidth Unicode → ASCII (： → :, ？ → ?)
- Essential for CJK keyboard input compatibility
- Uses FULLWIDTH_MAP with 30+ character mappings

**replace_multiple_underscores:**
- Collapses __ → _ and _{10,} → _
- Prevents files like `file________name.mp3` from being rejected
- Applied after fullwidth normalization

---

#### Section 2: Invalid Patterns

```json
"invalid_patterns": {
    "forbidden_sequences": ["____", "----", "//", "\\\\"],
    "forbidden_chars": "[\\x00-\\x1f\\x7f]"
}
```

**forbidden_sequences:**
- Rejects files with 4+ consecutive characters
- `____` → 4+ underscores (not 3, allows `___`)
- `----` → 4+ dashes (not 3, allows `---`)
- `//` → Prevents path traversal attacks
- `\\\\` → Prevents Windows path issues

**forbidden_chars:**
- Control characters: `\x00-\x1f` (null, tab, newline, etc.)
- Delete character: `\x7f`
- These cannot be used in filenames on most systems

---

#### Section 3: Artist Extraction

```json
"artist_extraction": {
    "priority_order": [
        "artist_dash_title",
        "title_parenthesis_artist",
        "fullwidth_pipe_separator",
        "title_only"
    ],
    "unknown_artist_directory": "Unknown_Artist",
    "min_title_length": 3
}
```

**priority_order:**
Order matters! <br>Patterns are tried sequentially until one matches.

1. **artist_dash_title:** "Artist - Title.mp3"
2. **title_parenthesis_artist:** "Title (Artist).mp3"
3. **fullwidth_pipe_separator:** "Title ｜ Artist.mp3"
4. **title_only:** Fallback - treats entire name as title

**Customization example for CJK-heavy collection:**
```json
"priority_order": [
    "fullwidth_pipe_separator",  // Try CJK format first
    "artist_dash_title",
    "title_parenthesis_artist",
    "title_only"
]
```

---

#### Section 4: Output Directories

```json
"output_directories": {
    "metadata_dir": "__coroutine_metadata",
    "log_dir": "__process_logged_data",
    "organized_by_first_char": false,
    "custom_base_name": "youtube_processed_mp3_library",
    "use_timestamp_suffix": false
}
```

**metadata_dir:** Where invalid files go (customizable name)

**log_dir:** Where reports and logs are saved (customizable name)

**organized_by_first_char:**
- `true` → `A/Artist/`, `B/Beatles/` (two-level hierarchy)
- `false` → `Artist/`, `Beatles/` (flat structure)

**custom_base_name:**
- `null` → Organize in current directory
- `"name"` → Create parent directory with this name
- Supports Unicode: `"Музыка"`, `"音楽"`, `"מוזיקה"`

**use_timestamp_suffix:**
- `false` → `youtube_processed_mp3_library/`
- `true` → `youtube_processed_mp3_library_20260125_143052/`
- Useful for versioned backups

---

#### Section 5: Duplicate Handling

```json
"duplicate_handling": {
    "check_hash": true,
    "skip_identical_files": true,
    "rename_pattern": "_duplicate_{count}"
}
```

**check_hash:**
- `true` → Calculate MD5 hash, detect identical files
- `false` → Skip hash calculation (faster but allows duplicates)

**skip_identical_files:**
- `true` → Skip files with matching hash (recommended)
- `false` → Copy anyway and rename

**rename_pattern:**
- Template for name collisions (different content, same name)
- `{count}` is replaced with 1, 2, 3, etc.
- Example: `song_duplicate_1.mp3`, `song_duplicate_2.mp3`

---

## Workflows

**All commands run from the project root.** No need to `cd` anywhere—call the shell and Python scripts directly.

### Workflow 1: Build Initial Library

**Scenario:** Starting from scratch, download 100 videos

```bash
# 1. Download playlist (from project root)
./shell_scripts/get_youtube_audio.sh "https://youtube.com/playlist?list=PLAYLIST_ID"
# Output: 100 MP3 files in youtube_audio_downloads/

# 2. Config: use built-in defaults, or create/edit a config file
python3 pysrc/classifier/mp3_classifier.py --create-config   # creates classifier_config.json
# Or create manually: my_config.json, strict_config.json, etc.

# 3. Edit config (optional)
# Set custom_base_name, organized_by_first_char, etc.

# 4. Preview
python3 pysrc/classifier/mp3_classifier.py --config classifier_config.json --preview
# Check stats: organized by artist, unknown artist, metadata

# 5. Organize
python3 pysrc/classifier/mp3_classifier.py --config classifier_config.json
# Output: processed_mp3_library/ with organized structure

# 6. Verify
tree processed_mp3_library -L 2
```

**Result:**
- 85 files organized by artist
- 12 files in Unknown_Artist
- 3 files in metadata (truly invalid)

---

### Workflow 2: Incremental Updates

**Scenario:** Add new downloads to existing library

```bash
# 1. Download new content
./shell_scripts/get_youtube_audio.sh "https://youtube.com/watch?v=NEW_VIDEO"
# Output: 5 new MP3 files

# 2. Rerun classifier (uses existing hash registry)
python3 pysrc/classifier/mp3_classifier.py --config classifier_config.json
# Output:
#   JOB (HASH): Found 100 organized files (85 unique)
#   JOB (ORGANIZE): Applying Decision Tree Logic to 5 files
#   JOB (PROGRESS): Organized 5 files
#   JOB (SKIP): Skipped 0 duplicate files

# 3. New files integrated into existing structure
# Existing files untouched (hash registry prevents duplicates)
```

**Result:**
- 5 new files organized
- 0 duplicates created
- Existing 100 files unchanged

---

### Workflow 3: Re-organization with Different Structure

**Scenario:** Change from flat to grouped structure

```bash
# Current: processed_mp3_library/Artist/
# Want: processed_mp3_library/A/Artist/

# 1. Edit config
# Change: "organized_by_first_char": false → true

# 2. Move existing library to backup
mv processed_mp3_library processed_mp3_library_backup

# 3. Rerun classifier with new config
python3 pysrc/classifier/mp3_classifier.py --config classifier_config.json

# 4. Verify new structure
tree processed_mp3_library -L 2
# A/
#   ACDC/
#   Adele/
# B/
#   Beatles/
# ...

# 5. If satisfied, delete backup
# rm -rf processed_mp3_library_backup
```

---

### Workflow 4: Backup and Restore

**Scenario:** Backup metadata before experiments

```bash
# 1. Export current metadata
python3 pysrc/classifier/mp3_classifier.py --export library_backup_20260125.json
# Output: JSON file with all file info and classifications

# 2. Experiment with changes
# Try different configs, test new features, etc.

# 3. If something breaks, restore from backup
python3 pysrc/classifier/mp3_classifier.py --import library_backup_20260125.json

# 4. Or just delete and re-organize from source
rm -rf processed_mp3_library
python3 pysrc/classifier/mp3_classifier.py --config classifier_config.json
```

---

## Isseus or Troubleshooting Help:

### Download Issues

**Problem: "yt-dlp: command not found"**

```bash
# Install yt-dlp
pip install yt-dlp

# Verify installation
yt-dlp --version

# Add to PATH if needed (macOS/Linux)
export PATH="$PATH:$HOME/.local/bin"
```

---

**Problem: "Unable to download - HTTP Error 403"**

```bash
# Update yt-dlp (YouTube changes API frequently)
pip install -U yt-dlp

# Verify update
yt-dlp --version

# Retry download
./get_youtube_audio.sh "URL"
```

---

**Problem: "ffmpeg: command not found"**

```bash
# Install ffmpeg
brew install ffmpeg  # macOS
sudo apt install ffmpeg  # Linux

# Verify installation
ffmpeg -version
```

---

### Classification Issues

**Problem: "No MP3 files found"**

```bash
# Check directory structure
pwd
ls -asl youtube_audio_downloads/ | grep *.mp3
tree youtube_audio_downloads/

python3 pysrc/classifier/mp3_classifier.py --config youtube_mp3_config.json
```

---

**Problem: "Permission denied"**

```bash
# Make Python script executable
chmod +x mp3_classifier.py

# Or run with python3 explicitly
python3 pysrc/classifier/mp3_classifier.py --config youtube_mp3_config.json
```

---

**Problem: "Config file not found"**

```bash
# Check config path
ls -asl classifier_config.json

# Use absolute path
python3 pysrc/classifier/mp3_classifier.py --config /full/path/to/classifier_config.json

# Or create default config
python3 pysrc/classifier/mp3_classifier.py --create-config
```

---

**Problem: "Too many files in metadata directory"**

**Cause:** Restrictive validation rejecting valid files

**Solution:** Check if FULLWIDTH_MAP and validation regex are up-to-date

```bash
# Check script version
grep "FULLWIDTH_MAP" mp3_classifier.py | head -20

# Should include:
# '\uff1a': ':',  # ：
# '\u2013': '-',  # –
# '\u2019': "'",  # '

# Check validation regex
grep "validate_filename" mp3_classifier.py -A 10

# Should use permissive pattern:
# r'^[^\x00-\x1f\x7f/\\]+\.mp3$'
```

---

**Problem: "Duplicates being created"**

**Check config:**
```json
{
    "duplicate_handling": {
        "check_hash": true,         // Must be true
        "skip_identical_files": true // Must be true
    }
}
```

**Check logs:**
```bash
# Look for duplicate skip messages
cat __process_logged_data/organizer_log.json | grep -i duplicate

# Should show:
# "files_skipped_duplicates": 500
```

---

### Performance Issues

**Problem: "Classification is slow"**

**Benchmark:** 10,000 files should take ~2-3 minutes

**Optimization checklist:**
1. **Disable hash checking for first run:**
   ```json
   "check_hash": false  // Temporarily disable
   ```

2. **Run without preview flag** (preview parses everything twice)

3. **Check disk I/O:**
   ```bash
   # Monitor disk usage during classification
   iostat 1
   ```

4. **Use SSD if available** (10x faster than HDD for hash calculation)

---

## Advanced Topics

### Custom Classification Rules

You can add custom rules to the decision tree by modifying `build_decision_tree()`:

```python
def build_decision_tree(self) -> Dict:
    return {
        'rules': [
            # Custom rule: Lecture files to separate directory
            {
                'condition': lambda f: 'lecture' in f['title'].lower(),
                'priority': 1.5,  # Between invalid (1) and artist (2)
                'action': 'organize_lectures',
                'description': 'Organize lecture files separately'
            },
            
            # Original rules continue...
        ]
    }
```

Then implement `organize_lectures` action in `generate_target_directory()`.

---

### Batch Processing Multiple Sources

```bash
# Download from multiple playlists
for URL in $(cat playlist_urls.txt); do
    ./get_youtube_audio.sh "$URL"
done

# Organize all at once
python3 pysrc/classifier/mp3_classifier.py --config youtube_mp3_config.json
```

---

### Integration with Music Players

**Symlink for iTunes/Music.app:**
```bash
ln -s /path/to/youtube_processed_mp3_library ~/Music/YouTube_Archive
```

**rsync to NAS:**
```bash
rsync -av --delete youtube_processed_mp3_library/ user@nas:/music/youtube/
```

**Mount on phone:**
```bash
# Use syncthing, rclone, or similar
rclone sync youtube_processed_mp3_library remote:music/youtube
```

---

## Knwon critics and or general thoughts == FAQ:

**Q: Why not use a Python library like pytube or youtube-dl?**

A: **yt-dlp is more reliable and actively maintained.** Using it via shell script is simpler than wrapping it in Python's subprocess module. The shell script handles process management, signals, and I/O naturally.

---

**Q: Why MD5 instead of SHA-256 for hashing?**

A: **Performance.** MD5 is 2-3x faster than SHA-256, and cryptographic security isn't needed for local duplicate detection. Collision probability is negligible for < 1 million files.

---

**Q: Can I organize existing MP3 files not from YouTube?**

A: **Yes!** Point the classifier to any directory with MP3 files. It doesn't care about the source, only the filename pattern.

```bash
python3 pysrc/classifier/mp3_classifier.py /path/to/any/mp3/collection
```

---

**Q: What happens to files that don't match any artist pattern?**

A: **They go to Unknown_Artist/ directory** for manual review. You can then rename them to match a pattern and re-run the classifier.

---

**Q: How do I update yt-dlp when YouTube changes?**

A: **Update via pip:**
```bash
pip install -U yt-dlp
```

YouTube changes its API frequently, so update yt-dlp every few weeks.

---

**Q: Can I use this on Windows?**

A: **Partially.** The Python classifier works natively on Windows. The bash download script requires WSL (Windows Subsystem for Linux) or Git Bash.

Alternative: Use yt-dlp directly on Windows via CMD/PowerShell, then use the Python classifier.

---

**Q: Does this violate YouTube's Terms of Service?**

A: **Gray area.** YouTube's ToS prohibit downloading content, but this is rarely enforced for personal use. This tool is for archiving content you'd otherwise stream. Use responsibly and respect copyright.

---

**Q: How much disk space does this use?**

A: **~1-2 MB per minute of audio** (MP3 at 128-192 kbps). A 1-hour lecture = 60-120 MB. A 1000-song library = 3-5 GB.

---

**Q: Can I run the classifier multiple times safely?**

A: **Yes!** Hash-based duplicate detection ensures files aren't copied twice. Re-running is safe and idempotent.

---

## Performance Benchmarks

### Download Performance (get_youtube_audio.sh)

| Operation | Time | Notes |
|-----------|------|-------|
| Single video | 10-30 sec | Depends on video length and internet speed |
| 10-track playlist | 2-5 min | Parallel downloads not supported |
| 50-track playlist | 10-20 min | Sequential processing |
| Thumbnail embed | +1-2 sec/file | ffmpeg metadata writing |

**Bottleneck:** Network download speed (yt-dlp is fast enough)

---

### Classification Performance (mp3_filter.py)

| Files | First Run | Subsequent Runs | Notes |
|-------|-----------|-----------------|-------|
| 100 | 5-10 sec | 2-3 sec | Hash calculation dominant |
| 1,000 | 30-60 sec | 10-15 sec | Linear scaling |
| 10,000 | 2-3 min | 30-60 sec | I/O bound on HDD |
| 10,000 (SSD) | 1-2 min | 15-30 sec | 2x faster on SSD |

**Bottleneck:** MD5 hash calculation (150-300 MB/s on SSD)

**Memory usage:** ~50 MB for 10,000 files (dominated by hash registry)

---

## Project Structure

```
project/
├── shellsrc/
│   └── get_youtube_audio.sh      # YouTube download orchestration
├── pysrc/
│   ├── mp3_filter.py              # MP3Classifier implementation
│   └── classifier_config.json     # Configuration file
├── youtube_audio_downloads/       # Downloaded MP3s (created by shell script)
│   ├── 01_Artist_-_Title.mp3
│   ├── 02_Artist_-_Title.mp3
│   └── download_logs/
├── youtube_processed_mp3_library/ # Organized library (created by classifier)
│   ├── Artist_1/
│   ├── Artist_2/
│   ├── Unknown_Artist/
│   ├── __coroutine_metadata/
│   └── __process_logged_data/
├── README.md                      # This file
├── SETUP_GUIDE.md                 # Quick start guide
├── CONFIG_GUIDE.md                # Configuration reference
└── UNICODE_REFERENCE_GUIDE.md     # Unicode character lookup
```

---

## Credits & Acknowledgments

### External Tools

- **[yt-dlp](https://github.com/yt-dlp/yt-dlp)** - Feature-rich YouTube downloader (Public Domain)
- **[ffmpeg](https://ffmpeg.org/)** - Audio/video conversion framework (LGPL/GPL)

### Design Inspiration

- **Decision trees:** Classic machine learning classification approach
- **Hash-based deduplication:** rsync, git's content-addressable storage
- **Unicode normalization:** Python's unicodedata module, ICU libraries

### Motivation

This project was born from frustration with YouTube's algorithmic recommendations and the ephemeral nature of online content.<br> It's a tool for **regaining control** over media consumption and building a **permanent, private archive** of valuable audio content.<br>
Also helps if you fly allot :0) 

---

## License

**Project Code:** Use freely, modify as needed (no formal license)

**Dependencies:**
- **yt-dlp:** Unlicense (Public Domain)
- **ffmpeg:** LGPL v2.1+ or GPL v2+

**Disclaimer:** This tool is for personal use. Respect copyright and YouTube's Terms of Service.

---

## Version History

### v2.0 (Current)
- Renamed `MP3Organizer` → `MP3Classifier`
- Expanded Unicode support (30+ fullwidth characters)
- Improved validation regex (permissive approach)
- Hash-based duplicate detection
- Configurable directory structures
- Comprehensive documentation

### v1.0 (Initial)
- Basic YouTube audio downloader
- Simple artist/title extraction
- Flat directory organization

---

## Final Thoughts

**YouTube is a tool, not a curator.**

This project helps you back in control. No more algorithmic rabbit holes, no more lost content:

**Download what matters.<br> 
Organize it your way.<br> 
Listen on your terms.**

---

**Happy archiving!** ;0)