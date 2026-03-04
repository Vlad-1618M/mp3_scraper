# Shell Scripts - YouTube Audio Scraper

The `shell_scripts/` directory contains a suite of Bash scripts for downloading and managing YouTube audio. These scripts provide a lightweight, terminal-based alternative to the main Python application.

## Features

- **Interactive Downloader**: A user-friendly menu for downloading single videos, playlists, or albums.
- **Advanced Renamer**: A powerful tool to clean up and standardize MP3 filenames.
- **Cookie Helper**: An interactive guide to configure `yt-dlp` with browser cookies for bypassing 403 errors.
- **File Counter**: A simple utility to scan directories and count files.

## Scripts Overview

| Script | Description |
|--------|--------------|
| [get_youtube_audio.sh](/shell_scripts/get_youtube_audio.sh) | Main interactive downloader: playlists, albums, track selection. Uses `mktemp` for safe temp files. |
| [mp3_fsnames_renamer.sh](/shell_scripts/mp3_fsnames_renamer.sh) | Interactively cleans and renames MP3 filenames based on configurable rules. |
| [configure_cookies.sh](/shell_scripts/configure_cookies.sh) | Step-by-step guide to export browser cookies for `yt-dlp` (bypasses 403). |
| [files_mp3_count.sh](/shell_scripts/files_mp3_count.sh) | Scans a directory and reports file/directory counts. |
| [lineending_cleanup.sh](/shell_scripts/lineending_cleanup.sh) | Fixes line endings in text files. |

### When to Use Shell vs Python:

- **Shell**: No Python required; only bash, yt-dlp, ffmpeg. Sequential downloads (~50 min for 100 tracks).
- **Python**: 5–10× faster with parallel workers. See [README](../README.md) for comparison.

---

## 1. Main Downloader (`get_youtube_audio.sh`)

This script provides a comprehensive, interactive interface for downloading audio from YouTube urls: <br>Run from **project root**.

### Usage

```bash
./shell_scripts/get_youtube_audio.sh "<youtube_url>"
```

**Output:** MP3 files in `youtube_audio_downloads/`, logs in `download_logs/`.

### Features

- **URL Handling**: Automatically detects if the URL is a single video or a playlist.
- **Playlist Interaction**: 
    - Displays a paginated list of all tracks in a playlist.
    - Intelligently detects if a playlist is likely an "album."
- **Flexible Download Options**:
    - Download all tracks.
    - Download a specific range of tracks (e.g., `1-10`).
    - Download specific tracks by number (e.g., `1,3,5`).
    - Download the first or last `X` tracks of an album.
- **Metadata & Thumbnails**: Automatically embeds metadata and video thumbnails into the final MP3 files.
- **Logging**: Saves a detailed log of each download session to the `download_logs` directory.

### Interactive Menu (Album Detected)

When the script detects a playlist that looks like an album, it provides an extended menu:

```
    [1] Download full album (20 tracks)
    [2] Download as album with numbered tracks
    [3] Download specific tracks (e.g., 1,3,5)
    [4] Download range (e.g., 1-10)
    [5] Download first X tracks
    [6] Download last X tracks
    [0] Cancel
```

---

## 2. Filename Renamer (`mp3_fsnames_renamer.sh`)

Script for cleaning up messy filenames downloaded from various sources. <br>
It provides a safe, interactive way to preview changes before applying them. <br>
Run from **project root**.

### Usage

```bash
./shell_scripts/mp3_fsnames_renamer.sh
```

The script will prompt you for the directory containing the MP3 files you want to clean.

### Features

- **Interactive Configuration**: Before running, you can choose which cleanup rules to apply.
- **Configurable Rules**:
    - Remove YouTube video IDs (e.g., `[AbC-123_dEf]`).
    - Remove content in parentheses (e.g., `(Official Audio)`).
    - Remove common qualifiers (e.g., `_Official_Video_`, `_HD_`).
- **Standardized Formatting**: Automatically applies a series of normalization rules to ensure consistent filenames (e.g., collapses multiple underscores, removes problematic characters).
- **Safe Preview**: Shows a "before and after" comparison for a sample of files before you commit to renaming.
- **Duplicate Handling**: If a rename operation would result in a duplicate filename, it provides three options:
    1.  **Auto-number**: Rename to `file_1.mp3`, `file_2.mp3`, etc.
    2.  **Skip**: Do not rename the file.
    3.  **Move to Folder**: Move the conflicting file to a dedicated `__deduplicates` folder.

### Example Workflow

1.  Run the script.
2.  Enter the path to your music directory.
3.  Configure the cleanup rules (e.g., enable YouTube code removal).
4.  Review the sample analysis showing proposed changes.
5.  Choose to process all files.
6.  Confirm the renaming operation.

---

## 3. Cookie Helper (`configure_cookies.sh`)

`yt-dlp` can sometimes be blocked by YouTube (HTTP 403 Forbidden): <br>
Using OS browser's cookies allows `yt-dlp` to make authenticated requests, bypassing most of these restrictions:

This script provides a step-by-step guide to help you export and install these cookies. <br>
Run from **project root**.

### Usage

```bash
./shell_scripts/configure_cookies.sh
```

### Features

- **Multi-Method Guide**: Provides clear instructions for three different ways to get your cookies:
    1.  **Browser Extension (Recommended)**: The safest and easiest method.
    2.  **`yt-dlp` Built-in Exporter**: An automatic method for supported browsers.
    3.  **Manual Extraction**: For advanced users.
- **Interactive Exporter**: Attempts to run the `yt-dlp` built-in exporter for you.
- **Verification**: Checks if an existing cookies file is present and provides options to back it up or overwrite it.
- **Test Script Generation**: Creates a small test script (`~/test_youtube_cookies.sh`) so you can easily verify that your cookies are working correctly.

---

## Dependencies

- **`yt-dlp`**: The core dependency for all downloading. The script will attempt to install it if not found.
- **`ffmpeg`**: Required for converting audio to MP3 and embedding metadata. You must install this manually.

```bash
# Debian/Ubuntu
sudo apt-get update && sudo apt-get install -y ffmpeg

# macOS (using Homebrew)
brew install ffmpeg
```

## Portability

- The scripts are written to be compatible with **Bash 3.2+**, which is the default on macOS.
- Portability fixes have been included for commands like `stat` to ensure they work on both **Linux** and **macOS**.
