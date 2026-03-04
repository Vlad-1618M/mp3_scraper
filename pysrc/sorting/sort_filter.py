#!/usr/bin/env python3
"""
File-to-Directory Matcher with Hybrid Token Algorithm
VERSION: 2.0 (Unicode-aware, smart confidence scoring)

Matches orphaned files in Unknown_Artist/ to existing directories
using normalized token-based prefix matching.

Usage:
  python3 file_matcher.py --preview
  python3 file_matcher.py --execute
  python3 file_matcher.py --library /path/to/library --preview
"""

VERSION = "2.0"

import re
import sys
import json
import shutil
import argparse
from pathlib import Path
from datetime import datetime
from collections import defaultdict
from typing import Dict, List, Tuple, Optional

CACHE_FILENAME = ".sort_filter_dir_index.json"
CACHE_MAX_AGE_HOURS = 24

# __ Bootstrap: ensure repo root on path for pysrc imports
_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from pysrc.constants import CONFIDENCE_HIGH, CONFIDENCE_MEDIUM, CONFIDENCE_LOW

try:
    from tqdm import tqdm
except ImportError:

    class tqdm:
        def __init__(self, iterable, desc="", unit=""):
            self.iterable = iterable
            self.desc = desc
            self.unit = unit

        def __iter__(self):
            return iter(self.iterable)

        @staticmethod
        def write(s):
            print(s)


class FileMatcher:
    """
    Matches files to directories using hybrid token-based algorithm
    """

    def __init__(self, library_root: Path, source_dirs: List[str] = None):
        self.library_root = Path(library_root).resolve()

        # If no source directories specified, use Unknown_Artist as default
        if source_dirs is None:
            self.source_dirs = [self.library_root / "Unknown_Artist"]
        else:
            # Use all specified directories
            self.source_dirs = [self.library_root / d for d in source_dirs]

        # Results storage
        self.dir_index = {}  # normalized_name -> Path
        self.matches = {
            'high_confidence': [],  # 90%+ match
            'medium_confidence': [],  # 70-90% match
            'low_confidence': [],  # 50-70% match
            'no_match': []  # <50% match
        }

        # Statistics
        self.stats = {
            'total_files': 0,
            'total_directories': 0,
            'total_source_dirs': 0,
            'high': 0,
            'medium': 0,
            'low': 0,
            'no_match': 0
        }

    def normalize_name(self, name: str) -> str:
        """
        Normalize directory/filename for comparison while PRESERVING Unicode

        Examples:
        - "Linkin_Park" --> "linkin_park"
        - "НА_БАЗЕ" --> "на_базе" (preserves Cyrillic)
        - "中島美嘉" --> "中島美嘉" (preserves CJK)
        - "Pink Floyd" --> "pink_floyd"
        - "AC/DC" --> "ac_dc"
        """
        # Lowercase (works for all Unicode)
        normalized = name.lower()

        # Replace common separators with underscore
        normalized = re.sub(r'[\s\-/]+', '_', normalized)

        # Remove ONLY truly problematic characters (not alphanumeric/underscore)
        # Keep ALL Unicode letters and numbers (including Cyrillic, CJK, Arabic, etc.)
        normalized = re.sub(r'[^\w_]', '', normalized, flags=re.UNICODE)

        # Collapse multiple underscores
        normalized = re.sub(r'_+', '_', normalized)

        # Strip leading/trailing underscores
        normalized = normalized.strip('_')

        return normalized

    def extract_tokens(self, filename: str, max_tokens: int = 3) -> List[str]:
        """
        Extract first N tokens from filename

        Handles:
        - Special characters: Ppr:kut --> pprkut
        - Parentheses: (Official_Video) --> removed
        - Brackets: [4K] --> removed
        - Multiple delimiters: _-_ --> single underscore

        Examples:
        - "Linkin_Park_-_Numb.mp3" --> ["linkin", "park", "numb"]
        - "Pink Floyd - Comfortably Numb.mp3" --> ["pink", "floyd", "comfortably"]
        - "311_All_Mixed_Up_(Official).mp3" --> ["311", "all", "mixed"]
        - "Ppr:kut (Cheapshot and Jubacca).mp3" --> ["pprkut", "cheapshot", "and"]
        """
        # Remove extension
        stem = filename.rsplit('.', 1)[0]

        # Remove content in brackets/parentheses (often video IDs, tags)
        stem = re.sub(r'\[.*?\]', '', stem)  # Remove [...]
        stem = re.sub(r'\(.*?\)', '', stem)  # Remove (...)

        # Replace colons with nothing (Ppr:kut --> Pprkut)
        stem = stem.replace(':', '')

        # Normalize
        normalized = self.normalize_name(stem)

        # Split by underscores
        all_tokens = [t for t in normalized.split('_') if t]

        # Remove common noise tokens
        noise_tokens = {'official', 'video', 'hd', 'audio', 'music', 'feat', 'ft',
                        'remaster', 'remastered', 'demo', 'lyric', 'visualizer',
                        'instrumental', 'upgrade', '4k', '1080p', 'edit'}

        meaningful_tokens = []
        for token in all_tokens:
            if token.lower() not in noise_tokens:
                meaningful_tokens.append(token)

            # Stop once we have enough tokens
            if len(meaningful_tokens) >= max_tokens:
                break

        # Return first N meaningful tokens
        return meaningful_tokens[:max_tokens]

    def calculate_confidence(self, matched_tokens: int, total_tokens: int) -> float:
        """
        Score confidence based on token overlap

        Examples:
        - 2 matched / 2 total --> 100% (HIGH)
        - 2 matched / 3 total --> 67% (MEDIUM)
        - 1 matched / 4 total --> 25% (LOW)
        """
        if total_tokens == 0:
            return 0.0
        return (matched_tokens / total_tokens) * 100

    def get_confidence_bucket(self, confidence: float) -> str:
        """
        Categorize confidence score into buckets

        Adjusted thresholds:
        - HIGH: 80%+ (2-token matches, exact 1-token matches)
        - MEDIUM: 70-80% (1-token matches with multiple tokens)
        - LOW: 50-70% (weak matches)
        """
        if confidence >= CONFIDENCE_HIGH:
            return 'high_confidence'
        elif confidence >= CONFIDENCE_MEDIUM:
            return 'medium_confidence'
        elif confidence >= CONFIDENCE_LOW:
            return 'low_confidence'
        else:
            return 'no_match'

    def _get_cache_path(self) -> Path:
        """Path to cache file in library root."""
        return self.library_root / CACHE_FILENAME

    def _load_index_cache(self) -> bool:
        """Load dir_index from cache if valid. Returns True if loaded."""
        cache_path = self._get_cache_path()
        if not cache_path.exists():
            return False
        try:
            with open(cache_path, encoding='utf-8') as f:
                data = json.load(f)
            if data.get('library_root') != str(self.library_root):
                return False
            source_key = tuple(sorted(str(d) for d in self.source_dirs))
            if data.get('source_dirs') != list(source_key):
                return False
            cached_at = datetime.fromisoformat(data['timestamp'])
            age_hours = (datetime.now() - cached_at).total_seconds() / 3600
            if age_hours > CACHE_MAX_AGE_HOURS:
                return False
            self.dir_index = {k: Path(v) for k, v in data['dir_index'].items()}
            self.stats['total_directories'] = len(self.dir_index)
            print(f"Loaded directory index from cache ({len(self.dir_index)} dirs)")
            return True
        except (json.JSONDecodeError, KeyError, OSError):
            return False

    def _save_index_cache(self) -> None:
        """Save dir_index to cache."""
        cache_path = self._get_cache_path()
        try:
            data = {
                'library_root': str(self.library_root),
                'source_dirs': sorted(str(d) for d in self.source_dirs),
                'timestamp': datetime.now().isoformat(),
                'dir_index': {k: str(v) for k, v in self.dir_index.items()},
            }
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
        except OSError:
            pass

    def build_directory_index(self, use_cache: bool = True):
        """
        Build index of existing directories (potential targets for file moves)
        Uses cache when valid to speed up repeated runs.

        Strategy:
        - If source_dirs specified: Index all OTHER directories as targets
        - If no source_dirs: Scan entire library, identify directories with files

        Returns: Dict[normalized_name, directory_path]
        """
        if use_cache and self._load_index_cache():
            return self.dir_index

        print("Building directory index...")

        # Directories to exclude from target index
        excluded = {'__coroutine_metadata', '__process_logged_data',
                    'metadata', 'logged_data', '.git', '.DS_Store'}

        # Get normalized names of source directories
        source_normalized = {self.normalize_name(d.name) for d in self.source_dirs if d.exists()}

        # Scan library for potential target directories
        for item in self.library_root.iterdir():
            if not item.is_dir():
                continue

            if item.name in excluded:
                continue

            # Skip source directories (can't be targets)
            if item in self.source_dirs:
                continue

            # Normalize directory name for index
            normalized = self.normalize_name(item.name)

            # Skip if already in source list
            if normalized in source_normalized:
                continue

            self.dir_index[normalized] = item
            self.stats['total_directories'] += 1

        self._save_index_cache()
        print(f"\tIndexed {len(self.dir_index)} target directories")
        return self.dir_index

    def suggest_directory_name(self, file_path: Path) -> str:
        """
        Suggest a directory name based on filename

        Strategy:
        1. Extract meaningful tokens (skip noise like "long_prefix", numbers)
        2. Preserve original Unicode characters (Cyrillic, CJK, etc.)
        3. Use first 1-2 meaningful tokens

        Examples:
        - "НА_БАЗЕ_Максим_Ильяхов.mp3" --> "На_Базе"
        - "Linkin_Park_-_Numb.mp3" --> "Linkin_Park"
        - "311_All_Mixed_Up.mp3" --> "311"
        - "long_prefix_6_История_конфликта.mp3" --> "История"
        """
        # Get filename without extension
        stem = file_path.stem

        # Remove common prefixes that aren't meaningful
        noise_prefixes = ['long_prefix', 'short_prefix', '___']
        for prefix in noise_prefixes:
            if stem.lower().startswith(prefix):
                # Remove prefix and any following numbers/underscores
                stem = re.sub(rf'^{prefix}_*\d*_*', '', stem, flags=re.IGNORECASE)

        # Extract tokens
        tokens = self.extract_tokens(stem, max_tokens=3)

        if not tokens:
            return "Unknown_Artist"

        # Filter out pure numeric tokens at the start (unless it's the only token)
        meaningful_tokens = []
        for i, token in enumerate(tokens[:3]):
            # Keep if: not pure number, OR it's a short number (like "311"), OR it's the only token
            if not token.isdigit() or len(token) <= 3 or len(tokens) == 1:
                meaningful_tokens.append(token)
            # Stop after getting 2 meaningful tokens
            if len(meaningful_tokens) >= 2:
                break

        if not meaningful_tokens:
            # Fallback to first token if all were filtered
            meaningful_tokens = tokens[:1]

        # Join tokens
        suggested = '_'.join(meaningful_tokens)

        # Convert to title case (capitalizes first letter of each word)
        # This works for Unicode too: "на_базе" --> "На_Базе"
        suggested = '_'.join(word.capitalize() for word in suggested.split('_'))

        return suggested

    def match_file_to_directory(self, file_path: Path) -> Optional[Dict]:
        """
        Match a single file to a directory using token-based algorithm

        Strategy:
        1. Try exact prefix match (greedy longest first)
        2. If found, calculate confidence based on:
           - Match length (more tokens = higher confidence)
           - Whether it's an exact artist match (2 tokens) vs partial (1 token)

        Returns: Match dict or None
        """
        # Extract tokens from filename
        tokens = self.extract_tokens(file_path.name)

        if not tokens:
            return None

        # Try matching with decreasing token counts (greedy longest match)
        for n in range(min(len(tokens), 3), 0, -1):  # Try up to 3 tokens
            # Build prefix from first N tokens
            prefix = '_'.join(tokens[:n])

            # Check if prefix exists in directory index
            if prefix in self.dir_index:
                # Calculate confidence based on match quality
                if n >= 2:
                    # 2+ token match = HIGH confidence (artist name match)
                    confidence = 95.0
                elif n == 1 and len(tokens) == 1:
                    # Single token file, single token match = HIGH confidence
                    # Example: "311.mp3" --> 311/
                    confidence = 100.0
                elif n == 1 and len(tokens) >= 3:
                    # Single token match with many tokens = MEDIUM confidence
                    # Example: "Deftones_Long_Title_Here.mp3" --> Deftones/
                    confidence = 75.0
                else:
                    # Single token match = MEDIUM confidence
                    confidence = 80.0

                return {
                    'file': file_path,
                    'target_dir': self.dir_index[prefix],
                    'confidence': confidence,
                    'matched_prefix': prefix,
                    'matched_tokens': n,
                    'total_tokens': len(tokens),
                    'tokens': tokens
                }

        return None

    def scan_and_match(self):
        """
        Scan source directories and match files to target directories
        """
        print(f"\n{'=' * 60}")
        print(f"\tFILE MATCHER v{VERSION} - Smart Confidence Scoring:\n")
        print(f"{'=' * 60}")
        print(f"\nScanning library: {self.library_root}")

        # Validate source directories exist
        valid_sources = []
        for source_dir in self.source_dirs:
            if source_dir.exists():
                valid_sources.append(source_dir)
                print(f"Source: -> {source_dir.name}/\n")
            else:
                print(f"\tWARNING: Source not found: {source_dir.name}/")

        if not valid_sources:
            # No explicit sources - scan entire library for files in directories
            print("\n  No source directories specified - scanning entire library...")
            valid_sources = self.find_directories_with_files()

            if not valid_sources:
                print("ERROR: No directories with MP3 files found in library")
                sys.exit(1)

        self.source_dirs = valid_sources
        self.stats['total_source_dirs'] = len(valid_sources)

        # Build directory index (potential targets)
        self.build_directory_index()

        # Collect all MP3 files from source directories
        all_files = []
        for source_dir in self.source_dirs:
            mp3_files = list(source_dir.glob('*.mp3'))
            all_files.extend(mp3_files)
            print(f"\tFound {len(mp3_files)} files in {source_dir.name}/")

        self.stats['total_files'] = len(all_files)

        if not all_files:
            print("  No MP3 files found in source directories")
            return

        print(f"\nTotal files to process: {len(all_files)}")

        # Match each file with progress bar
        for file_path in tqdm(all_files, desc="Matching files", unit="file"):
            # Attempt match
            match = self.match_file_to_directory(file_path)

            if match:
                bucket = self.get_confidence_bucket(match['confidence'])
                self.matches[bucket].append(match)
                self.stats[bucket.replace('_confidence', '')] += 1
            else:
                # No match - suggest directory name from first 1-2 tokens
                suggested_dir = self.suggest_directory_name(file_path)

                self.matches['no_match'].append({
                    'file': file_path,
                    'target_dir': None,
                    'confidence': 0.0,
                    'matched_prefix': None,
                    'reason': 'No matching directory found',
                    'suggested_dir': suggested_dir
                })
                self.stats['no_match'] += 1

    def find_directories_with_files(self) -> List[Path]:
        """
        Find all directories in library that contain MP3 files
        Used when no source directories specified
        """
        excluded = {'__coroutine_metadata', '__process_logged_data',
                    'metadata', 'logged_data', '.git'}

        dirs_with_files = []

        for item in self.library_root.iterdir():
            if not item.is_dir():
                continue

            if item.name in excluded:
                continue

            # Check if directory has MP3 files
            mp3_files = list(item.glob('*.mp3'))
            if mp3_files:
                dirs_with_files.append(item)
                print(f"\t  Found: {item.name}/ ({len(mp3_files)} files)")

        return dirs_with_files

    def display_preview(self, limit_per_category: int = 5):
        """
        Display preview of matches grouped by confidence
        """
        print("\n" + "=" * 60)
        print("\t\t=== Match Results ===")
        print("=" * 60)

        for category in ['high_confidence', 'medium_confidence', 'low_confidence', 'no_match']:
            matches = self.matches[category]
            count = len(matches)

            if count == 0:
                continue

            # Category header
            if category == 'high_confidence':
                print(f"\n -HIGH CONFIDENCE (80%+): {count} files")
            elif category == 'medium_confidence':
                print(f"\n -MEDIUM CONFIDENCE (70-80%): {count} files")
            elif category == 'low_confidence':
                print(f"\n -LOW CONFIDENCE (50-70%): {count} files")
            else:
                print(f"\n -NO MATCH: {count} files")

            # Show samples
            for i, match in enumerate(matches[:limit_per_category]):
                file_name = match['file'].name

                if match['target_dir']:
                    target = match['target_dir'].name
                    confidence = match['confidence']
                    tokens = match.get('tokens', [])
                    matched = match.get('matched_tokens', 0)

                    # print(f"\t{file_name}")
                    # print(f"\t  --> {target}/ ({confidence:.0f}% match: {tokens[:matched]})")
                    print(f"\t{file_name:<87} -> {confidence:.0f}% match: {tokens[:matched]!s:>27} | Dir Name: -> {target}\ ")
                else:
                    # No match - show suggested directory
                    suggested = match.get('suggested_dir', 'Unknown')
                    proposed_name = f"| Proposed Directory Name: [ {suggested:<20} ]"
                    print(f"{file_name:>91}\t<- Dir Not Found: {proposed_name:<55}")

            if count > limit_per_category:
                print(f"\n\t... and there are [ {count - limit_per_category} ] more")

        # Statistics
        print("\n" + "=" * 60)
        print("\t\t=== Statistics ===")
        print("=" * 60)
        print(f"\tTotal files: {self.stats['total_files']!s:>13}")
        print(f"\tHigh confidence: {self.stats['high']!s:>9} ({self.stats['high'] / max(self.stats['total_files'], 1) * 100:.0f}%)")
        print(f"\tMedium confidence: {self.stats['medium']!s:>7} ({self.stats['medium'] / max(self.stats['total_files'], 1) * 100:.0f}%)")
        print(f"\tLow confidence: {self.stats['low']!s:>11} ({self.stats['low'] / max(self.stats['total_files'], 1) * 100:.0f}%)")
        print(f"\tNo match: {self.stats['no_match']!s:>16} ({self.stats['no_match'] / max(self.stats['total_files'], 1) * 100:.0f}%)")

    def get_user_selection(self) -> str:
        """
        Interactive selection of which files to move
        """
        print("\n" + "=" * 60)
        print("\t\t=== Selection Options ===")
        print("=" * 60)
        print("\tall         - Move all HIGH confidence matches")
        print("\thigh        - Move only HIGH confidence")
        print("\tmedium      - Include MEDIUM confidence (HIGH + MEDIUM)")
        print("\tlow         - Include LOW confidence (HIGH + MEDIUM + LOW)")
        print("\tselective   - Choose specific matches")
        print("\tcreate-dirs - Create directories for unmatched files")
        print("\tabort       - Cancel operation")
        print()

        while True:
            choice = input("Your choice: ").strip().lower()

            if choice in ['all', 'high', 'medium', 'low', 'selective', 'create-dirs', 'abort']:
                return choice

            print("Invalid choice. Please enter: all, high, medium, low, selective, create-dirs, or abort")

    def get_files_to_move(self, selection: str) -> List[Dict]:
        """
        Get list of files to move based on user selection
        """
        if selection == 'abort':
            return []

        if selection == 'all':
            # Move ALL matches (high + medium + low)
            return (self.matches['high_confidence'] +
                   self.matches['medium_confidence'] +
                   self.matches['low_confidence'])

        if selection == 'high':
            return self.matches['high_confidence']

        if selection == 'medium':
            return self.matches['high_confidence'] + self.matches['medium_confidence']

        if selection == 'low':
            return (self.matches['high_confidence'] +
                    self.matches['medium_confidence'] +
                    self.matches['low_confidence'])

        if selection == 'selective':
            return self.interactive_selection()

        if selection == 'create-dirs':
            return self.create_directories_for_unmatched()

        return []

    def create_directories_for_unmatched(self) -> List[Dict]:
        """
        Create directories for unmatched files based on suggestions
        """
        print("\n" + "=" * 60)
        print("\t\t=== Create Directories for Unmatched Files ===")
        print("=" * 60)

        no_match_files = self.matches['no_match']

        if not no_match_files:
            print("No unmatched files to process.")
            return []

        # Group files by suggested directory
        suggestions = defaultdict(list)
        for match in no_match_files:
            suggested = match.get('suggested_dir', 'Unknown_Artist')
            suggestions[suggested].append(match)

        print(f"\nFound {len(no_match_files)} unmatched files")
        print(f"Proposing {len(suggestions)} new directories:\n")

        # Display suggestions
        for i, (dir_name, files) in enumerate(sorted(suggestions.items()), 1):
            print(f"[{i}] {dir_name}/ ({len(files)} files)")
            for match in files[:3]:
                print(f"\t    {match['file'].name}")
            if len(files) > 3:
                print(f"\t    ... and {len(files) - 3} more")

        print("\nCreate directories and move files?")
        print("\tall    - Create all suggested directories")
        print("\tselect - Choose specific directories")
        print("\tcancel - Return to main menu")
        print()

        choice = input("Your choice: ").strip().lower()

        if choice == 'cancel':
            return []

        if choice == 'all':
            selected_dirs = list(suggestions.keys())
        elif choice == 'select':
            indices_str = input("Enter directory numbers (e.g., 1,3,5-7): ").strip()
            try:
                indices = self.parse_selection(indices_str, len(suggestions))
                dir_list = sorted(suggestions.keys())
                selected_dirs = [dir_list[i-1] for i in indices]
            except ValueError as e:
                print(f"Error: {e}")
                return []
        else:
            print("Invalid choice.")
            return []

        # Build list of files to move with new target directories
        files_to_move = []
        for dir_name in selected_dirs:
            # Create directory path
            target_dir = self.library_root / dir_name

            # Add files for this directory
            for match in suggestions[dir_name]:
                files_to_move.append({
                    'file': match['file'],
                    'target_dir': target_dir,
                    'confidence': 100.0,  # User-confirmed
                    'matched_prefix': dir_name.lower(),
                    'create_dir': True  # Flag to create directory
                })

        return files_to_move

    def interactive_selection(self) -> List[Dict]:
        """
        Allow user to select specific files to move
        """
        print("\n" + "=" * 60)
        print("\t\t=== Selective Mode ===")
        print("=" * 60)

        # Combine all matches with indices
        all_matches = []
        for category in ['high_confidence', 'medium_confidence', 'low_confidence']:
            all_matches.extend(self.matches[category])

        if not all_matches:
            print("No matches available for selection.")
            return []

        # Display with indices
        print(f"\nShowing {len(all_matches)} matches...\n")
        for i, match in enumerate(all_matches, 1):
            file_name = match['file'].name
            target = match['target_dir'].name
            confidence = match['confidence']

            conf_symbol = "✓" if confidence >= 90 else "⚠" if confidence >= 70 else "⚡"
            print(f"[{i:3d}] {conf_symbol} {file_name:>30} -> {target}/ ({confidence:.0f}%)")

        print("\nSelection format:")
        print("  Single: 5")
        print("  Range: 1-50")
        print("  Multiple: 1,5,10-20,30")
        print("  All: all")
        print()

        while True:
            selection = input("Select files (or 'cancel'): ").strip().lower()

            if selection == 'cancel':
                return []

            if selection == 'all':
                return all_matches

            try:
                indices = self.parse_selection(selection, len(all_matches))
                selected = [all_matches[i - 1] for i in indices]

                print(f"\nSelected {len(selected)} files.")
                return selected

            except ValueError as e:
                print(f"Error: {e}")
                print("Try again or enter 'cancel'")

    def parse_selection(self, selection: str, max_index: int) -> List[int]:
        """
        Parse selection string into list of indices

        Examples:
        - "5" --> [5]
        - "1-5" --> [1, 2, 3, 4, 5]
        - "1,3,5-7" --> [1, 3, 5, 6, 7]
        """
        indices = set()

        parts = selection.split(',')
        for part in parts:
            part = part.strip()

            if '-' in part:
                # Range
                start, end = part.split('-', 1)
                start = int(start)
                end = int(end)

                if start < 1 or end > max_index or start > end:
                    raise ValueError(f"Invalid range: {part} (valid: 1-{max_index})")

                indices.update(range(start, end + 1))
            else:
                # Single number
                num = int(part)

                if num < 1 or num > max_index:
                    raise ValueError(f"Invalid index: {num} (valid: 1-{max_index})")

                indices.add(num)

        return sorted(indices)

    def move_files(self, files_to_move: List[Dict], dry_run: bool = False):
        """
        Move files to their target directories
        """
        if not files_to_move:
            print("\nNo files selected for moving.")
            return

        print("\n" + "=" * 60)
        if dry_run:
            print("\t\t=== DRY RUN - No files will be moved ===")
        else:
            print("\t\t=== Moving Files ===")
        print("=" * 60)

        success = 0
        failed = 0
        errors = []

        for match in tqdm(files_to_move, desc="Moving files", unit="file"):
            file_path = match['file']
            target_dir = match['target_dir']
            create_dir = match.get('create_dir', False)

            target_path = target_dir / file_path.name

            # Create directory if needed
            if create_dir and not dry_run:
                try:
                    target_dir.mkdir(parents=True, exist_ok=True)
                    tqdm.write(f"\tCreated directory: {target_dir.name}/")
                except Exception as e:
                    tqdm.write(f"✗ FAILED to create directory: {target_dir.name}/")
                    tqdm.write(f"  Reason: {e}")
                    failed += 1
                    errors.append({
                        'file': str(file_path),
                        'error': f'Failed to create directory: {e}',
                        'target': str(target_path)
                    })
                    continue

            # Check if target exists
            if target_path.exists():
                tqdm.write(f"✗ FAILED: {file_path.name}")
                tqdm.write(f"  Reason: Target already exists in {target_dir.name}/")
                failed += 1
                errors.append({
                    'file': str(file_path),
                    'error': 'Target exists',
                    'target': str(target_path)
                })
                continue

            if not dry_run:
                try:
                    shutil.move(str(file_path), str(target_path))
                    tqdm.write(f"✓ {file_path.name:>110} -> {target_dir.name}/")
                    success += 1
                except Exception as e:
                    tqdm.write(f"✗ FAILED: {file_path.name}")
                    tqdm.write(f"  Reason: {e}")
                    failed += 1
                    errors.append({
                        'file': str(file_path),
                        'error': str(e),
                        'target': str(target_path)
                    })
            else:
                if create_dir:
                    tqdm.write(f"✓ [DRY RUN] Would create: {target_dir.name}/")
                tqdm.write(f"✓ [DRY RUN] {file_path.name:<110} ->\t{target_dir.name}/")
                success += 1

        # Summary
        print("\n" + "=" * 60)
        print("\t\t=== Summary ===")
        print("=" * 60)
        print(f"\tSuccess: {success}")
        print(f"\tFailed: {failed}")
        print(f"\tTotal: {len(files_to_move)}")

        if errors:
            print("\n  Failed files (review needed):")
            for error in errors:
                print(f"\t  {Path(error['file']).name} - {error['error']}")

        # Save log
        if not dry_run:
            log_data = {
                'timestamp': datetime.now().isoformat(),
                'library_root': str(self.library_root),
                'source_dirs': [str(d) for d in self.source_dirs],
                'files_moved': success,
                'files_failed': failed,
                'errors': errors,
                'statistics': self.stats
            }

            log_file = self.library_root / f"file_matcher_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(log_data, f, indent=4, ensure_ascii=False)

            print(f"\n  Log saved to: {log_file.name}")


def find_library_root(start_path: Path = None) -> Optional[Path]:
    """
    Find library root by searching for characteristic directories

    Search order:
    1. Current directory
    2. Parent directories (up to 5 levels)
    3. Common locations
    """
    if start_path is None:
        start_path = Path.cwd()

    # Characteristic directories that indicate library root
    markers = ['Unknown_Artist', '__coroutine_metadata', 'youtube_processed_mop3_library']

    # Search current and parent directories
    current = start_path.resolve()
    for _ in range(5):
        # Check if current directory contains markers
        for marker in markers:
            if (current / marker).exists():
                # If marker is a subdirectory, return parent
                if marker == 'youtube_processed_mop3_library':
                    return current / marker
                else:
                    return current

        # Move up one level
        parent = current.parent
        if parent == current:
            break  # Reached root
        current = parent

    return None


def main():
    print(f"=== File-to-Directory Matcher v{VERSION} ===\n")

    parser = argparse.ArgumentParser(
        description='Match files in directories to other directories based on filename patterns',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Default: Match files in Unknown_Artist/ to other directories
  %(prog)s --preview
  %(prog)s --execute

  # Work with any library structure (auto-scans all directories)
  %(prog)s --library /path/to/Music --preview

  # Specify source directory explicitly
  %(prog)s --library /path/to/Music --source "Unsorted" --preview

  # Multiple source directories
  %(prog)s --library /path/to/Music --source "Unsorted" --source "ToSort" --preview
        """
    )

    parser.add_argument('--library', metavar='PATH', help='Path to music library root (auto-detects if not specified)')
    parser.add_argument('--source', metavar='NAME', action='append', dest='sources', help='Source directory name(s) with files to match (default: Unknown_Artist)')
    parser.add_argument('--preview', action='store_true', help='Preview matches without moving files')
    parser.add_argument('--execute', action='store_true', help='Execute file moves (interactive)')
    parser.add_argument('--dry-run', action='store_true', help='Simulate moves without actually moving files')

    args = parser.parse_args()

    # Determine library root
    if args.library:
        library_root = Path(args.library).resolve()
    else:
        print("Auto-detecting library root...")
        library_root = find_library_root()

        if library_root is None:
            print("ERROR: Could not find library root.")
            print("Please specify --library /path/to/library")
            sys.exit(1)

        print(f"Found library: {library_root}")

    # Validate library root
    if not library_root.exists():
        print(f"ERROR: Library root does not exist: {library_root}")
        sys.exit(1)

    # Determine source directories
    source_dirs = None
    if args.sources:
        # User specified source directories
        source_dirs = args.sources
        print(f"Using source directories: {', '.join(source_dirs)}")
    elif (library_root / "Unknown_Artist").exists():
        # Default to Unknown_Artist if it exists
        source_dirs = ["Unknown_Artist"]
        print("Using default source: Unknown_Artist")
    else:
        # No Unknown_Artist and no sources specified - will auto-scan
        print("No source directories specified - will scan entire library")
        source_dirs = None

    # Create matcher
    matcher = FileMatcher(library_root, source_dirs)

    # Scan and match files
    matcher.scan_and_match()

    # Display preview
    matcher.display_preview()

    # If preview mode, stop here
    if args.preview and not args.execute:
        print("\nPreview complete. Use --execute to move files.")
        return

    # Execute mode - interactive selection
    if args.execute or args.dry_run:
        selection = matcher.get_user_selection()

        if selection == 'abort':
            print("\nOperation cancelled.")
            return

        files_to_move = matcher.get_files_to_move(selection)

        if not files_to_move:
            no_match_count = len(matcher.matches['no_match'])
            if no_match_count > 0:
                print(f"\nNo matching files to move, but {no_match_count} files need new directories.")
                print("Tip: Use 'create-dirs' option to handle them.")

                # Auto-offer to create directories
                auto_create = input("\nCreate directories now? (yes/no): ").strip().lower()
                if auto_create == 'yes':
                    files_to_create = matcher.create_directories_for_unmatched()
                    if files_to_create:
                        confirm = input(f"\nReady to create directories and move {len(files_to_create)} files. Proceed? (yes/no): ").strip().lower()
                        if confirm == 'yes':
                            matcher.move_files(files_to_create, dry_run=args.dry_run)
                            return
            else:
                print("\nNo files selected.")
            return

        # Confirm
        print(f"\nReady to move {len(files_to_move)} files.")
        confirm = input("Proceed? (yes/no): ").strip().lower()

        if confirm != 'yes':
            print("Operation cancelled.")
            return

        # Move files
        matcher.move_files(files_to_move, dry_run=args.dry_run)

        # After moving, check if there are NO MATCH files with suggestions
        no_match_count = len(matcher.matches['no_match'])
        if no_match_count > 0 and selection != 'create-dirs':
            print(f"\n{'=' * 60}")
            print(f"  {no_match_count} files had no matching directories.")
            print(f"  Would you like to create suggested directories for them?")
            print(f"{'=' * 60}")
            create_choice = input("Create directories? (yes/no): ").strip().lower()

            if create_choice == 'yes':
                # Show suggestions and create
                files_to_create = matcher.create_directories_for_unmatched()

                if files_to_create:
                    print(f"\nReady to create {len(files_to_create)} directories and move files.")
                    confirm2 = input("Proceed? (yes/no): ").strip().lower()

                    if confirm2 == 'yes':
                        matcher.move_files(files_to_create, dry_run=args.dry_run)


if __name__ == "__main__":
    main()