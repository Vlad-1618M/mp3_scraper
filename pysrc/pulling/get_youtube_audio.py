#!/usr/bin/env python3
"""
YouTube Audio Downloader - High Performance Python Implementation
Uses async/await, multiprocessing, and optimized algorithms for speed
"""

import re
import sys
import asyncio
import hashlib
import logging
import argparse
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
from typing import List, Dict, Optional, Set

# __ Bootstrap: ensure repo root on path for pysrc imports
_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from pysrc.constants import YOUTUBE_VIDEO_ID_LENGTH

try:
    import yt_dlp
except ImportError:
    print("ERROR:\t --> yt-dlp not installed")
    print("Install:\t --> pip3 install yt-dlp")
    sys.exit(1)

try:
    from rich.console import Console
    from rich.table import Table
    from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeRemainingColumn
    from rich.prompt import Prompt, Confirm
    from rich import box
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False
    print("\nNOTE:\tInstall 'rich' to imporve terminal visual expirience: pip3 install rich")

try:
    import mutagen
    from mutagen.mp3 import MP3
    from mutagen.id3 import ID3
    MUTAGEN_AVAILABLE = True
except ImportError:
    MUTAGEN_AVAILABLE = False


def safe_title(entry: Optional[Dict], fallback: str = "Unknown", max_len: Optional[int] = None) -> str:
    """Return a displayable title; handles missing/None titles from unavailable videos."""
    if not entry:
        title = fallback
    else:
        title = entry.get("title") or fallback
    if max_len is not None:
        return title[:max_len]
    return title


# ___ Configuration
@dataclass
class Config:
    """Application configuration"""
    download_dir: Path = Path("youtube_audio_downloads")
    failed_dir: Path = Path("failed_downloads")
    log_dir: Path = Path("download_logs")
    max_workers: int = 2  # Reduced to avoid 403 errors (was 4)
    max_retries: int = 3
    audio_format: str = "mp3"
    audio_quality: str = "0"  # 0 = best
    verbose: bool = False  # Show detailed logging
    verify_ssl: bool = True  # SSL certificate verification (set False only for troubleshooting)
    
    def __post_init__(self):
        self.download_dir.mkdir(exist_ok=True)
        self.failed_dir.mkdir(exist_ok=True)
        self.log_dir.mkdir(exist_ok=True)


# ___ Setup logging
def setup_logging(config: Config) -> logging.Logger:
    """Configure logging with timestamp"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = config.log_dir / f"download_{timestamp}.log"

    console_level = logging.DEBUG if config.verbose else logging.INFO
    
    # ___ File handler - always detailed
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s')
    file_handler.setFormatter(file_formatter)
    
    # ___ Console handler - respect verbose flag
    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)
    
    # ___ Setup root logger
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.DEBUG)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    # ___ Suppress yt-dlp verbose output unless verbose mode
    yt_dlp_logger = logging.getLogger('yt_dlp')
    yt_dlp_logger.setLevel(logging.ERROR if not config.verbose else logging.WARNING)
    
    return logger


# ___ Console output helper
class OutputHelper:
    """Handle console output with or without rich"""
    
    def __init__(self):
        self.console = Console() if RICH_AVAILABLE else None
    
    def print(self, text: str, style: str = ""):
        """Print with optional rich styling"""
        if self.console:
            self.console.print(text, style=style)
        else:
            print(text)
    
    def error(self, text: str):
        """Print error message"""
        if self.console:
            self.console.print(f"[red]ERROR:[/red] {text}")
        else:
            print(f"[red bold]ERROR::[/red bold] {text}")
    
    def success(self, text: str):
        """Print success message"""
        if self.console:
            self.console.print(f"\t[green bold]{text}[/green bold]")
        else:
            print(f"\t{text}")
    
    def info(self, text: str):
        """Print info message"""
        if self.console:
            self.console.print(f"[cyan]JOB:\t[/cyan] {text}")
        else:
            print(f"JOB:\t{text}")


# ___ Pre-flight checks
class PreflightChecker:
    """System dependency checker"""
    
    def __init__(self, output: OutputHelper):
        self.output = output
    
    def check_all(self) -> bool:
        """Run all pre-flight checks"""
        self.output.info("Running pre-flight checks...")
        
        checks = [
            self._check_python_version(),
            self._check_ffmpeg(),
            self._check_ytdlp()
        ]
        
        if all(checks):
            self.output.success("\n[yellow bold]Pre-flight[/yellow bold] checks are [green bold]good[/green bold]:")
            print("="*40)
            return True
        else:
            self.output.error("Pre-flight checks failed")
            return False
    
    def _check_python_version(self) -> bool:
        """Check Python version"""
        version = sys.version.split()[0]
        self.output.print(f"   [CHECK] Python version: {version}", style="green")
        
        if sys.version_info < (3, 7):
            self.output.error("Python 3.7+ required")
            return False
        return True
    
    def _check_ffmpeg(self) -> bool:
        """Check ffmpeg installation"""
        import shutil
        
        ffmpeg_path = shutil.which('ffmpeg')
        if ffmpeg_path:
            # ___ Get version
            import subprocess
            try:
                result = subprocess.run(
                    ['ffmpeg', '-version'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                version_line = result.stdout.split('\n')[0]
                version = version_line.split()[2] if len(version_line.split()) > 2 else "unknown"
                
                self.output.print(f"   [CHECK] ffmpeg: INSTALLED (version {version})", style="green")
                self.output.print(f"   [CHECK] ffmpeg location: {ffmpeg_path}", style="green")
                
                # ___ Check for required encoders
                encoder_check = subprocess.run(
                    ['ffmpeg', '-encoders'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                
                has_mp3 = 'libmp3lame' in encoder_check.stdout or 'mp3' in encoder_check.stdout
                has_aac = 'aac' in encoder_check.stdout
                
                if not has_mp3:
                    self.output.print("\t\t[WARN] MP3 encoder (libmp3lame) not detected", style="yellow")
                    self.output.print("\t\t[WARN] MP3 conversion may fail", style="yellow")
                
                return True
            except subprocess.TimeoutExpired:
                self.output.error("ffmpeg check timed out")
                return False
            except Exception as e:
                self.output.error(f"ffmpeg installed but not functioning: {e}")
                self.output.print("   [TIP] Try reinstalling ffmpeg", style="yellow")
                return False
        else:
            self.output.error("ffmpeg NOT FOUND")
            self.output.print("   [INSTALL] macOS:  brew install ffmpeg", style="yellow")
            self.output.print("   [INSTALL] Ubuntu: sudo apt install ffmpeg", style="yellow")
            self.output.print("   [INSTALL] Windows: Download from https://ffmpeg.org/download.html", style="yellow")
            return False
    
    def _check_ytdlp(self) -> bool:
        """Check yt-dlp installation and version"""
        try:
            version = yt_dlp.version.__version__
            self.output.print(f"   [CHECK] yt-dlp: INSTALLED (version {version})", style="green")
            
            # ___ Parse version and check if potentially outdated
            try:
                # Version format: YYYY.MM.DD or YYYY.MM.DD.post1
                version_parts = version.split('.')
                if len(version_parts) >= 3:
                    year = int(version_parts[0])
                    month = int(version_parts[1])
                    
                    current_year = datetime.now().year
                    current_month = datetime.now().month
                    
                    # Warn if version is more than 2 months old
                    version_age_months = (current_year - year) * 12 + (current_month - month)
                    
                    if version_age_months > 2:
                        self.output.print(f"\t\t[WARN] yt-dlp version is {version_age_months} months old", style="yellow")
                        self.output.print("\t\t[WARN] Update recommended: pip3 install -U yt-dlp", style="yellow")
                    elif version_age_months > 1:
                        self.output.print(f"   [INFO] yt-dlp version is {version_age_months} month(s) old", style="cyan")
            except (ValueError, IndexError):
                # Can't parse version, skip age check
                pass
            
            return True
        except Exception:
            self.output.error("yt-dlp import failed")
            return False


# ___ URL validator and parser
class URLHandler:
    """Handle and validate YouTube URLs"""
    
    CHANNEL_PATTERNS = [
        r'@([a-zA-Z0-9_-]+)',
        r'/channel/([a-zA-Z0-9_-]+)',
        r'/user/([a-zA-Z0-9_-]+)',
        r'/c/([a-zA-Z0-9_-]+)'
    ]
    
    @staticmethod
    def validate_and_fix(url: str) -> tuple[str, bool, Optional[str]]:
        """
        Validate and fix YouTube URL
        Returns: (fixed_url, is_channel, channel_name)
        """
        # ___ Add https:// if missing
        if not url.startswith(('http://', 'https://')):
            if url.startswith(('www.', 'youtube.com', 'youtu.be')):
                url = f"https://{url}"
            else:
                return url, False, None
        
        # ___ Validate YouTube domain
        if not re.search(r'(youtube\.com|youtu\.be)', url):
            return url, False, None
        
        # ___ Check if channel URL
        for pattern in URLHandler.CHANNEL_PATTERNS:
            match = re.search(pattern, url)
            if match:
                channel_name = match.group(1)
                return url, True, channel_name
        
        return url, False, None


# ___ Channel playlist fetcher with caching
class ChannelPlaylistFetcher:
    """Fetch and cache channel playlists"""
    
    def __init__(self, output: OutputHelper, logger: logging.Logger):
        self.output = output
        self.logger = logger
        self._cache: Dict[str, List[Dict]] = {}
    
    def fetch_playlists(self, channel_url: str) -> List[Dict]:
        """
        Fetch all playlists from channel
        Uses memoization for repeated calls
        """
        # ___ Check cache
        cache_key = hashlib.md5(channel_url.encode()).hexdigest()
        if cache_key in self._cache:
            self.logger.info("Using cached playlist data")
            return self._cache[cache_key]
        
        self.output.info("Fetching playlists from channel...")
        
        # ___ Clean the channel URL (remove any existing path)
        base_url = channel_url.rstrip('/').split('/featured')[0].split('/playlists')[0].split('/videos')[0]
        
        # ___ First, get channel ID
        channel_id = None
        try:
            ydl_opts = {
                'extract_flat': True,
                'quiet': True,
                'no_warnings': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(base_url, download=False)
                if info and 'channel_id' in info:
                    channel_id = info['channel_id']
                    self.logger.info(f"Channel ID: {channel_id}")
        except Exception as e:
            self.logger.warning(f"Could not extract channel ID: {e}")
        
        # ___ Try multiple URL patterns
        url_patterns = []
        
        # ___ Priority 1: Use channel ID if we have it
        if channel_id:
            url_patterns.append(f"https://www.youtube.com/channel/{channel_id}/playlists")
        
        # ___ Priority 2: Use base URL with /playlists
        url_patterns.append(f"{base_url}/playlists")
        
        # ___ Priority 3: Try featured
        url_patterns.append(f"{base_url}/featured")
        
        for url_pattern in url_patterns:
            try:
                ydl_opts = {
                    'extract_flat': 'in_playlist',
                    'quiet': True,
                    'no_warnings': True,
                    'ignoreerrors': True,
                }
                
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    self.logger.info(f"Trying URL: {url_pattern}")
                    info = ydl.extract_info(url_pattern, download=False)
                    
                    if not info:
                        continue
                    
                    playlists = []
                    
                    # ___ Extract playlists from entries
                    if 'entries' in info:
                        for entry in info['entries']:
                            if not entry:
                                continue
                            
                            # ___ Must be a playlist type
                            if entry.get('_type') != 'playlist':
                                continue
                            
                            playlist_id = entry.get('id') or entry.get('playlist_id', '')
                            
                            # ___ Skip if no ID
                            if not playlist_id:
                                self.logger.debug(f"Skipping entry with no ID: {entry.get('title')}")
                                continue
                            
                            # ___ Skip channel IDs (UC*) unless it's an Uploads playlist (UU*)
                            if playlist_id.startswith('UC') and not playlist_id.startswith('UU'):
                                self.logger.debug(f"Skipping channel ID: {playlist_id}")
                                continue
                            
                            # ___ Valid playlist found
                            playlist_url = f"https://www.youtube.com/playlist?list={playlist_id}"
                            
                            playlists.append({
                                'id': playlist_id,
                                'title': entry.get('title', 'Unknown'),
                                'count': entry.get('playlist_count', entry.get('n_entries', 0)),
                                'url': playlist_url
                            })
                            
                            self.logger.debug(f"Found playlist: {playlist_id} - {entry.get('title')}")
                    
                    if playlists:
                        self.logger.info(f"Found {len(playlists)} playlists")
                        self._cache[cache_key] = playlists
                        return playlists
                    
            except Exception as e:
                self.logger.warning(f"Failed with {url_pattern}: {e}")
                continue
        
        self.logger.info("No playlists found using standard methods")
        return []


# ___ Playlist selector with interactive UI
class PlaylistSelector:
    """Interactive playlist selection"""
    
    def __init__(self, output: OutputHelper):
        self.output = output
    
    def display_and_select(self, playlists: List[Dict]) -> List[Dict]:
        """Display playlists and get user selection"""
        
        if not playlists:
            self.output.error("No playlists found")
            return []
        
        # ___ Display table
        if RICH_AVAILABLE:
            self._display_rich_table(playlists)
        else:
            self._display_simple_table(playlists)
        
        # ___ Get selection
        self.output.print("\nOptions:", style="yellow")
        self.output.print("  - Enter numbers (e.g., 1,3,5 or 1-3)")
        self.output.print("  - Enter 'all' for all playlists")
        self.output.print("  - Enter 'save' to save URLs without downloading")
        self.output.print("  - Enter '0' to cancel")
        
        if RICH_AVAILABLE:
            selection = Prompt.ask("\n[purple]Select playlists[/purple]")
        else:
            selection = input("\nSelect playlists: ")
        
        if selection in ('0', 'cancel', 'quit'):
            return []
        
        if selection.lower() == 'all':
            return playlists
        
        if selection.lower() == 'save':
            # ___ Return empty list with special flag
            return []
        
        # ___ Parse selection
        selected_indices = self._parse_selection(selection, len(playlists))
        return [playlists[i-1] for i in selected_indices if 1 <= i <= len(playlists)]
    
    def _display_rich_table(self, playlists: List[Dict]):
        """Display playlists using rich table"""
        table = Table(title="Available Playlists", box=box.ROUNDED)
        table.add_column("#", style="cyan", width=4)
        table.add_column("Title", style="white", max_width=60)
        table.add_column("Tracks", style="green", justify="right")
        
        for idx, pl in enumerate(playlists, 1):
            count = str(pl['count']) if pl['count'] else "?"
            table.add_row(str(idx), safe_title(pl, max_len=60), count)
        
        console = Console()
        console.print(table)
    
    def _display_simple_table(self, playlists: List[Dict]):
        """Display playlists without rich"""
        print("\nAvailable Playlists:")
        print("=" * 80)
        for idx, pl in enumerate(playlists, 1):
            count = str(pl['count']) if pl['count'] else "?"
            print(f"  [{idx:2d}] {safe_title(pl, max_len=60):<60} ({count} tracks)")
        print("=" * 80)
    
    def _parse_selection(self, selection: str, max_count: int) -> Set[int]:
        """Parse selection string into set of indices"""
        indices = set()
        
        parts = selection.split(',')
        for part in parts:
            part = part.strip()
            
            # ___ Range
            if '-' in part:
                try:
                    start, end = map(int, part.split('-'))
                    indices.update(range(start, end + 1))
                except ValueError:
                    continue
            # ___ Single number
            else:
                try:
                    indices.add(int(part))
                except ValueError:
                    continue
        
        # ___ Filter valid indices
        return {i for i in indices if 1 <= i <= max_count}


# ___ High-performance downloader with async and multiprocessing
class DownloadManager:
    """Manage downloads with concurrency and retry logic"""
    
    def __init__(self, config: Config, output: OutputHelper, logger: logging.Logger):
        self.config = config
        self.output = output
        self.logger = logger
        self.failed_downloads: List[str] = []
    
    def get_ydl_opts(self, output_template: str) -> Dict:
        """Get yt-dlp options with ffmpeg HTTP fixes and 403 workarounds"""
        
        opts = {
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': self.config.audio_format,
                'preferredquality': self.config.audio_quality,
            }],
            'outtmpl': output_template,
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
            'writethumbnail': True,
            'embedthumbnail': True,
            'addmetadata': True,
            
            # ___ Critical: Use yt-dlp's built-in downloader to avoid 403
            'external_downloader': None,  # Don't use external downloader
            
            # ___ HTTP options to bypass rate limiting
            'http_chunk_size': 10485760,  # 10MB chunks
            'nocheckcertificate': not self.config.verify_ssl,
            'prefer_insecure': False,
            
            # ___ Retry options
            'retries': 10,
            'fragment_retries': 10,
            'skip_unavailable_fragments': True,
            
            # ___ Use a browser user agent
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            },
            
            # ___ ffmpeg options - simplified to avoid connection issues
            'postprocessor_args': [
                '-reconnect', '1',
                '-reconnect_streamed', '1',
                '-reconnect_delay_max', '5',
            ],
        }
        
        # ___ Check for cookies file (helps with authentication)
        cookies_file = Path.home() / '.config' / 'yt-dlp' / 'cookies.txt'
        if cookies_file.exists():
            opts['cookiefile'] = str(cookies_file)
            self.logger.info("Using cookies file for authentication")
        
        return opts
    
    async def download_url(self, url: str, output_path: str) -> bool:
        """Download single URL with retry logic and rate limit handling"""
        
        consecutive_403_errors = 0
        
        for attempt in range(1, self.config.max_retries + 1):
            try:
                # ___ Add delay to avoid rate limiting (except first attempt)
                if attempt > 1:
                    delay = 2 ** attempt  # Exponential backoff: 4s, 8s, 16s
                    self.logger.info(f"Waiting {delay}s before retry...")
                    await asyncio.sleep(delay)
                
                ydl_opts = self.get_ydl_opts(output_path)
                
                # ___ Run in executor to avoid blocking
                loop = asyncio.get_running_loop()
                await loop.run_in_executor(
                    None,
                    self._sync_download,
                    url,
                    ydl_opts
                )
                
                # ___ Add small delay after successful download
                await asyncio.sleep(0.5)
                
                return True
                
            except Exception as e:
                error_msg = str(e).lower()

                # ___ Permanent failures: do not burn retries
                permanent_markers = (
                    'video unavailable',
                    'is not available',
                    'no longer available',
                    'private video',
                    'has been removed',
                    'account associated with this video has been terminated',
                )
                if any(marker in error_msg for marker in permanent_markers):
                    self.logger.warning(f"Skipping unavailable video: {e}")
                    self.failed_downloads.append(url)
                    return False
                
                # ___ Check for specific 403 errors
                if '403' in error_msg or 'forbidden' in error_msg:
                    consecutive_403_errors += 1
                    self.logger.warning(f"HTTP 403 Forbidden on attempt {attempt}")
                    
                    # ___ If we get multiple 403 errors, likely need update
                    if consecutive_403_errors >= 2:
                        self.output.error("Multiple 403 Forbidden errors detected")
                        self.output.error("This usually means yt-dlp needs updating")
                        self.output.print("\n" + "=" * 80, style="red")
                        self.output.print("SOLUTION: Update yt-dlp", style="yellow")
                        self.output.print("=" * 80 + "\n", style="red")
                        self.output.print("Run this command:", style="cyan")
                        self.output.print("  pip3 install -U yt-dlp", style="green")
                        self.output.print("\nThen try your download again.", style="cyan")
                        self.output.print("\nIf problem persists after update:", style="cyan")
                        self.output.print("  1. Export YouTube cookies (see --help for details)", style="yellow")
                        self.output.print("  2. Reduce workers: --workers 1", style="yellow")
                        self.output.print("  3. Check ffmpeg: ffmpeg -version\n", style="yellow")
                        
                        # Bail out early
                        self.failed_downloads.append(url)
                        return False
                    
                    if attempt < self.config.max_retries:
                        # ___ Longer delay for 403 errors
                        delay = 5 * attempt
                        self.logger.info(f"Rate limited, waiting {delay}s...")
                        await asyncio.sleep(delay)
                    else:
                        self.logger.error(f"Persistent 403 error after {self.config.max_retries} attempts")
                        self.failed_downloads.append(url)
                        return False
                else:
                    # ___ Non-403 error
                    consecutive_403_errors = 0  # Reset counter
                    self.logger.warning(f"Attempt {attempt} failed: {e}")
                    if attempt >= self.config.max_retries:
                        self.failed_downloads.append(url)
                        return False
        
        return False
    
    def _sync_download(self, url: str, ydl_opts: Dict):
        """Synchronous download wrapper for executor"""
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
    
    async def download_playlist(self, playlist_url: str, output_dir: Path, playlist_name: str) -> int:
        """Download entire playlist concurrently"""
        
        self.output.info(f"Processing playlist: {playlist_name}")
        
        # ___ Get playlist entries
        entries = await self._get_playlist_entries(playlist_url)
        
        if not entries:
            self.output.error("Failed to get playlist entries")
            return 0
        
        total = len(entries)
        self.output.info(f"Found {total} tracks")
        
        # ___ Download with progress tracking
        if RICH_AVAILABLE:
            downloaded = await self._download_with_rich_progress(
                entries, output_dir, playlist_name
            )
        else:
            downloaded = await self._download_with_simple_progress(
                entries, output_dir, playlist_name
            )
        
        return downloaded
    
    async def _get_playlist_entries(self, playlist_url: str) -> List[Dict]:
        """Get playlist entries with fallback methods"""
        
        # ___ Method 1: Standard extraction
        ydl_opts = {
            'extract_flat': True,
            'quiet': True,
            'no_warnings': True,
            'ignoreerrors': True,
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(playlist_url, download=False)
                
                if info and 'entries' in info:
                    entries = [e for e in info['entries'] if e]
                    if entries:
                        self.logger.info(f"Method 1 success: {len(entries)} entries")
                        return entries
        except Exception as e:
            self.logger.warning(f"Method 1 failed: {e}")
        
        # ___ Method 2: Try without flat extraction
        ydl_opts = {
            'extract_flat': 'in_playlist',
            'quiet': True,
            'no_warnings': True,
            'ignoreerrors': True,
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(playlist_url, download=False)
                
                if info and 'entries' in info:
                    entries = [e for e in info['entries'] if e]
                    if entries:
                        self.logger.info(f"Method 2 success: {len(entries)} entries")
                        return entries
        except Exception as e:
            self.logger.warning(f"Method 2 failed: {e}")
        
        self.logger.error("All playlist extraction methods failed")
        return []
    
    async def _download_with_rich_progress(self, entries: List[Dict], output_dir: Path, playlist_name: str) -> int:
        """Download with rich progress bar"""
        
        downloaded = 0
        with Progress(SpinnerColumn(), 
                      TextColumn("[progress.description]{task.description}"), BarColumn(),
                      TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
                      TextColumn("({task.completed}/{task.total})"),
                      TimeRemainingColumn(), transient=False,) as progress:
            
            task = progress.add_task(
                f"[cyan]Downloading {playlist_name}", total=len(entries))
            
            # ___ Create semaphore to limit concurrent downloads
            semaphore = asyncio.Semaphore(self.config.max_workers)
            
            async def download_with_semaphore(idx: int, entry: Dict):
                nonlocal downloaded
                async with semaphore:
                    video_id = entry.get('id') if entry else None
                    title = safe_title(entry, max_len=40)
                    progress.update(task, description=f"[cyan][{idx}/{len(entries)}] {title}")

                    if not video_id:
                        self.logger.warning(f"Skipping entry with no video id: {title}")
                        progress.advance(task)
                        return 0

                    output_path = str(output_dir / f"{idx:02d}_%(title)s.%(ext)s")
                    url = f"https://www.youtube.com/watch?v={video_id}"
                    
                    success = await self.download_url(url, output_path)
                    progress.advance(task)
                    
                    if success:
                        downloaded += 1
                    
                    return 1 if success else 0
            
            # ___ Download concurrently
            tasks = [download_with_semaphore(idx, entry) for idx, entry in enumerate(entries, 1)]
            
            # results = await asyncio.gather(*tasks)
            await asyncio.gather(*tasks)
        
        # Progress bar stays visible after completion
        return downloaded
    
    async def _download_with_simple_progress(self, entries: List[Dict], output_dir: Path, playlist_name: str) -> int:
        """Download with simple progress output"""
        
        downloaded = 0
        total = len(entries)
        
        # ___ Create semaphore to limit concurrent downloads
        semaphore = asyncio.Semaphore(self.config.max_workers)
        
        async def download_with_semaphore(idx: int, entry: Dict):
            nonlocal downloaded
            async with semaphore:
                video_id = entry.get('id') if entry else None
                title = safe_title(entry, max_len=50)
                print(f"  [{idx}/{total}] {title}")

                if not video_id:
                    self.logger.warning(f"Skipping entry with no video id: {title}")
                    return False

                output_path = str(output_dir / f"{idx:02d}_%(title)s.%(ext)s")
                url = f"https://www.youtube.com/watch?v={video_id}"
                
                success = await self.download_url(url, output_path)
                
                if success:
                    downloaded += 1
                return success
        
        tasks = [download_with_semaphore(idx, entry) for idx, entry in enumerate(entries, 1)]
        await asyncio.gather(*tasks)
        return downloaded


# ___ Post-download validator
class FileValidator:
    """Validate and fix downloaded files"""
    
    def __init__(self, config: Config, output: OutputHelper, logger: logging.Logger):
        self.config = config
        self.output = output
        self.logger = logger
    
    def validate_directory(self, directory: Path) -> Dict[str, int]:
        """
        Validate all audio files in directory
        Returns: stats dictionary
        """
        stats = {
            'total': 0,
            'valid_mp3': 0,
            'converted': 0,
            'failed': 0
        }
        
        self.output.info("Validating downloaded files...")
        
        # ___ Find all audio files
        audio_extensions = {'.mp3', '.m4a', '.opus', '.webm', '.ogg', '.aac'}
        audio_files = []
        
        for ext in audio_extensions:
            audio_files.extend(directory.rglob(f'*{ext}'))
        
        stats['total'] = len(audio_files)
        
        if not audio_files:
            return stats
        
        # ___ Validate each file
        for file_path in audio_files:
            if file_path.suffix == '.mp3':
                if self._validate_mp3(file_path):
                    stats['valid_mp3'] += 1
                else:
                    self._move_to_failed(file_path)
                    stats['failed'] += 1
            else:
                # ___ Try to convert
                if self._convert_to_mp3(file_path):
                    stats['converted'] += 1
                    stats['valid_mp3'] += 1
                else:
                    self._move_to_failed(file_path)
                    stats['failed'] += 1
        
        return stats
    
    def _validate_mp3(self, file_path: Path) -> bool:
        """Validate MP3 file"""
        
        if not MUTAGEN_AVAILABLE:
            # ___ Basic size check
            return file_path.stat().st_size > 1000
        
        try:
            audio = MP3(file_path)
            return audio.info.length > 0
        except Exception as e:
            self.logger.warning(f"Invalid MP3: {file_path.name} - {e}")
            return False
    
    def _convert_to_mp3(self, file_path: Path) -> bool:
        """Convert audio file to MP3"""
        import subprocess
        
        output_path = file_path.with_suffix('.mp3')
        
        try:
            subprocess.run(['ffmpeg', '-i', str(file_path), '-vn', '-ar', '44100', '-ac', '2', '-b:a', '192k',  str(output_path) ], check=True, capture_output=True, timeout=60)
        # try:
        #     subprocess.run(
        #         [
        #             'ffmpeg',
        #             '-i', str(file_path),
        #             '-vn',  # No video
        #             '-ar', '44100',  # Sample rate
        #             '-ac', '2',  # Stereo
        #             '-b:a', '192k',  # Bitrate
        #             str(output_path)
        #         ],
        #         check=True,
        #         capture_output=True,
        #         timeout=60
        #     )
            
            # ___ Remove original
            file_path.unlink()
            self.logger.info(f"Converted: {file_path.name} -> {output_path.name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Conversion failed: {file_path.name} - {e}")
            return False
    
    def _move_to_failed(self, file_path: Path):
        """Move failed file to failed directory"""
        try:
            dest = self.config.failed_dir / file_path.name
            
            # ___ Handle name collision
            counter = 1
            while dest.exists():
                dest = self.config.failed_dir / f"{file_path.stem}_{counter}{file_path.suffix}"
                counter += 1
            
            file_path.rename(dest)
            self.logger.info(f"Moved to failed: {file_path.name}")
            
        except Exception as e:
            self.logger.error(f"Failed to move file: {e}")


# ___ URL storage manager
class URLStorageManager:
    """Save playlist URLs to files"""
    
    def __init__(self, output: OutputHelper):
        self.output = output
    
    def save_playlists(self, channel_name: str, playlists: List[Dict], timestamp: str) -> Path:
        """Save playlist URLs to file"""
        
        storage_dir = Path(f"{channel_name}_playlists")
        storage_dir.mkdir(exist_ok=True)
        output_file = storage_dir / f"playlists_{timestamp}.txt"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(f"# Channel: {channel_name}\n")
            f.write(f"# Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"# Playlists: {len(playlists)}\n\n")
            
            for idx, pl in enumerate(playlists, 1):
                f.write(f"# [{idx}] {pl['title']} ({pl['count']} tracks)\n")
                f.write(f"{pl['url']}\n\n")
        
        self.output.success(f"Saved URLs to: {output_file}")
        return output_file


# ___ Main application
class YouTubeAudioDownloader:
    """Main application orchestrator"""
    
    def __init__(self):
        self.config = Config()
        self.output = OutputHelper()
        self.logger = setup_logging(self.config)
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    async def run(self, url: str):
        """Main execution flow"""
        
        # ___ Pre-flight checks
        checker = PreflightChecker(self.output)
        if not checker.check_all():
            sys.exit(1)
        
        print()
        
        # ___ Validate URL
        fixed_url, is_channel, channel_name = URLHandler.validate_and_fix(url)
        
        if fixed_url != url:
            self.output.info(f"URL fixed: {fixed_url}")
        
        self.output.info(f"Processing: {fixed_url}")
        
        # ___ Handle channel vs direct URL
        if is_channel:
            await self._handle_channel(fixed_url, channel_name)
        else:
            await self._handle_direct_url(fixed_url)
        
        # ___ Validate downloads (only if we have files in download dir)
        if any(self.config.download_dir.rglob('*.*')):
            validator = FileValidator(self.config, self.output, self.logger)
            stats = validator.validate_directory(self.config.download_dir)
            self._print_summary(stats)
        else:
            self.output.info("No files to validate")
    
    async def _handle_channel(self, channel_url: str, channel_name: str):
        """Handle channel URL"""
        
        self.output.info(f"Channel detected: {channel_name}")
        
        # ___ Fetch playlists
        fetcher = ChannelPlaylistFetcher(self.output, self.logger)
        playlists = fetcher.fetch_playlists(channel_url)
        
        if not playlists:
            # self.output.error("\t\tNo playlists found in channel")
            self.output.error(f"\t [magenta bold]Channel[/magenta bold]: {channel_url} <-- Playlists [red bold]not found[/red bold]:")
            
            # ___ Offer to download recent videos instead
            if RICH_AVAILABLE:
                download_videos = Confirm.ask("\nDownload recent videos from channel instead?")
            else:
                download_videos = input("\nDownload recent videos instead? [y/N]: ").lower() == 'y'
            
            if download_videos:
                await self._handle_channel_videos(channel_url, channel_name)
            return
        
        # ___ Interactive selection
        selector = PlaylistSelector(self.output)
        selected = selector.display_and_select(playlists)
        
        # ___ Check if user chose to only save URLs
        if not selected:
            if RICH_AVAILABLE:
                save_only = Confirm.ask(f"\nSave playlist URLs to {channel_name}_playlists/ without downloading?")
            else:
                save_only = input("\nSave URLs without downloading? [y/N]: ").lower() == 'y'
            
            if save_only:
                storage = URLStorageManager(self.output)
                storage.save_playlists(channel_name, playlists, self.timestamp)
            else:
                self.output.info("No playlists selected")
            return
        
        self.output.success(f"Selected {len(selected)} playlists")
        
        # ___ Ask about URL storage (optional when downloading)
        if RICH_AVAILABLE:
            save_urls = Confirm.ask(f"\nAlso save playlist URLs to {channel_name}_playlists/?")
        else:
            save_urls = input(f"\nAlso save URLs to {channel_name}_playlists/? [y/N]: ").lower() == 'y'
        
        if save_urls:
            storage = URLStorageManager(self.output)
            storage.save_playlists(channel_name, selected, self.timestamp)
        
        # ___ Download playlists
        manager = DownloadManager(self.config, self.output, self.logger)
        
        for idx, playlist in enumerate(selected, 1):
            self.output.info(f"\n[{idx}/{len(selected)}] {playlist['title']}")
            
            # ___ Create output directory - simplified structure
            playlist_dir_name = re.sub(r'[^\w\s-]', '_', playlist['title'])[:50]
            output_dir = self.config.download_dir / playlist_dir_name
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # ___ Download
            downloaded = await manager.download_playlist(
                playlist['url'],
                output_dir,
                playlist['title']
            )
            
            self.output.success(f"Downloaded {downloaded} tracks")
    
    async def _handle_channel_videos(self, channel_url: str, channel_name: str):
        """Handle downloading recent videos from channel"""
        
        self.output.info("[magenta bold]Fetching[/magenta bold] recent videos from channel ...")
        
        # ___ Clean the channel URL (remove any existing path)
        base_url = channel_url.rstrip('/').split('/featured')[0].split('/playlists')[0].split('/videos')[0]
        videos_url = f"{base_url}/videos"
        
        ydl_opts = {'extract_flat': True, 'quiet': True, 'no_warnings': True,}
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(videos_url, download=False)
                
                if not info or 'entries' not in info:
                    self.output.error("Could not fetch channel videos")
                    return
                
                # ___ Filter to get only actual video IDs (not playlists)
                videos = []
                for e in info['entries']:
                    if not e:
                        continue
                    
                    entry_id = e.get('id', '')
                    entry_type = e.get('_type', '')
                    
                    # ___ Skip playlists
                    if entry_type == 'playlist':
                        self.logger.debug(f"Skipping playlist: {e.get('title')}")
                        continue
                    
                    # ___ Playlist IDs start with PL/UU/FL/etc (not 11-char video IDs)
                    # ___ Video IDs are exactly 11 characters and alphanumeric with - and _
                    if not entry_id or len(entry_id) != YOUTUBE_VIDEO_ID_LENGTH:
                        self.logger.debug(f"Skipping non-video ID: {entry_id}")
                        continue
                    
                    # ___ Valid video
                    videos.append(e)
                
                if not videos:
                    self.output.error("No videos found (only playlists or invalid entries)")
                    return
                
                total_available = len(videos)
                self.output.info(f"Found {total_available} videos in channel")
                
                # ___ Ask how many to download
                if RICH_AVAILABLE:
                    count_str = Prompt.ask(f"\nHow many videos to download? (1-{total_available})", default="10"
)
                else:
                    count_str = input(f"\nHow many videos? (1-{total_available}) [10]: ") or "10"
                
                try:
                    count = int(count_str)
                    count = max(1, min(count, total_available))
                except ValueError:
                    count = 10
                
                selected_videos = videos[:count]
                
                if count < total_available:
                    self.output.info(f"Downloading {count} of {total_available} videos (most recent)")
                else:
                    self.output.info(f"Downloading all {count} videos")
                
                # ___ Download videos - simplified directory structure
                output_dir = self.config.download_dir / "Videos"
                output_dir.mkdir(parents=True, exist_ok=True)
                
                manager = DownloadManager(self.config, self.output, self.logger)
                
                # ___ Create semaphore for concurrent downloads
                semaphore = asyncio.Semaphore(self.config.max_workers)
                
                downloaded = 0
                
                async def download_video(idx: int, video: Dict):
                    nonlocal downloaded
                    async with semaphore:
                        video_id = video.get('id') if video else None
                        title = safe_title(video, max_len=60)
                        self.output.info(f"[{idx}/{count}] {title}")

                        if not video_id:
                            self.output.error(f"[{idx}/{count}] Failed: missing video id")
                            return False

                        url = f"https://www.youtube.com/watch?v={video_id}"
                        output_path = str(output_dir / f"{idx:02d}_%(title)s.%(ext)s")
                        
                        success = await manager.download_url(url, output_path)
                        if success:
                            downloaded += 1
                            self.output.success(f"\t[{idx}/{count}] Downloaded: {title}")
                        else:
                            self.output.error(f"[{idx}/{count}] Failed: {title}")
                        
                        return success
                
                # ___ Download sequentially to avoid progress bar issues
                for idx, video in enumerate(selected_videos, 1):
                    await download_video(idx, video)
                
                self.output.success(f"\nCompleted: {downloaded}/{count} videos downloaded successfully")
                
                if downloaded < count:
                    self.output.error(f"Failed: {count - downloaded} videos failed to download")
                
        except Exception as e:
            self.logger.error(f"Failed to download channel videos: {e}")
            self.output.error(f"Download failed: {e}")
    
    async def _handle_direct_url(self, url: str):
        """Handle direct video/playlist URL"""
        
        # ___ Check if playlist
        if 'list=' in url:
            self.output.info("Playlist detected")
            manager = DownloadManager(self.config, self.output, self.logger)
            downloaded = await manager.download_playlist(url, self.config.download_dir, "Playlist")
            self.output.success(f"Downloaded {downloaded} tracks")
        else:
            # ___ Single video
            self.output.info("Single video detected")
            
            if RICH_AVAILABLE:
                confirm = Confirm.ask("Download?")
            else:
                confirm = input("Download? [Y/n]: ").lower() != 'n'
            
            if not confirm:
                self.output.info("Cancelled")
                return
            
            manager = DownloadManager(self.config, self.output, self.logger)
            output_path = str(self.config.download_dir / "%(title)s.%(ext)s")
            success = await manager.download_url(url, output_path)
            
            if success:
                self.output.success("Download complete")
            else:
                self.output.error("Download failed")
    
    def _print_summary(self, stats: Dict[str, int]):
        """Print final summary"""
        
        print()
        self.output.info("=" * 80)
        self.output.success("Download complete")
        self.output.info(f"Files saved to: {self.config.download_dir}")
        self.output.info(f"Valid MP3 files: {stats['valid_mp3']}")
        
        if stats['converted'] > 0:
            self.output.info(f"Converted files: {stats['converted']}")
        
        if stats['failed'] > 0:
            self.output.error(f"Failed files: {stats['failed']} (moved to {self.config.failed_dir})")
        
        self.output.info("=" * 80)


# ___ CLI entry point
def main():
    """CLI entry point"""
    
    parser = argparse.ArgumentParser(
        description='YouTube Audio Downloader - High Performance Python Edition',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s "https://youtube.com/watch?v=VIDEO_ID"
  %(prog)s "https://youtube.com/playlist?list=PLAYLIST_ID"
  %(prog)s "https://youtube.com/@ChannelName"
  
  %(prog)s --workers 2 --quality 192 "URL"

Troubleshooting HTTP 403 Errors:
═══════════════════════════════════════════════════════════════════
  1. UPDATE YT-DLP (MOST COMMON FIX):
     pip3 install -U yt-dlp
     
     YouTube changes their API frequently, causing 403 errors.
     Updating yt-dlp usually fixes this immediately.
  
  2. CHECK FFMPEG:
     ffmpeg -version
     
     Make sure ffmpeg is installed and working:
     - macOS:   brew install ffmpeg
     - Ubuntu:  sudo apt install ffmpeg
     - Windows: Download from https://ffmpeg.org/download.html
  
  3. EXPORT BROWSER COOKIES (if update doesn't help):
     - Install extension: "Get cookies.txt LOCALLY"
     - Visit youtube.com (logged in)
     - Export cookies
     - Save to: ~/.config/yt-dlp/cookies.txt
  
  4. REDUCE CONCURRENT DOWNLOADS:
     %(prog)s --workers 1 "URL"

  Run './setup_youtube_cookies.sh' for cookie export help.
═══════════════════════════════════════════════════════════════════
        """
    )
    
    parser.add_argument('url', help='YouTube URL (video, playlist, or channel)')
    parser.add_argument(
        '--workers',
        type=int,
        default=2,
        help='Number of concurrent downloads (default: 2, recommended: 1-2 to avoid 403 errors)'
    )
    parser.add_argument(
        '--max-retries',
        type=int,
        default=3,
        help='Maximum retry attempts (default: 3)'
    )
    parser.add_argument(
        '--quality',
        type=str,
        default='0',
        choices=['0', '128', '192', '256', '320'],
        help='Audio quality: 0=best (default), 320=320kbps, 192=192kbps, 128=128kbps'
    )
    parser.add_argument(
        '--verbose',
        '-v',
        action='store_true',
        help='Enable verbose logging output'
    )
    parser.add_argument(
        '--no-verify-ssl',
        action='store_true',
        help='Disable SSL certificate verification (insecure; use only for troubleshooting)'
    )
    
    args = parser.parse_args()
    
    # ___ Create app with custom config
    app = YouTubeAudioDownloader()
    app.config.max_workers = args.workers
    app.config.max_retries = args.max_retries
    app.config.audio_quality = args.quality
    app.config.verbose = args.verbose
    app.config.verify_ssl = not args.no_verify_ssl
    
    # ___ Run async
    try:
        asyncio.run(app.run(args.url))
    except KeyboardInterrupt:
        print("\n\nCancelled by user")
        sys.exit(0)


if __name__ == "__main__":
    main()

