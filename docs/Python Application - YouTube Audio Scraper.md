# Python Application - YouTube Audio Scraper

The `pysrc/optimized/` directory contains the core Python application for downloading YouTube audio, designed for parallel processing using a multi-stage asynchronous pipeline.

## Features

- **Better Performance Pipeline**: A 4-stage asynchronous pipeline that processes downloads in parallel for maximum throughput.
- **`asyncio` Based**: Built from the ground up with Python's `asyncio` for non-blocking I/O.
- **Rich Progress Bar**: Uses the `rich` library to display a detailed, real-time progress bar.
- **Robust Error Handling**: Includes retries for network errors and graceful handling of failed downloads.
- **Configurable Workers**: Fine-tune the number of workers for each stage of the pipeline via CLI arguments.
- **Metadata & Thumbnails**: Automatically embeds video metadata and thumbnails into the final MP3 files.
- **Comprehensive Logging**: Detailed logs with worker IDs for easy debugging.

## Project Structure:

```
pysrc/
├── optimized/
│   ├── core/
│   │   └── config.py             # Configuration dataclass
│   ├── pipeline/
│   │   ├── orchestrator.py       # Main pipeline coordinator
│   │   ├── stage_metadata.py     # Stage 1: Fetches metadata
│   │   ├── stage_download.py     # Stage 2: Downloads audio
│   │   ├── stage_convert.py      # Stage 3: Converts to MP3
│   │   └── stage_embed.py        # Stage 4: Embeds thumbnails
│   ├── utils/
│   │   ├── logging_config.py     # Logging setup
│   │   └── output.py             # Console output helpers
│   └── get_mp3_main.py           # Main application entry point
├── cleaning/
│   └── mp3_cleanup.py            # Filename cleaning utility
└── ...
```

---

## How It Works: 4-Stage Pipeline:

The application uses a pipeline architecture to process multiple videos concurrently. Each stage is a set of asynchronous workers that pull tasks from an input queue and push results to an output queue.

This design allows different types of tasks (I/O-bound vs. CPU-bound) to run in parallel without blocking each other.

### **Stage 1: Metadata Fetcher**
- **Workers**: 10 (default)
- **Task**: Fetches video metadata (title, duration, thumbnail URL) from YouTube without downloading the full video.
- **Characteristics**: Fast, lightweight, I/O-bound.

### **Stage 2: Audio Downloader**
- **Workers**: 2 (default, low to avoid rate-limiting)
- **Task**: Downloads the raw audio stream (e.g., `.webm` or `.m4a`).
- **Characteristics**: Network-bound, rate-limited by YouTube. This is the primary bottleneck.

### **Stage 3: Audio Converter**
- **Workers**: Auto-detected (CPU cores - 1)
- **Task**: Converts the raw audio file to MP3 using `ffmpeg`.
- **Characteristics**: CPU-bound, runs in parallel to maximize core usage.

### **Stage 4: Thumbnail Embedder**
- **Workers**: 5 (default)
- **Task**: Downloads the thumbnail image and embeds it, along with other metadata, into the MP3 file using `mutagen`.
- **Characteristics**: I/O-bound.

This pipeline provides a **5-10x speedup** over a sequential download process.

---

## Usage

The main entry point is `get_mp3_main.py`. Run from **project root**.

### Basic Usage

```bash
python3 pysrc/optimized/get_mp3_main.py "<youtube_url>"
```

**Output:** MP3 files in `youtube_audio_downloads/Downloads/` (relative to current directory). Failed downloads go to `failed_downloads/`.

### Command-Line Arguments

You can customize the pipeline's performance with the following arguments:

| Argument | Default | Description |
|---|---|---|
| `url` | - | The YouTube URL (video, playlist, or channel). |
| `--metadata-workers` | 10 | Number of workers for the metadata stage. |
| `--download-workers` | 2 | Number of workers for the download stage. **Keep this low** to avoid HTTP 403 errors. |
| `--convert-workers` | Auto | Number of workers for the conversion stage. Defaults to (CPU cores - 1). |
| `--embed-workers` | 5 | Number of workers for the thumbnail embedding stage. |
| `--quality` | `0` (best) | Audio quality. Options: `0`, `320`, `256`, `192`, `128`. |
| `-v`, `--verbose` | False | Enable verbose logging for debugging. |

### Examples

**Download a single video:**
```bash
python3 pysrc/optimized/get_mp3_main.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

**Download a full playlist:**
```bash
python3 pysrc/optimized/get_mp3_main.py "https://www.youtube.com/playlist?list=PL..."
```

**Download from a channel's video tab:**
```bash
python3 pysrc/optimized/get_mp3_main.py "https://www.youtube.com/@ChannelName/videos"
```

**Download with custom worker counts for higher performance:**
```bash
python3 pysrc/optimized/get_mp3_main.py --download-workers 3 --convert-workers 8 "<youtube_url>"
```

---

## Key Implementation Details

### **Terminal State Corruption**
- **Problem**: `yt-dlp` can sometimes corrupt the terminal state, especially when running multiple instances in parallel. This can cause issues like the Enter key not working correctly on subsequent runs.
- **Solution**: The `AudioDownloader` and `MetadataFetcher` stages include a mechanism to save and restore the terminal's TTY settings (`termios`) before and after every call to `yt-dlp`. This ensures the terminal remains in a stable state.

### **Error and Failure Handling**
- Failures in any stage (e.g., a download failing due to a 403 error) are now correctly propagated through the pipeline.
- The progress bar will accurately reflect the number of successful and failed tasks.
- Temporary files from failed conversions are automatically cleaned up.

### **Configuration**
- All major configuration options are managed in the `Config` dataclass (`core/config.py`).
- This includes worker counts, queue sizes, and rate-limiting delays.

## Dependencies

All Python dependencies are listed in `build/requirements.txt`. Install from project root:

```bash
pip install -r build/requirements.txt
```

- **`yt-dlp`**: For downloading from YouTube.
- **`rich`**: For the progress bar and console output.
- **`mutagen`**: For embedding metadata into MP3 files.
- **`PyYAML`**: For configuration file parsing (used in other parts of the project).

### System Dependencies

- **`ffmpeg`**: Required for audio conversion. Must be installed separately.
