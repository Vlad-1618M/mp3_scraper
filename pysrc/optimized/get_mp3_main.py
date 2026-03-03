#!/usr/bin/env python3
# __ -*- coding: utf-8 -*-:

""" YouTube Audio Downloader - Pipeline Edition
    High-performance 4-stage pipeline for maximum throughput """

import sys
import asyncio
import argparse
from pathlib import Path

try:
    import yt_dlp
except ImportError:
    print("ERROR:\t--> yt-dlp not installed")
    print("install:\t--> pip3 install yt-dlp")
    sys.exit(1)

# __ Bootstrap: ensure repo root on path for direct script run or package import
_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from pysrc.constants import YOUTUBE_VIDEO_ID_LENGTH
from pysrc.optimized.core import Config
from pysrc.optimized.utils import OutputHelper, setup_logging
from pysrc.optimized.pipeline import DownloadPipeline


class YouTubeDownloaderApp:
    """Main application with pipeline support."""
    
    def __init__(self, config: Config):
        self.config = config
        self.output = OutputHelper()
        self.logger = setup_logging(config.log_dir, config.verbose)
    
    async def run(self, url: str):
        """Main execution flow."""
        self.output.info("YouTube Audio Downloader - Pipeline Edition")
        self.output.info(f"Processing: {url}")
        
        # __ Get video list:
        videos = await self._get_video_list(url)
        
        if not videos:
            self.output.error("No videos found")
            self.output.info("Possible causes:")
            self.output.info("  1. URL points to /playlists or /featured tab (no individual videos)")
            self.output.info("  2. Channel has no public videos")
            self.output.info("  3. Private or deleted content")
            self.output.info("")
            self.output.info("Try these instead:")
            
            # __ Suggest alternatives:
            if '/playlists' in url or '/featured' in url:
                base = url.split('/playlists')[0].split('/featured')[0]
                self.output.info(f"  Videos tab:  {base}/videos")
                self.output.info(f"  Channel URL: {base}")
            
            return
        
        self.output.info(f"Found {len(videos)} videos")
        
        # __ Ask how many to download if it's a large list:
        if len(videos) > 10:
            count = self._ask_download_count(len(videos))
            videos = videos[:count]
            print()  # __ Visual separator:
        
        # __ Create output directory:
        output_dir = self.config.download_dir / "Downloads"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # __ Run pipeline:
        pipeline = DownloadPipeline(self.config, self.output, self.logger)
        
        # __ Convert video dicts to URLs:
        urls = [f"https://www.youtube.com/watch?v={v['id']}" for v in videos]
        
        downloaded = await pipeline.process_urls(urls, output_dir, "Downloads")
        
        # __ Summary:
        self.output.success(f"\nPipeline complete: {downloaded}/{len(videos)} videos downloaded")
        
        if pipeline.failed > 0:
            self.output.warning(f"Failed: {pipeline.failed} videos")
    
    async def _get_video_list(self, url: str) -> list:
        """Get list of videos from URL (playlist, channel, or single)."""
        
        # __ Clean URL - handle /playlists, /featured, /videos tabs:
        base_url = url.rstrip('/').split('/featured')[0].split('/playlists')[0]
        
        # __ Try different URL patterns:
        url_patterns = [
            url,  # __ Original URL:
            f"{base_url}/videos",  # __ Channel videos tab:
            base_url,  # __ Base channel URL:
        ]
        
        for try_url in url_patterns:
            try:
                self.logger.debug(f"Trying URL: {try_url}")
                
                ydl_opts = {
                    'extract_flat': True,
                    'quiet': True,
                    'no_warnings': True,
                    'ignoreerrors': True,
                }
                
                with yt_dlp.YoutubeDL(ydl_opts) as ydl_tool:
                    info = ydl_tool.extract_info(try_url, download=False)
                    
                    if not info:
                        continue
                    
                    # __ Check if playlist/channel with entries:
                    if 'entries' in info:
                        videos = []
                        for entry in info['entries']:
                            if not entry:
                                continue
                            
                            entry_id = entry.get('id', '')
                            entry_type = entry.get('_type', '')
                            
                            # __ Skip playlists:
                            if entry_type == 'playlist':
                                continue
                            
                            # __ Only keep videos (11 char IDs):
                            if entry_id and len(entry_id) == YOUTUBE_VIDEO_ID_LENGTH:
                                videos.append(entry)
                        
                        if videos:
                            self.logger.info(f"Found {len(videos)} videos from {try_url}")
                            return videos
                    
                    # __ Single video:
                    if info.get('id') and len(info.get('id', '')) == YOUTUBE_VIDEO_ID_LENGTH:
                        return [info]
                    
            except Exception as e:
                self.logger.debug(f"Failed with {try_url}: {e}")
                continue
        
        self.logger.error("Could not extract videos from any URL pattern")
        return []
    
    def _ask_download_count(self, total: int) -> int:
        """Ask user how many videos to download."""
        try:
            response = input(f"\nHow many videos to download? (1-{total}) [10]: ").strip()
            if not response:
                count = min(10, total)
                self.output.info(f"Downloading {count} videos (default)")
                return count
            
            count = int(response)
            count = max(1, min(count, total))
            self.output.info(f"Downloading {count} videos")
            return count
            
        except (ValueError, KeyboardInterrupt):
            count = min(10, total)
            self.output.info(f"Invalid input - downloading {count} videos (default)")
            return count


def main():
    """cli args - entrypoint: """
    
    parser = argparse.ArgumentParser(description='YouTube Audio Downloader - Pipeline Edition', formatter_class=argparse.RawDescriptionHelpFormatter, epilog="""
                        Pipeline Architecture:
                        ══════════════════════════════════════════════════════════════════
                        Stage 1: Metadata Fetcher  (10 workers)  - Fast, fetch video info
                        Stage 2: Audio Downloader  (2 workers)   - Rate-limited downloads
                        Stage 3: Audio Converter   (CPU cores-1) - Parallel MP3 conversion
                        Stage 4: Thumbnail Embedder (5 workers)  - Fast metadata embedding

                        This pipeline provides 5-10x speedup over sequential processing!

                        Examples:
                        %(prog)s "https://youtube.com/watch?v=VIDEO_ID"
                        %(prog)s "https://youtube.com/playlist?list=PLAYLIST_ID"
                        %(prog)s "https://youtube.com/@ChannelName/videos"
                        
                        %(prog)s --download-workers 3 --convert-workers 8 "URL"

                        Troubleshooting:
                        - Update yt-dlp: pip3 install -U yt-dlp
                        - Check ffmpeg: ffmpeg -version
                        - Export cookies: ~/.config/yt-dlp/cookies.txt
                        ══════════════════════════════════════════════════════════════════
                                """)
    
    parser.add_argument('url', help='YouTube URL (video, playlist, or channel)')
    parser.add_argument(
        '--metadata-workers',
        type=int,
        default=10,
        help='Metadata fetcher workers (default: 10)'
    )
    parser.add_argument(
        '--download-workers',
        type=int,
        default=2,
        help='Download workers (default: 2, avoid 403 errors)'
    )
    parser.add_argument(
        '--convert-workers',
        type=int,
        default=None,
        help='Converter workers (default: auto-detect CPU cores)'
    )
    parser.add_argument(
        '--embed-workers',
        type=int,
        default=5,
        help='Embed workers (default: 5)'
    )
    parser.add_argument(
        '--quality',
        type=str,
        default='0',
        choices=['0', '128', '192', '256', '320'],
        help='Audio quality: 0=best (default), 320=320kbps'
    )
    parser.add_argument(
        '--verbose',
        '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    # __ Validate worker counts:
    if args.metadata_workers < 1:
        print("ERROR: metadata-workers must be >= 1")
        sys.exit(1)
    if args.download_workers < 1:
        print("ERROR: download-workers must be >= 1")
        sys.exit(1)
    if args.convert_workers is not None and args.convert_workers < 1:
        print("ERROR: convert-workers must be >= 1")
        sys.exit(1)
    if args.embed_workers < 1:
        print("ERROR: embed-workers must be >= 1")
        sys.exit(1)
    
    # __ Create config:
    config = Config()
    config.metadata_workers = args.metadata_workers
    config.download_workers = args.download_workers
    if args.convert_workers:
        config.convert_workers = args.convert_workers
    config.embed_workers = args.embed_workers
    config.audio_quality = args.quality
    config.verbose = args.verbose
    
    # __ Run app:
    app = YouTubeDownloaderApp(config)
    try:
        asyncio.run(app.run(args.url))
    except KeyboardInterrupt:
        print("\n\nCancelled by user")
        sys.exit(0)


if __name__ == "__main__":
    main()
