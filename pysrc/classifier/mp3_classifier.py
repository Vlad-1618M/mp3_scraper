#!/usr/bin/env python3

""" MP3 Organizer with Decision Tree Classification:
    Organizes MP3 files by artist with metadata management and configurable rules:"""

# import sys
import re
import sys
import logging
import time
import json
import shutil
import hashlib
import argparse
import datetime
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Any, Optional

# __ Bootstrap: ensure repo root on path for pysrc imports
_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from pysrc.constants import HASH_CHUNK_SIZE

logger = logging.getLogger(__name__)


class MP3Classifier:
    """ MP3 file classifier with artist based directory structure
        Supports [youtube_mp3_config.json] config file for customizable rules:
        Consolidates scatterd *.josn metadata and handles invalid files: """

    # ___ Default configuration
    DEFAULT_CONFIG = {
        "filename_cleaning": {
            "normalize_fullwidth_chars": True,
            "replace_multiple_underscores": True
        },
        "invalid_patterns": {
            "forbidden_sequences": ["____", "----", "//", "\\\\"],  # 4+ instead of 3+
            "forbidden_chars": r"[\x00-\x1f\x7f]"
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
            "organized_by_first_char": False,
            "custom_base_name": "processed_mp3_library",
            "use_timestamp_suffix": False
        },
        "duplicate_handling": {
            "check_hash": True,
            "skip_identical_files": True,
            "rename_pattern": "_duplicate_{count}"
        }
    }
# ___ Fullwidth to ASCII mapping (EXPANDED)
    FULLWIDTH_MAP = {
        # ______ Punctuation settings:
        '：': ':',      # Fullwidth colon:
        '｜': '|',      # Fullwidth vertical bar:
        '，': ',',      # Fullwidth comma:
        '（': '(',      # Fullwidth left paren:
        '）': ')',      # Fullwidth right paren:
        '！': '!',      # Fullwidth exclamation:
        '？': '?',      # Fullwidth question mark:
        '；': ';',      # Fullwidth semicolon:
        '＊': '*',      # Fullwidth asterisk:
        '＂': '"',      # Fullwidth quotation mark:
        '\u2018': "'",  # LEFT SINGLE QUOTATION MARK '
        '\u2019': "'",  # RIGHT SINGLE QUOTATION MARK '
        '\u201c': '"',  # LEFT DOUBLE QUOTATION MARK "
        '\u201d': '"',  # RIGHT DOUBLE QUOTATION MARK "
        '／': '/',      # Fullwidth solidus:
        '＃': '#',      # Fullwidth hash:
        '＆': '&',      # Fullwidth ampersand:
        '＠': '@',      # Fullwidth at sign:
        '％': '%',      # Fullwidth percent:
        '＋': '+',      # Fullwidth plus:
        '＝': '=',      # Fullwidth equals:
        '＜': '<',      # Fullwidth less than:
        '＞': '>',      # Fullwidth greater than:
        '［': '[',      # Fullwidth left bracket:
        '］': ']',      # Fullwidth right bracket:
        '｛': '{',      # Fullwidth left brace:
        '｝': '}',      # Fullwidth right brace:

        # ______ Dashes - normalize to regular hyphen:
        '–': '-',       # EN DASH (U+2013):
        '—': '-',       # EM DASH (U+2014):
        '−': '-',       # MINUS SIGN:
        '‐': '-',       # HYPHEN:
        '‑': '-',       # NON-BREAKING HYPHEN:

        # ______ Slashes - normalize to regular slash (will be caught as forbidden):
        '⧸': '/',   # BIG SOLIDUS
    }

    def __init__(self, source_dir: str = ".", log_file: str = "classifier_log.json",
                 config_file: Optional[str] = None):
        self.source_dir = Path(source_dir).resolve()
        self.config = self.load_config(config_file)

        # ___ Setup root directory for organized files
        self.organized_root = self.setup_organized_root()

        # ___ Setup directories from config
        self.metadata_dir = self.organized_root / self.config['output_directories']['metadata_dir']
        self.log_dir = self.organized_root / self.config['output_directories']['log_dir']
        self.log_file = self.log_dir / log_file

        self.files_dict = defaultdict(dict)
        self.decision_tree = None
        self.organized_count = 0
        self.skipped_count = 0
        self.json_files = []
        self.start_time = time.time()

        # ___ Hash tracking for duplicate detection
        self.hash_registry = defaultdict(list)  # hash -> [file_paths]

        # ___ Build invalid pattern from config
        self.invalid_pattern = self.build_invalid_pattern()

    def load_config(self, config_file: Optional[str]) -> Dict:
        """ Load configuration from file or use defaults:"""

        if config_file and Path(config_file).exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)

                # ___ Deep merge user config with defaults
                config = json.loads(json.dumps(self.DEFAULT_CONFIG))  # Deep copy

                def deep_merge(base, update):
                    """Recursively merge update into base"""
                    for key, value in update.items():
                        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                            deep_merge(base[key], value)
                        else:
                            base[key] = value
                    return base

                config = deep_merge(config, user_config)
                print(f"\nJOB (CONFIG): Custom Config Loaded | {Path(config_file).name}")
                return config
            except Exception as e:
                print(f"JOB (WARNING): Failed to load config: {e}, using defaults")

        return json.loads(json.dumps(self.DEFAULT_CONFIG))  # Deep copy

    def setup_organized_root(self) -> Path:
        """ Setup root directory for organized files based on config
            Examples:
                custom_base_name="Space_Matters" → /path/Space_Matters/
                custom_base_name="חלל_זה_חשוב" → /path/חלל_זה_חשוב/
                custom_base_name="Космос_важен" + timestamp → /path/Космос_важен_20260123_143052/ """
        
        custom_base = self.config['output_directories'].get('custom_base_name')
        use_timestamp = self.config['output_directories'].get('use_timestamp_suffix', False)

        if custom_base:
            # ___ Use custom base directory name (supports Unicode)
            root_name = custom_base

            if use_timestamp:
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                root_name = f"{custom_base}_{timestamp}"

            organized_root = self.source_dir / root_name
        else:
            # ___ Use source directory as root
            organized_root = self.source_dir

        return organized_root

    def save_default_config(self, output_file: str = "classifier_config.json"):
        """ Save default configuration to file for user customization:"""

        output_path = self.source_dir / output_file
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.DEFAULT_CONFIG, f, indent=4, ensure_ascii=False)
        print(f"JOB (CONFIG): Default configuration saved to {output_path}")
        return output_path

    def build_invalid_pattern(self) -> re.Pattern:
        """Build regex pattern for invalid characters from config:"""

        sequences = self.config['invalid_patterns']['forbidden_sequences']
        chars = self.config['invalid_patterns']['forbidden_chars']

        # ___ Escape sequences for regex
        escaped_sequences = [re.escape(seq) for seq in sequences]
        pattern_str = '|'.join(escaped_sequences) + '|' + chars

        return re.compile(pattern_str)

    def normalize_filename(self, filename: str) -> str:
        """ Normalize filename according to config rules:
            Collapses long underscore/dash sequences before validation:"""
        normalized = filename

        # ___ Replace fullwidth Unicode characters
        if self.config['filename_cleaning']['normalize_fullwidth_chars']:
            for fullwidth, ascii_char in self.FULLWIDTH_MAP.items():
                normalized = normalized.replace(fullwidth, ascii_char)

        # ___ Collapse very long underscore/dash sequences (10+) to single char
        # This prevents "_____________________1_file.mp3" from being rejected
        normalized = re.sub(r'_{10,}', '_', normalized)
        normalized = re.sub(r'-{10,}', '-', normalized)

        # ___ Replace multiple underscores with single underscore
        if self.config['filename_cleaning']['replace_multiple_underscores']:
            normalized = re.sub(r'__+', '_', normalized)

        return normalized

    def validate_filename(self, filename: str) -> bool:
        """ Validate filename against configured patterns:
            Permissive approach, allows pipe and other chars after normalization:"""
        
        # ___ Normalize first
        normalized = self.normalize_filename(filename)

        # ___ Check for invalid patterns (forbidden sequences)
        if self.invalid_pattern.search(normalized):
            return False

        # ___ Permissive pattern: excludes only truly dangerous chars
        # Excludes ONLY: control chars, path separators (/ \)
        # Allows: | : * ? " # – — and all Unicode
        valid_pattern = re.compile(r'^[^\x00-\x1f\x7f/\\]+\.mp3$', re.IGNORECASE | re.UNICODE)
        return bool(valid_pattern.match(normalized))

    def scan_directory(self, hash_workers: int = 4) -> Dict[str, Dict]:
        """ Scan directory for .mp3 files and .json files
            Uses parallel hashing for faster processing.
            Returns: file info dictionary: """
        
        logger.info("Scanning %s", self.source_dir)

        # ___ Find all MP3 files
        mp3_patterns = ['*.mp3', '*.MP3', '*.Mp3']
        mp3_files = []
        for pattern in mp3_patterns:
            mp3_files.extend(self.source_dir.rglob(pattern))

        # ___ Find all JSON files
        self.json_files = list(self.source_dir.rglob('*.json'))

        logger.info("Found %d .MP3 files", len(mp3_files))
        logger.info("Found %d .JSON files", len(self.json_files))

        # ___ Pre-compute hashes in parallel (I/O bound):
        hash_cache = {}
        workers = min(hash_workers, len(mp3_files), 8) or 1
        if mp3_files:
            with ThreadPoolExecutor(max_workers=workers) as executor:
                future_to_path = {executor.submit(self.calculate_file_hash, fp): fp for fp in mp3_files}
                for future in as_completed(future_to_path):
                    file_path = future_to_path[future]
                    try:
                        hash_cache[str(file_path)] = future.result()
                    except (OSError, IOError) as e:
                        logger.warning("Failed to hash %s: %s", file_path.name, e)

        for idx, file_path in enumerate(mp3_files, 1):
            try:
                file_info = self.extract_file_info(file_path, precomputed_hash=hash_cache.get(str(file_path)))
                self.files_dict[str(file_path)] = file_info
                if idx % 10 == 0:
                    logger.info("Processed %d/%d files", idx, len(mp3_files))
            except (OSError, IOError, ValueError) as e:
                logger.error("Processing %s: %s", file_path.name, e)

        logger.info("Processed %d files", len(self.files_dict))
        return self.files_dict

    def extract_file_info(self, file_path: Path, precomputed_hash: Optional[str] = None) -> Dict[str, Any]:
        """ Extract metadata and file information from .mp3 """
        # ___ Normalize filename for processing
        normalized_name = self.normalize_filename(file_path.name)

        file_hash = precomputed_hash if precomputed_hash is not None else self.calculate_file_hash(file_path)
        file_info = {
            'path': str(file_path),
            'name': file_path.name,
            'normalized_name': normalized_name,
            'size': file_path.stat().st_size,
            'modified': datetime.datetime.fromtimestamp(file_path.stat().st_mtime).isoformat(),
            'extension': file_path.suffix.lower(),
            'file_type': 'mp3',
            'directory': str(file_path.parent),
            'hash': file_hash,
            'valid_filename': self.validate_filename(file_path.name)
        }

        # ___ Extract audio metadata from normalized filename
        audio_info = self.extract_audio_metadata(normalized_name)
        file_info.update(audio_info)

        # ___ Extract features for decision tree
        features = self.extract_features(file_info)
        file_info['features'] = features

        return file_info

    def calculate_file_hash(self, file_path: Path) -> str:
        """ Calculate MD5 hash of file for duplicate detection: """
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(HASH_CHUNK_SIZE), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()

    def extract_audio_metadata(self, filename: str) -> Dict[str, Any]:
        """ Extract metadata from normalized filename: 
            Supports multiple artist extraction patterns from config: """
        metadata = {
            'artist': 'Unknown',
            'title': 'Unknown',
            'album': 'Unknown',
            'genre': 'Unknown',
            'year': 'Unknown',
            'track_number': '0',
            'duration': 0,
            'bitrate': 0,
            'sample_rate': 0
        }

        # ___ Remove .mp3 extension for processing
        filename_stem = filename.replace('.mp3', '').replace('.MP3', '').replace('.Mp3', '')

        # ___ Extract track number if present
        track_match = re.match(r'^(\d+)[_-](.+)$', filename_stem)
        if track_match:
            metadata['track_number'] = track_match.group(1)
            remaining = track_match.group(2).strip()
        else:
            remaining = filename_stem

        # ___ Apply extraction patterns in priority order
        for pattern_name in self.config['artist_extraction']['priority_order']:
            if pattern_name == "artist_dash_title":
                if ' - ' in remaining:
                    parts = remaining.split(' - ', 1)
                    metadata['artist'] = parts[0].strip()
                    metadata['title'] = parts[1].strip() if len(parts) > 1 else remaining
                    break

            elif pattern_name == "title_parenthesis_artist":
                artist_match = re.search(r'\(([^)]+)\)\s*$', remaining)
                if artist_match:
                    metadata['artist'] = artist_match.group(1).strip()
                    metadata['title'] = remaining[:artist_match.start()].strip()
                    break

            elif pattern_name == "fullwidth_pipe_separator":
                if '|' in remaining:
                    parts = remaining.split('|', 1)
                    if len(parts) == 2:
                        metadata['title'] = parts[0].strip()
                        metadata['artist'] = parts[1].strip()
                        break

            elif pattern_name == "title_only":
                # ___ Just use the remaining text as title
                if metadata['artist'] == 'Unknown':
                    metadata['title'] = remaining.strip()

        return metadata

    def extract_features(self, file_info: Dict) -> Dict[str, Any]:
        """ Extract features for decision tree classification: """
        features = {
            'size_category': self.categorize_size(file_info['size']),
            'name_length': len(file_info['name']),
            'has_special_chars': not file_info['valid_filename'],
            'artist_present': file_info['artist'] != 'Unknown',
            'title_present': file_info['title'] != 'Unknown',
            'album_present': file_info['album'] != 'Unknown',
            'genre_present': file_info['genre'] != 'Unknown',
            'duration_category': self.categorize_duration(file_info.get('duration', 0)),
            'bitrate_category': self.categorize_bitrate(file_info.get('bitrate', 0)),
            'filename_format': self.detect_filename_format(file_info['name'], file_info['artist'], file_info['title']),
            'likely_live': self.detect_live_recording(file_info['title']),
            'likely_remix': self.detect_remix(file_info['title']),
            'likely_instrumental': self.detect_instrumental(file_info['title'], file_info['genre']),
        }

        return features

    def categorize_size(self, size_bytes: int) -> str:
        """ Categorize file size: """
        if size_bytes < 1_000_000:
            return 'tiny'
        elif size_bytes < 5_000_000:
            return 'small'
        elif size_bytes < 15_000_000:
            return 'medium'
        elif size_bytes < 30_000_000:
            return 'large'
        else:
            return 'huge'

    def categorize_duration(self, duration: int) -> str:
        """ Categorize track duration: """
        if duration == 0:
            return 'unknown'
        elif duration < 60:
            return 'very_short'
        elif duration < 180:
            return 'short'
        elif duration < 360:
            return 'medium'
        elif duration < 600:
            return 'long'
        else:
            return 'very_long'

    def categorize_bitrate(self, bitrate: int) -> str:
        """ Categorize audio bitrate: """
        if bitrate == 0:
            return 'unknown'
        elif bitrate < 128:
            return 'low'
        elif bitrate < 192:
            return 'medium'
        elif bitrate < 256:
            return 'high'
        else:
            return 'very_high'

    def detect_filename_format(self, filename: str, artist: str, title: str) -> str:
        """ Detect filename naming convention: """
        filename_lower = filename.lower()

        if ' - ' in filename:
            return 'artist_title_format'
        elif artist != 'Unknown' and artist.lower() in filename_lower:
            return 'contains_artist'
        elif title != 'Unknown' and title.lower() in filename_lower:
            return 'contains_title'
        elif re.match(r'^\d+[-_]', filename):
            return 'numbered_format'
        elif re.search(r'\([^)]+\)|\[[^\]]+\]', filename):
            return 'has_parentheses'
        else:
            return 'simple_format'

    def detect_live_recording(self, title: str) -> bool:
        """ Detect if track is likely a live recording: """
        live_indicators = ['live', 'concert', 'acoustic', 'unplugged', 'session']
        title_lower = title.lower()
        return any(indicator in title_lower for indicator in live_indicators)

    def detect_remix(self, title: str) -> bool:
        """ Detect if track is likely a remix: """
        remix_indicators = ['remix', 'mix', 'edit', 'version', 'rework']
        title_lower = title.lower()
        return any(indicator in title_lower for indicator in remix_indicators)

    def detect_instrumental(self, title: str, genre: str) -> bool:
        """ Detect if track is likely instrumental: """
        instrumental_indicators = ['instrumental', 'karaoke', 'backing track', 'beat']
        genre_lower = genre.lower()
        title_lower = title.lower()

        if any(indicator in title_lower for indicator in instrumental_indicators):
            return True
        if 'instrumental' in genre_lower or 'classical' in genre_lower:
            return True
        return False

    def get_artist_directory_char(self, artist: str) -> str:
        """ Get first character for artist directory organization:
            Returns: Single character (A-Z, 0-9, or '_' for special) """
        
        if not artist or artist == 'Unknown':
            return self.config['artist_extraction']['unknown_artist_directory']

        first_char = artist[0].upper()

        if first_char.isalpha():
            return first_char
        elif first_char.isdigit():
            return '0-9'
        else:
            return '_'

    def build_decision_tree(self) -> Dict:
        """ Build decision tree for organizing files: """
        
        decision_tree = {
            'name': 'MP3 Organizer Decision Tree',
            'rules': [
                {
                    'condition': lambda f: not f['valid_filename'],
                    'priority': 1,
                    'action': 'move_to_metadata',
                    'description': 'Move files with invalid characters to metadata'
                },
                {
                    'condition': lambda f: f['artist'] != 'Unknown' and f['valid_filename'],
                    'priority': 2,
                    'action': 'organize_by_artist',
                    'description': 'Organize by known artist'
                },
                {
                    'condition': lambda f: f['artist'] == 'Unknown' and f['valid_filename'],
                    'priority': 3,
                    'action': 'organize_unknown_artist',
                    'description': 'Organize to Unknown Artist directory'
                },
                {
                    'condition': lambda f: True,
                    'priority': 99,
                    'action': 'move_to_metadata',
                    'description': 'Move unrecognized files to metadata'
                }
            ]
        }

        self.decision_tree = decision_tree
        return decision_tree

    def apply_decision_tree(self, file_info: Dict) -> Dict:
        """ Apply decision tree to determine organization strategy: """
        if not self.decision_tree:
            self.build_decision_tree()

        best_action = None
        best_priority = float('inf')

        for rule in self.decision_tree['rules']:
            if rule['condition'](file_info):
                if rule['priority'] < best_priority:
                    best_priority = rule['priority']
                    best_action = rule

        return {
            'action': best_action['action'],
            'description': best_action['description'],
            'priority': best_action['priority'],
            'target_dir': self.generate_target_directory(file_info, best_action['action'])
        }

    def generate_target_directory(self, file_info: Dict, action: str) -> Path:
        """ Generate target directory path based on action: """
        if action == 'move_to_metadata':
            return self.metadata_dir

        if action == 'organize_by_artist':
            artist = file_info['artist']
            if self.config['output_directories']['organized_by_first_char']:
                first_char = self.get_artist_directory_char(artist)
                artist_clean = re.sub(r'[^\w\s-]', '', artist).strip()
                artist_clean = re.sub(r'\s+', '_', artist_clean)
                return self.organized_root / first_char / artist_clean
            else:
                artist_clean = re.sub(r'[^\w\s-]', '', artist).strip()
                artist_clean = re.sub(r'\s+', '_', artist_clean)
                return self.organized_root / artist_clean

        if action == 'organize_unknown_artist':
            unknown_dir = self.config['artist_extraction']['unknown_artist_directory']
            return self.organized_root / unknown_dir

        return self.metadata_dir

    def consolidate_json_files(self) -> Path:
        """ Consolidate all .json files into single metadata json artifact:
            Move original .jsons to metadata directory:"""
        
        if not self.json_files:
            print("JOB (INFO): No JSON files found to consolidate")
            return None

        print(f"JOB (CONSOLIDATE): Processing {len(self.json_files)} JSON files")

        # ___ Create directories
        self.metadata_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        consolidated_data = {}
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

        for json_file in self.json_files:
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    rel_path = json_file.relative_to(self.source_dir)
                    consolidated_data[str(rel_path)] = data

                # ___ Move original JSON to metadata directory
                dest_path = self.metadata_dir / json_file.name

                counter = 1
                while dest_path.exists():
                    stem = dest_path.stem
                    dest_path = self.metadata_dir / f"{stem}_{counter}.json"
                    counter += 1

                shutil.copy2(json_file, dest_path)
                print(f"JOB (MOVE): {json_file.name} -> metadata/")

            except Exception as e:
                print(f"JOB (ERROR): Failed to process {json_file.name}: {e}")

        # ___ Write consolidated JSON to log directory
        consolidated_file = self.log_dir / f"consolidated_metadata_{timestamp}.json"
        with open(consolidated_file, 'w', encoding='utf-8') as f:
            json.dump(consolidated_data, f, indent=4, ensure_ascii=False)

        print(f"JOB (COMPLETE): Consolidated JSON saved to {consolidated_file.name}")
        return consolidated_file

    def build_hash_registry(self):
        """ Build registry of existing organized files by hash:
            Enables duplicate detection across reruns: """
        
        if not self.config['duplicate_handling']['check_hash']:
            return

        print("JOB (HASH): Building hash registry of organized files...")

        # ___ Scan organized directories (skip metadata and log dirs)
        organized_files = []
        for pattern in ['*.mp3', '*.MP3', '*.Mp3']:
            organized_files.extend(self.organized_root.rglob(pattern))

        # ___ Filter out metadata and log directories
        organized_files = [
            f for f in organized_files
            if self.metadata_dir not in f.parents and self.log_dir not in f.parents
        ]

        for file_path in organized_files:
            try:
                file_hash = self.calculate_file_hash(file_path)
                self.hash_registry[file_hash].append(str(file_path))
            except Exception as e:
                print(f"JOB (WARNING): Failed to hash {file_path.name}: {e}")

        if self.hash_registry:
            total_organized = sum(len(paths) for paths in self.hash_registry.values())
            print(f"JOB (HASH): Found {total_organized} organized files ({len(self.hash_registry)} unique)")

    def check_duplicate(self, file_hash: str, file_path: Path) -> Optional[str]:
        """ Check if file with same hash already exists:
            Returns: Path of existing file if duplicate, None otherwise:"""
        
        if not self.config['duplicate_handling']['check_hash']:
            return None

        if file_hash in self.hash_registry:
            existing_files = self.hash_registry[file_hash]
            if existing_files:
                return existing_files[0]  # Return first matching file

        return None

    def generate_unique_filename(self, target_dir: Path, filename: str, file_hash: str) -> Path:
        """ Generate unique filename handling both name collisions and content duplicates: """
        new_path = target_dir / filename

        # ___ Check if file with same name exists
        if not new_path.exists():
            return new_path

        # ___ Name collision - check if content is identical
        try:
            existing_hash = self.calculate_file_hash(new_path)

            if existing_hash == file_hash:
                # ___ Identical content - this is a true duplicate
                return None  # Signal to skip
            else:
                # ___ Different content - add duplicate suffix
                stem = Path(filename).stem
                suffix = Path(filename).suffix
                rename_pattern = self.config['duplicate_handling']['rename_pattern']

                counter = 1
                while new_path.exists():
                    # ___ Replace {count} in pattern with actual counter
                    suffix_text = rename_pattern.replace('{count}', str(counter))
                    new_path = target_dir / f"{stem}{suffix_text}{suffix}"
                    counter += 1

                return new_path
        except Exception as e:
            # ___ Fallback to counter-based naming
            stem = Path(filename).stem
            suffix = Path(filename).suffix
            counter = 1
            while new_path.exists():
                new_path = target_dir / f"{stem}_{counter}{suffix}"
                counter += 1
            return new_path

    def organize_files(self, preview: bool = False) -> Dict[str, List]:
        """ Main organization method: """
        
        operation_start = time.time()
        if not self.files_dict:
            self.scan_directory()

        self.build_decision_tree()

        # ___ Build hash registry of existing organized files
        if not preview:
            self.build_hash_registry()

        # ___ Consolidate JSON files first
        consolidated_json = None
        if self.json_files:
            consolidated_json = self.consolidate_json_files()

        actions_summary = defaultdict(list)
        organized_files = []
        invalid_files = []
        unknown_artist_files = []

        print(f"\nJOB (ORGANIZE): Applying Decision Tree Logic to {len(self.files_dict)} files")

        for file_path, file_info in self.files_dict.items():
            try:
                action_plan = self.apply_decision_tree(file_info)
                target_dir = action_plan['target_dir']

                # ___ Use normalized filename for organization
                if file_info['valid_filename'] and file_info['name'] != file_info['normalized_name']:
                    filename = file_info['normalized_name']
                else:
                    filename = Path(file_path).name

                new_path = target_dir / filename

                action_record = {
                    'original_path': file_path,
                    'original_name': Path(file_path).name,
                    'normalized_name': file_info['normalized_name'],
                    'new_path': str(new_path),
                    'action': action_plan['action'],
                    'description': action_plan['description'],
                    'valid_filename': file_info['valid_filename'],
                    'artist': file_info['artist'],
                    'title': file_info['title']
                }

                actions_summary[action_plan['action']].append(action_record)

                if not preview:
                    target_dir.mkdir(parents=True, exist_ok=True)

                    # ___ Hash-based duplicate detection
                    file_hash = file_info['hash']

                    # ___ Check if identical file already exists
                    if self.config['duplicate_handling']['check_hash']:
                        existing_file = self.check_duplicate(file_hash, file_path)

                        if existing_file and self.config['duplicate_handling']['skip_identical_files']:
                            # ___ Skip identical file
                            self.skipped_count += 1
                            action_record['action'] = 'skipped_duplicate'
                            action_record['duplicate_of'] = existing_file
                            actions_summary['skipped_duplicates'].append(action_record)

                            if self.skipped_count % 10 == 0:
                                print(f"JOB (SKIP): Skipped {self.skipped_count} duplicate files")
                            continue

                    # ___ Generate unique filename (handles name collisions)
                    new_path = self.generate_unique_filename(target_dir, filename, file_hash)

                    if new_path is None:
                        # ___ File content is identical at destination
                        self.skipped_count += 1
                        action_record['action'] = 'skipped_duplicate'
                        action_record['duplicate_of'] = str(target_dir / filename)
                        actions_summary['skipped_duplicates'].append(action_record)
                        continue

                    # ___ Update action record with final path
                    action_record['new_path'] = str(new_path)
                    action_record['renamed'] = (new_path.name != filename)

                    # ___ Copy file then register hash
                    shutil.copy2(file_path, new_path)
                    self.hash_registry[file_hash].append(str(new_path))

                    if action_plan['action'] == 'move_to_metadata':
                        invalid_files.append(str(new_path))
                    elif action_plan['action'] == 'organize_unknown_artist':
                        unknown_artist_files.append(str(new_path))
                    else:
                        organized_files.append(str(new_path))

                    self.organized_count += 1

                    if self.organized_count % 10 == 0:
                        print(f"JOB (PROGRESS): Organized {self.organized_count} files")

            except Exception as e:
                print(f"JOB (ERROR): Organizing {Path(file_path).name}: {e}")
                actions_summary['errors'].append({
                    'file': file_path,
                    'error': str(e)
                })

        # ___ Move non-MP3 files to metadata
        non_mp3_moved = 0
        if not preview:
            non_mp3_moved = self.move_non_mp3_to_metadata()

        operation_time = time.time() - operation_start
        total_time = time.time() - self.start_time

        self.generate_reports(actions_summary, organized_files, invalid_files, unknown_artist_files, preview)
        self.write_log_file(actions_summary, organized_files, invalid_files, unknown_artist_files, non_mp3_moved, consolidated_json, operation_time, total_time, preview)
        return actions_summary

    def move_non_mp3_to_metadata(self) -> int:
        """ Move all non-MP3 files to metadata directory: """
        
        print("\nJOB (CLEANUP): Moving non-MP3 files to metadata")
        all_files = list(self.source_dir.rglob('*'))
        non_mp3_count = 0

        for file_path in all_files:
            if not file_path.is_file():
                continue

            if self.metadata_dir in file_path.parents or self.log_dir in file_path.parents:
                continue

            if file_path.suffix.lower() == '.mp3':
                continue

            try:
                dest_path = self.metadata_dir / file_path.name

                counter = 1
                while dest_path.exists():
                    stem = dest_path.stem
                    suffix = dest_path.suffix
                    dest_path = self.metadata_dir / f"{stem}_{counter}{suffix}"
                    counter += 1

                shutil.copy2(file_path, dest_path)
                non_mp3_count += 1

            except Exception as e:
                print(f"JOB (ERROR): Moving {file_path.name}: {e}")

        if non_mp3_count > 0:
            print(f"JOB (COMPLETE): Moved {non_mp3_count} non-MP3 files to metadata")
        return non_mp3_count

    def write_log_file(self, actions_summary: Dict, 
                       organized_files: List[str],
                       invalid_files: List[str], 
                       unknown_artist_files: List[str],
                       non_mp3_moved: int, 
                       consolidated_json: Path,
                       operation_time: float, 
                       total_time: float, 
                       preview: bool):
        
        """ Write comprehensive log file with operation details:"""
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        log_data = {
            'execution_summary': {
                'timestamp': timestamp,
                'mode': 'PREVIEW' if preview else 'EXECUTION',
                'source_directory': str(self.source_dir),
                'metadata_directory': str(self.metadata_dir),
                'log_directory': str(self.log_dir),
                'config_used': self.config
            },
            'timing': {
                'operation_duration_seconds': round(operation_time, 2),
                'total_duration_seconds': round(total_time, 2),
                'operation_duration_formatted': self.format_duration(operation_time),
                'total_duration_formatted': self.format_duration(total_time)
            },
            'file_statistics': {
                'total_mp3_files_processed': len(self.files_dict),
                'files_organized_by_artist': len(organized_files),
                'files_in_unknown_artist': len(unknown_artist_files),
                'files_moved_to_metadata': len(invalid_files),
                'files_skipped_duplicates': self.skipped_count,
                'non_mp3_files_moved': non_mp3_moved,
                'json_files_consolidated': len(self.json_files),
                'errors_encountered': len(actions_summary.get('errors', []))
            },
            'organization_breakdown': {
                action: len(files)
                for action, files in actions_summary.items()
                if action != 'errors'
            },
            'artist_distribution': self.get_artist_distribution(organized_files),
            'consolidated_json_file': str(consolidated_json) if consolidated_json else None,
            'errors': actions_summary.get('errors', [])
        }

        with open(self.log_file, 'w', encoding='utf-8') as f:
            json.dump(log_data, f, indent=4, ensure_ascii=False)

        print(f"\nJOB (LOG): See JOB logs: -->  {self.log_file}")
        print(f"JOB (TIMER): Operation completed in {self.format_duration(operation_time)}")
        print(f"JOB (TIMER): Total elapsed time: {self.format_duration(total_time)}")

    def format_duration(self, seconds: float) -> str:
        """ Format duration in human-readable format: """
        
        if seconds < 60:
            return f"{seconds:.2f}s"
        elif seconds < 3600:
            minutes = int(seconds // 60)
            secs = seconds % 60
            return f"{minutes}m {secs:.2f}s"
        else:
            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            secs = seconds % 60
            return f"{hours}h {minutes}m {secs:.2f}s"

    def get_artist_distribution(self, organized_files: List[str]) -> Dict[str, int]:
        """ Get distribution of files by artist directory: """
        
        distribution = defaultdict(int)
        for file_path in organized_files:
            path_obj = Path(file_path)
            if len(path_obj.parts) >= 2:
                artist_dir = path_obj.parts[-2]
                distribution[artist_dir] += 1

        return dict(sorted(distribution.items(), key=lambda x: x[1], reverse=True))

    def generate_reports(self, actions_summary: Dict, 
                         organized_files: List[str],
                         invalid_files: List[str], 
                         unknown_artist_files: List[str],
                         preview: bool = False):
        
        """ Generate organization reports in log directory: """
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # ___ Summary report
        summary_file = self.log_dir / f"organization_summary_{timestamp}.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump({
                'timestamp': timestamp,
                'source_directory': str(self.source_dir),
                'total_files': len(self.files_dict),
                'organized_files': len(organized_files),
                'unknown_artist_files': len(unknown_artist_files),
                'invalid_files': len(invalid_files),
                'preview_mode': preview,
                'actions_summary': {k: len(v) for k, v in actions_summary.items()},
                'metadata_directory': str(self.metadata_dir),
                'log_directory': str(self.log_dir)
            }, f, indent=4, ensure_ascii=False)

        # ___ Detailed actions report
        actions_file = self.log_dir / f"organization_details_{timestamp}.json"
        with open(actions_file, 'w', encoding='utf-8') as f:
            json.dump(actions_summary, f, indent=4, ensure_ascii=False)

        print("\nJOB (REPORTS): Generated reports")
        print(f"   Summary: {summary_file.name}")
        print(f"   Details: {actions_file.name}")

        print("\nJOB (STATS): Organization Statistics")
        print(f"   Total files processed: {len(self.files_dict)}")
        print(f"   Files organized by artist: {len(organized_files)}")
        print(f"   Files in Unknown_Artist: {len(unknown_artist_files)}")
        print(f"   Invalid files moved to metadata: {len(invalid_files)}")
        print(f"   Duplicate files skipped: {self.skipped_count}")

        if actions_summary:
            print("\n   Organization by action type:")
            for action_type, files in actions_summary.items():
                if action_type != 'errors':
                    print(f"      {action_type}: {len(files)} files")

            if 'errors' in actions_summary:
                print(f"\n   Errors: {len(actions_summary['errors'])} files failed")

    def export_file_dictionary(self, output_file: str = "mp3_dictionary.json"):
        """Export the file dictionary to .json with indent=4: """

        output_path = self.log_dir / output_file
        self.log_dir.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.files_dict, f, indent=4, ensure_ascii=False)
        print(f"JOB (EXPORT): File dictionary exported to {output_path}")
        return output_path

    def import_file_dictionary(self, input_file: str) -> Dict:
        """Import file dictionary from .json: """

        input_path = Path(input_file)
        with open(input_path, 'r', encoding='utf-8') as f:
            self.files_dict = json.load(f)
        print(f"JOB (IMPORT): File dictionary imported from {input_path}")
        return self.files_dict


def main():
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    parser = argparse.ArgumentParser(
        description='Organize MP3 files by artist with metadata management', 
        formatter_class=argparse.RawDescriptionHelpFormatter, 
        epilog="""
Examples:
  %(prog)s                                  # Scan current directory
  %(prog)s --dir /path/to/music             # Scan specific directory
  %(prog)s --preview                        # Preview organization
  %(prog)s --config youtube_mp3_config.json # Use custom config
  %(prog)s --create-config                  # Create default config file
  %(prog)s --export my_collection.json      # Export file dictionary
  %(prog)s --import my_collection.json      # Import file dictionary
        """)
    
    parser.add_argument('--dir', default='.', help='Directory to scan (default: current directory)')
    parser.add_argument('--preview', action='store_true', help='Preview changes without organizing')
    parser.add_argument('--config', metavar='FILE', help='Configuration file path')
    parser.add_argument('--create-config', action='store_true', help='Create default configuration file and exit')
    parser.add_argument('--export', metavar='FILE', help='Export file dictionary to JSON')
    parser.add_argument('--import', metavar='FILE', dest='import_file', help='Import file dictionary from JSON')
    parser.add_argument('--log', default='classifier_log.json', help='Log file name')
    args = parser.parse_args()

    # ___ Create default config if requested
    if args.create_config:
        classifier = MP3Classifier(args.dir)
        classifier.save_default_config()
        return

    # ___ Initialize classifier
    classifier = MP3Classifier(args.dir, args.log, args.config)

    # ___ Import dictionary if specified
    if args.import_file:
        classifier.import_file_dictionary(args.import_file)
    else:
        classifier.scan_directory()

    # ___ Export dictionary if specified
    if args.export:
        classifier.export_file_dictionary(args.export)

    # ___ Organize files
    print("\n" + "=" * 60)
    if args.preview:
        print("JOB (PREVIEW): Preview mode - no files will be moved/copied")
    else:
        print("JOB (START): Organizing files")
    print("=" * 60)

    classifier.organize_files(preview=args.preview)

    if args.preview:
        print("\nJOB (INFO): Preview complete. Run without --preview to organize files.")


if __name__ == "__main__":
    main()

# _____________________ FIXES APPLIED _______________________________________________________________
#   1. CLI args: Changed positional 'dir' to optional '--dir' with default='.'
#   2. CLI args: Removed unreachable 'if not args.dir' check
#   3. CLI args: Fixed all 'args.directory' references to 'args.dir'
#   4. Duplicate handling: Added skipped duplicate to actions_summary when new_path is None
#   5. Hash registry: Only appended after successful shutil.copy2()
#   6. Removed commented DEBUG block in validate_filename()
#   7. Updated CLI examples in epilog
# ___________________________________________________________________________________________________

# _____________________ CLI USAGE ___________________________________________________________________
# python mp3_classifier_fixed.py                                    # Scan current directory
# python mp3_classifier_fixed.py --dir /path/to/music               # Scan specific directory
# python mp3_classifier_fixed.py --preview                          # Preview mode
# python mp3_classifier_fixed.py --config youtube_mp3_config.json   # Use custom config
# python mp3_classifier_fixed.py --create-config                    # Create config template
# python mp3_classifier_fixed.py --export my_collection.json        # Export file dictionary
# python mp3_classifier_fixed.py --import my_collection.json        # Import file dictionary
# ___________________________________________________________________________________________________