## Why Did I do this ?

IMO - YouTube’s recommendation algorithms designed to optimize for engagement like the endless scroll—rather than your actual interests. <br>
Personally, I’ve stopped 'watching' YouTube entirely years ago. <br>
I care about the logic and intent behind the content, so I listen to lectures, music, and podcasts instead of being glued to the screen like a TV series. <br> Because I treat it as an audio resource rather than a visual distraction, I’ve run into several annoying issues and got tired of it:

```
Digital Footprint Growth: - Every view, pause, and skip trains YouTube's algorithm:
Algorithmic Manipulation: - Recommendations driven by engagement metrics, not genuine interest:
Content Volatility:       - Videos disappear, channels get deleted, content becomes unavailable:
Privacy Concerns:         - Persistent tracking of listening habits:
Forced Interface:         - Must use YouTube's interface even when only audio is needed:

And a ton of other issues I could list here, like broken playback when the screen is off, 
                                             forced video data usage when I only need audio
                                             intrusive ads that interrupt the flow of a lecture e.t.c...
```
## The Solution is:
* Download audio content:<br>
Organize it intelligently offline:<br>
Regain control over your media consumption:<br>
Reduce recommendations, keep it clean:<br>
Maintain History - nothing gets lost:<br>

This gets the following done:
```
No algorithmic influence: - No recommendations, no tracking, no manipulation:
Permanent archive:        - Content stays available regardless of YouTube's decisions:
Privacy:                  - Listen offline without revealing behavior patterns:
Efficient storage:        - Audio-only files are 10x smaller than video:
Smart organization:       - Automated classification by artist/speaker:
Flexible access:          - Use any audio player, sync to devices, no internet required - helps if you travel alot ;0)
```

---
# YouTube Audio MP3 Scraper & Downloader.

Download YouTube audio to MP3:<br>
Organize your library + manage filenames: <br> 
Supports both **shell scripts** as OS native tool and **Python** (better performance, automated)

---

## Quick Start:

Run from **project root** (no `cd` required):

```bash
# Install dependencies
pip3 install -r build/requirements.txt

# Download a video (Python – fastest)
python3 pysrc/optimized/get_mp3_main.py "https://youtube.com/watch?v=VIDEO_ID"

# Or use the interactive shell script
./shell_scripts/get_youtube_audio.sh "https://youtube.com/watch?v=VIDEO_ID"

# Docker (from repo root)
docker-compose -f build/docker-compose.yml build
docker-compose -f build/docker-compose.yml up -d
docker exec -it youtube_mp3_workspace bash
```

---

## Project Overview

| Category | Tools | Purpose |
|----------|-------|---------|
| **Download** | Python pipeline, Python async, Shell scripts | Fetch YouTube audio as MP3 |
| **Organize** | MP3 Classifier | Sort MP3s by artist/metadata |
| **Cleanup** | MP3 Cleanup, Filename Renamer | Normalize filenames |
| **Utilities** | Sort/Filter, Cookie Helper | Match files to dirs, configure auth |

---

## Download Tools – Which to Use?

### Comparison

| Tool | Speed | Channel Support | Best For |
|------|-------|-----------------|----------|
| **Python Pipeline** (`get_mp3_main.py`) | Fastest (5–10×) | Videos tab only | Playlists, bulk downloads |
| **Python Async** (`get_youtube_audio.py`) | Fast (4–8×) | Full (interactive) | Channels, playlists, single videos |
| **Shell** (`get_youtube_audio.sh`) | Slowest (sequential) | Playlists only | Minimal deps, simple use |

### Recommended by Use Case

| Use Case | Recommended | Why |
|----------|-------------|-----|
| **Bulk playlist (50+ tracks)** | Python Pipeline | 4-stage pipeline, parallel conversion |
| **Channel with playlist picker** | Python Async | Interactive playlist selection |
| **Single video or small playlist** | Any | All work; Python is faster |
| **No Python / minimal setup** | Shell script | Only needs bash, yt-dlp, ffmpeg |
| **Docker / reproducible env** | Python Pipeline | Same commands in container |

### Speed (100 tracks, approximate)

```
Shell (sequential):     ~50 min
Python Async (2 workers): ~15 min
Python Pipeline:         ~8–12 min
```

---

## Python Tools

### 1. Pipeline Downloader (`pysrc/optimized/get_mp3_main.py`)

4-stage async pipeline: metadata → download → convert → embed. See [Python Application](docs/Python%20Application%20-%20YouTube%20Audio%20Scraper.md) for architecture details.

```bash
# Single video
python3 pysrc/optimized/get_mp3_main.py "https://youtube.com/watch?v=VIDEO_ID"

# Playlist
python3 pysrc/optimized/get_mp3_main.py "https://youtube.com/playlist?list=PLAYLIST_ID"

# Channel videos tab (no interactive playlist picker)
python3 pysrc/optimized/get_mp3_main.py "https://youtube.com/@ChannelName/videos"

# Tune workers
python3 pysrc/optimized/get_mp3_main.py --download-workers 3 --convert-workers 8 "URL"
```

**Options:** `--metadata-workers`, `--download-workers`, `--convert-workers`, `--embed-workers`, `--quality`, `-v`

### 2. Async Downloader (`pysrc/pulling/get_youtube_audio.py`)

Async downloader with interactive channel/playlist selection.

```bash
# Single video or playlist
python3 pysrc/pulling/get_youtube_audio.py "https://youtube.com/watch?v=VIDEO_ID"

# Channel – interactive playlist selection
python3 pysrc/pulling/get_youtube_audio.py "https://youtube.com/@ChannelName"

# More workers (faster, higher 403 risk)
python3 pysrc/pulling/get_youtube_audio.py --workers 4 "URL"

# Troubleshooting SSL issues
python3 pysrc/pulling/get_youtube_audio.py --no-verify-ssl "URL"
```

**Options:** `--workers`, `--max-retries`, `--quality`, `--verbose`, `--no-verify-ssl`

### 3. MP3 Classifier (`pysrc/classifier/mp3_classifier.py`)

Organizes MP3s by artist using metadata and configurable rules.

```bash
python3 pysrc/classifier/mp3_classifier.py --dir /path/to/mp3s
python3 pysrc/classifier/mp3_classifier.py --preview   # Preview only
python3 pysrc/classifier/mp3_classifier.py --config youtube_mp3_config.json
```

### 4. MP3 Cleanup (`pysrc/cleaning/mp3_cleanup.py`)

Cleans filenames with configurable patterns.

```bash
python3 pysrc/cleaning/mp3_cleanup.py
```

### 5. Sort/Filter (`pysrc/sorting/sort_filter.py`)

Matches orphaned files to existing directories.

```bash
python3 pysrc/sorting/sort_filter.py --library /path/to/library --preview
python3 pysrc/sorting/sort_filter.py --library /path/to/library --execute
```

---

## Shell Scripts

All scripts live in `shell_scripts/`. Run from **project root**:

```bash
./shell_scripts/get_youtube_audio.sh "https://youtube.com/playlist?list=PLAYLIST_ID"
./shell_scripts/configure_cookies.sh
```

| Script | Purpose |
|--------|---------|
| **`get_youtube_audio.sh`** | Interactive downloader: playlists, albums, track selection |
| **`new_get_youtube_audio.sh`** | Variant with `mktemp` and consolidated logic |
| **`mp3_fsnames_renamer.sh`** | Interactive MP3 filename cleanup |
| **`configure_cookies.sh`** | Guide to export browser cookies for yt-dlp |
| **`files_mp3_count.sh`** | Count MP3 files in a directory |
| **`lineending_cleanup.sh`** | Fix line endings in text files |

### Shell vs Python – Why Both?

| Aspect | Shell | Python |
|--------|-------|--------|
| **Dependencies** | bash, yt-dlp, ffmpeg | Python 3.10+, pip packages |
| **Speed** | Sequential | Parallel (4–16 workers) |
| **Channel support** | Playlists only | Full channel + interactive |
| **Use case** | Quick one-off, no Python | Bulk, automation, Docker |
| **Portability** | macOS, Linux | All platforms with Python |

---

## Docker

Run everything in an isolated container with all dependencies included.

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/)
- [Docker Compose](https://docs.docker.com/compose/install/)

### Build & Run

From **project root** (recommended):

```bash
docker-compose -f build/docker-compose.yml build
docker-compose -f build/docker-compose.yml up -d
docker exec -it youtube_mp3_workspace bash
```

Optional – from `build/` directory:

```bash
cd build
docker-compose build
docker-compose up -d
docker exec -it youtube_mp3_workspace bash
```

### Inside the Container

```bash
# You are at /workspace
python3 pysrc/optimized/get_mp3_main.py "https://youtube.com/watch?v=VIDEO_ID"
python3 pysrc/pulling/get_youtube_audio.py "https://youtube.com/@ChannelName"

# Shell scripts
./shell_scripts/get_youtube_audio.sh "https://youtube.com/playlist?list=PLAYLIST_ID"
```

### Volume Mounts (Host ↔ Container)

| Container Path | Host Path | Purpose |
|----------------|-----------|---------|
| `/workspace/pysrc` | `../pysrc` | Live code edits |
| `/workspace/shell_scripts` | `../shell_scripts` | Shell scripts |
| `/workspace/youtube_audio_downloads` | `../youtube_audio_downloads` | Downloaded MP3s |
| `/workspace/download_logs` | `../download_logs` | Logs |
| `/workspace/temp_downloads` | `../temp_downloads` | Temp files |
| `/workspace/failed_downloads` | `../failed_downloads` | Failed downloads |

Downloads and logs are written to your host machine via these mounts.

### Cookies in Docker

For age-restricted or private content, mount your cookies:

1. Export cookies to `~/.config/yt-dlp/cookies.txt` (use `configure_cookies.sh`).
2. Add to `docker-compose.yml` under `volumes`:

   ```yaml
   - ~/.config/yt-dlp:/root/.config/yt-dlp
   ```

3. Restart: `docker-compose -f build/docker-compose.yml down && docker-compose -f build/docker-compose.yml up -d`

### Useful Docker Commands

From project root (use `-f build/docker-compose.yml`):

```bash
# Build
docker-compose -f build/docker-compose.yml build

# Build (no cache)
docker-compose -f build/docker-compose.yml build --no-cache

# Start
docker-compose -f build/docker-compose.yml up -d

# Stop
docker-compose -f build/docker-compose.yml down

# Logs
docker logs youtube_mp3_workspace

# Enter container
docker exec -it youtube_mp3_workspace bash

# Full cleanup (container, image, volumes)
docker-compose -f build/docker-compose.yml down -v
docker rmi youtube-mp3-scraper:latest
```

Or from `build/` directory (omit the `-f` flag):

```bash
cd build
docker-compose build
docker-compose up -d
docker-compose down
```

See [docs/Docker Setup - YouTube Audio Scraper.md](docs/Docker%20Setup%20-%20YouTube%20Audio%20Scraper.md) for details.

---

## Installation

### System Dependencies

- **ffmpeg** – audio conversion
- **yt-dlp** – YouTube download (installed via pip)

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg
```

### Python Dependencies

```bash
pip3 install -r build/requirements.txt
```

Or install as package (adds `mp3-scraper` command):

```bash
pip install -e .
mp3-scraper "https://youtube.com/watch?v=VIDEO_ID"
```

---

## Output Layout

```
youtube_audio_downloads/
├── ChannelName/
│   ├── Playlist1/
│   │   ├── 01_Track_Title.mp3
│   │   └── 02_Track_Title.mp3
│   └── Playlist2/
└── single_video.mp3

failed_downloads/      # Corrupt or failed
download_logs/         # Per-run logs
temp_downloads/        # Pipeline temp files
```

---

## Testing

Run from **project root**:

```bash
# ___ Interactive (pytest / shell / both, coverage or simple):
./main_tests/run_tests.sh

# ___ Non-interactive:
./main_tests/run_tests.sh 1 s    # Pytest simple
./main_tests/run_tests.sh 1 c    # Pytest with coverage
./main_tests/run_tests.sh 1 n    # Pytest, skip network (offline)
./main_tests/run_tests.sh 2      # Shell only
./main_tests/run_tests.sh 3 c    # Both, pytest with coverage

# ___ Containerized (build/test.Dockerfile):
docker build -t mp3-scraper-test:latest -f build/test.Dockerfile .
docker run --rm mp3-scraper-test:latest
```

**Metadata:** `main_tests/output_test_results/` (gitignored). See [main_tests/readme_tests.md](main_tests/readme_tests.md).

---

## Documentation

| Document | Contents |
|----------|----------|
| [Docker Setup](docs/Docker%20Setup%20-%20YouTube%20Audio%20Scraper.md) | Docker build, volumes, cookies |
| [Python Application](docs/Python%20Application%20-%20YouTube%20Audio%20Scraper.md) | 4-stage pipeline, usage |
| [Shell Scripts](docs/Shell%20-%20YouTube%20Audio%20Scraper.md) | All shell scripts |
| [MP3 Classifier](docs/mp3_classifier.md) | Organizer usage and config |
| [MP3 Filename Cleanup](docs/mp3_filename_cleanup.md) | Python cleanup tool |
| [Tests](main_tests/readme_tests.md) | Pytest + shell, run_tests.sh, network/mp3-dir tests, output_test_results/ |

---

## Troubleshooting

### HTTP 403

1. Update yt-dlp: `pip3 install -U yt-dlp`
2. Use cookies: run `./shell_scripts/configure_cookies.sh`
3. Lower workers: `--workers 1` or `--download-workers 1`

### ffmpeg Errors

- Install: `brew install ffmpeg` (macOS) or `sudo apt install ffmpeg` (Linux)
- Check: `ffmpeg -version`

### Slow Downloads

- Python: `--workers 4` or `--download-workers 3`
- Pipeline: `--convert-workers 8` (if CPU allows)

---

## License

MIT

---
## Repo Demo:  https://youtu.be/BhCD_DAeBnU
## ![YouTube Audio scraper - Demo](/docs/demo_artifacts/mp3demo_thumponail.jpeg)
