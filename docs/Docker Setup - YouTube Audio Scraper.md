# YouTube Audio Scraper – Docker Setup

Run the MP3 Scraper in an isolated, reproducible container with all dependencies included.

## Features

- **Single Alpine image**: Small footprint, Python 3.11 + ffmpeg + yt-dlp
- **All dependencies included**: No host Python or ffmpeg required
- **Live development**: Volume mounts sync code changes from host
- **Persistent data**: Downloads and logs stored on host via volume mounts
- **Layer caching**: Dockerfile structured for fast rebuilds

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/)
- [Docker Compose](https://docs.docker.com/compose/install/)

---

## File Structure

```
project_root/
├── build/
│   ├── Dockerfile              # Alpine-based image definition
│   ├── docker-compose.yml      # Service, volumes, lifecycle
│   └── requirements.txt        # Python dependencies
├── pysrc/                      # Python source (mounted)
├── shell_scripts/              # Shell scripts (mounted)
└── ...
```

---

## Quick Start

1. **From project root, go to `build/`:**

   ```bash
   cd /path/to/mp3_scraper/build
   ```

2. **Build the image:**

   ```bash
   docker-compose build
   ```

3. **Start the container:**

   ```bash
   docker-compose up -d
   ```

4. **Enter the container:**

   ```bash
   docker exec -it youtube_mp3_workspace bash
   ```

5. **Run a download (inside container):**

   ```bash
   # Pipeline (fastest)
   python3 pysrc/optimized/get_mp3_main.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

   # Async with channel support
   python3 pysrc/pulling/get_youtube_audio.py "https://youtube.com/@ChannelName"

   # Shell script
   ./shell_scripts/get_youtube_audio.sh "https://youtube.com/playlist?list=PLAYLIST_ID"
   ```

Downloads appear in `youtube_audio_downloads/` on your **host machine**.

---

## Dockerfile (`build/Dockerfile`)

### Build stages

1. **Base**: `python:3.11-alpine`
2. **System deps**: `ffmpeg`, `bash`, `curl`, `tree`, `vim`, `tzdata`, `git` via `apk`
3. **Python deps**: `build/requirements.txt` (yt-dlp, rich, mutagen, requests, aiohttp, PyYAML)
4. **Project files**: `pysrc/`, `shell_scripts/`, `docs/`, `README.md`
5. **Output dirs**: `youtube_audio_downloads`, `download_logs`, `temp_downloads`, `failed_downloads`
6. **WORKDIR**: `/workspace`

### Build context

The Dockerfile is built with **context = project root** (`..`). Paths in `COPY` are relative to that:

- `COPY build/requirements.txt` → project root’s `build/requirements.txt`
- `COPY pysrc/` → project root’s `pysrc/`

## Docker Compose (`build/docker-compose.yml`)

### Service: `youtube-mp3`

- **Build**: Uses `build/Dockerfile` with context `..` (project root)
- **Image**: `youtube-mp3-scraper:latest`
- **Container**: `youtube_mp3_workspace`
- **Working dir**: `/workspace`
- **Restart**: `unless-stopped`
- **TTY**: Keeps container running for `docker exec`

### Volume mounts

Host paths are relative to the `docker-compose.yml` location (`build/`), so `../` = project root.

| Container Path | Host Path | Purpose |
|----------------|-----------|---------|
| `/workspace/pysrc` | `../pysrc` | Live code edits |
| `/workspace/shell_scripts` | `../shell_scripts` | Shell scripts |
| `/workspace/docs` | `../docs` | Documentation |
| `/workspace/youtube_audio_downloads` | `../youtube_audio_downloads` | Downloaded MP3s |
| `/workspace/download_logs` | `../download_logs` | Log files |
| `/workspace/temp_downloads` | `../temp_downloads` | Pipeline temp files |
| `/workspace/failed_downloads` | `../failed_downloads` | Failed downloads |

All output is written to the host via these mounts.

---

## Common Docker Commands

All commands should be run from the `build/` directory.

- **Build the image**:
  ```bash
  docker-compose build
  ```

- **Build without cache (for a clean build)**:
  ```bash
  docker-compose build --no-cache
  ```

- **Start the container**:
  ```bash
  docker-compose up -d
  ```

- **Stop the container**:
  ```bash
  docker-compose down
  ```

- **View container logs**:
  ```bash
  docker logs youtube_mp3_workspace
  ```

- **Enter the container**:
  ```bash
  docker exec -it youtube_mp3_workspace bash
  ```

- **Remove everything (container, image, and volumes)**:
  ```bash
  docker-compose down -v
  docker rmi youtube-mp3-scraper:latest
  ```

---

## Adding Cookies for `yt-dlp`

For age-restricted or private content, mount your browser cookies into the container.

1. **Export cookies** on the host:
   ```bash
   ./shell_scripts/configure_cookies.sh
   ```
   Or use a browser extension to save cookies to `~/.config/yt-dlp/cookies.txt`.

2. **Add volume mount** in `docker-compose.yml`:
   ```yaml
   volumes:
     # ... existing volumes
     - ~/.config/yt-dlp:/root/.config/yt-dlp
   ```

3. **Restart**:
   ```bash
   docker-compose down
   docker-compose up -d
   ```

The Python tools and yt-dlp will use the cookies file automatically.

---

## Running One-Off Commands

To run a single command without attaching:

```bash
docker exec youtube_mp3_workspace python3 pysrc/optimized/get_mp3_main.py "https://youtube.com/watch?v=VIDEO_ID"
```

---

## Network Access

The container needs network access to download from YouTube. Default Docker networking allows this. If you use a proxy, set `HTTP_PROXY` / `HTTPS_PROXY` in the `environment` section of `docker-compose.yml`.
