#!/usr/bin/env python3
""" MP3 Filename Cleanup Tool with ID3 Tag Support 
    Reads ID3 tags first, falls back to filename parsing if tags unavailable: """

import os
import re
import sys
import yaml
from pathlib import Path
from typing import List, Tuple, Dict, Optional

try:
    from mutagen.easyid3 import EasyID3
    from mutagen.id3 import ID3NoHeaderError
    MUTAGEN_AVAILABLE = True
except ImportError:
    MUTAGEN_AVAILABLE = False
    print("Warning: mutagen not installed. Install with: pip install mutagen --break-system-packages")


# ANSI color codes
class Colors:
    RED = '\033[0;31m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[0;33m'
    BLUE = '\033[0;34m'
    CYAN = '\033[0;36m'
    MAGENTA = '\033[0;35m'
    OFF = '\033[0m'


class MP3Cleaner:
    def __init__(self, config_path: str):
        """Initialize with config file."""
        self.config = self._load_config(config_path)
        self.removal_patterns = self.config.get('removal_patterns', [])
        self.word_separators = self.config.get('word_separators', [])
        self.use_tags = self.config.get('use_id3_tags', True) and MUTAGEN_AVAILABLE
        self.tag_separator = self.config.get('tag_separator', '_')
        
    def _load_config(self, config_path: str) -> dict:
        """Load YAML config file."""
        # If relative path, look next to script
        config_path = Path(config_path)
        if not config_path.is_absolute():
            script_dir = Path(__file__).parent
            config_path = script_dir / config_path
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            print(f"{Colors.RED}Error: Config file not found: {config_path}{Colors.OFF}")
            sys.exit(1)
        except yaml.YAMLError as e:
            print(f"{Colors.RED}Error parsing config: {e}{Colors.OFF}")
            sys.exit(1)
    
    def _get_tag_info(self, filepath: Path) -> Optional[Tuple[str, str]]:
        """
        Extract artist and title from ID3 tags.
        Returns: (artist, title) or None if tags unavailable
        """
        if not self.use_tags:
            return None
        
        try:
            audio = EasyID3(str(filepath))
            
            # Get artist (handle multiple artists)
            artists = audio.get('artist', [])
            if not artists:
                return None
            
            # Join multiple artists with separator
            artist = self.tag_separator.join(artists) if isinstance(artists, list) else artists[0]
            
            # Get title
            titles = audio.get('title', [])
            if not titles:
                return None
            
            title = titles[0] if isinstance(titles, list) else titles
            
            if artist and title:
                return (artist, title)
            
            return None
            
        except (ID3NoHeaderError, Exception):
            return None
    
    def _clean_tag_text(self, text: str) -> str:
        """Clean up text from ID3 tags."""
        # Remove patterns from config
        for pattern in self.removal_patterns:
            text = re.sub(re.escape(pattern), '', text, flags=re.IGNORECASE)
        
        # Remove content in brackets/parentheses
        text = re.sub(r'\[[^\]]*\]', '', text)
        text = re.sub(r'\([^)]*\)', '', text)
        
        # Clean separators
        for sep in self.word_separators:
            text = text.replace(sep, '_')
        
        # Remove special characters and emojis
        text = re.sub(r'[^\w\s_-]', '', text)
        
        # Normalize whitespace
        text = re.sub(r'\s+', '_', text)
        
        # Clean up underscores
        text = re.sub(r'_+', '_', text)
        text = text.strip('_-')
        
        return text
    
    def _normalize_spacing(self, text: str) -> str:
        """
        Normalize spacing in artist/band names.
        Ensures consistent spacing: "Alan Walker" → "Alan_Walker"
        """
        # First, normalize all whitespace to single spaces
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Then convert spaces to underscores
        text = text.replace(' ', '_')
        
        return text
    
    def clean_filename_from_tags(self, filepath: Path) -> Optional[str]:
        """Create clean filename from ID3 tags."""
        tag_info = self._get_tag_info(filepath)
        
        if not tag_info:
            return None
        
        artist, title = tag_info
        
        # Clean both parts
        artist = self._clean_tag_text(artist)
        title = self._clean_tag_text(title)
        
        # Normalize spacing
        artist = self._normalize_spacing(artist)
        title = self._normalize_spacing(title)
        
        # Apply camelCase if configured
        if self.config.get('use_camel_case', False):
            artist = self._to_camel_case(artist)
            title = self._to_camel_case(title)
        
        return f"{artist}_{title}.mp3"
    
    def clean_filename_from_string(self, filename: str) -> str:
        """Clean filename by parsing the string (fallback method)."""
        name = Path(filename).stem
        ext = Path(filename).suffix
        
        # Remove leading track numbers
        name = re.sub(r'^\d+_', '', name)
        
        # Remove duplicate prefixes
        match = re.match(r'^(.+?)_+\d+_+(.+)$', name)
        if match:
            prefix, suffix = match.groups()
            prefix_clean = re.sub(r'[^a-zA-Z0-9]', '', prefix).lower()
            suffix_start = re.sub(r'[^a-zA-Z0-9]', '', suffix[:len(prefix) + 10]).lower()
            if prefix_clean in suffix_start:
                name = suffix
        
        # Remove patterns in brackets and parentheses
        name = re.sub(r'\[[^\]]*\]', '', name)
        name = re.sub(r'\([^)]*\)', '', name)
        
        # Remove unwanted patterns from config
        for pattern in self.removal_patterns:
            name = re.sub(re.escape(pattern), '', name, flags=re.IGNORECASE)
        
        # Clean up separators
        for sep in self.word_separators:
            name = name.replace(sep, '_')
        
        # Remove special characters and emojis
        name = re.sub(r'[^\w\s_-]', '', name)
        
        # Normalize whitespace to underscores
        name = re.sub(r'\s+', '_', name)
        
        # Clean up multiple underscores
        name = re.sub(r'_+', '_', name)
        
        # Remove leading/trailing underscores
        name = name.strip('_-')
        
        # Normalize spacing
        name = self._normalize_spacing(name)
        
        # Apply camelCase if configured
        if self.config.get('use_camel_case', False):
            name = self._to_camel_case(name)
        
        return f"{name}{ext}"
    
    def clean_filename(self, filepath: Path) -> Tuple[str, str]:
        """
        Clean filename using best available method.
        Returns: (cleaned_name, method_used)
        """
        # Try tags first if enabled
        if self.use_tags:
            cleaned = self.clean_filename_from_tags(filepath)
            if cleaned:
                return (cleaned, 'tags')
        
        # Fall back to filename parsing
        cleaned = self.clean_filename_from_string(filepath.name)
        return (cleaned, 'filename')
    
    def _to_camel_case(self, text: str) -> str:
        """Convert underscore_separated to CamelCase."""
        words = text.split('_')
        return '_'.join(word.capitalize() for word in words if word)
    
    def process_directory(self, directory: str, dry_run: bool = True) -> Tuple[List, List, List]:
        """
        Process all MP3 files in directory.
        Returns: (renamed_files, duplicates, errors)
        """
        dir_path = Path(directory)
        if not dir_path.exists():
            print(f"{Colors.RED}Error: Directory not found: {directory}{Colors.OFF}")
            return [], [], []
        
        # Find all MP3 files
        mp3_files = list(dir_path.glob('*.mp3'))
        
        if not mp3_files:
            print(f"{Colors.YELLOW}No MP3 files found in: {directory}{Colors.OFF}")
            return [], [], []
        
        print(f"{Colors.GREEN}Found {len(mp3_files)} MP3 files{Colors.OFF}")
        print(f"{Colors.CYAN}Using: {'ID3 tags (with filename fallback)' if self.use_tags else 'Filename parsing only'}{Colors.OFF}\n")
        
        # Build rename map
        rename_map = {}
        method_stats = {'tags': 0, 'filename': 0}
        
        for file_path in mp3_files:
            original_name = file_path.name
            cleaned_name, method = self.clean_filename(file_path)
            method_stats[method] += 1
            
            if original_name != cleaned_name:
                rename_map[file_path] = (cleaned_name, method)
        
        if not rename_map:
            print(f"{Colors.YELLOW}No files need renaming{Colors.OFF}")
            return [], [], []
        
        print(f"{Colors.CYAN}=== Files to Rename ({len(rename_map)}) ==={Colors.OFF}")
        print(f"{Colors.MAGENTA}From tags: {method_stats['tags']}, From filename: {method_stats['filename']}{Colors.OFF}\n")
        
        # Show preview
        for i, (old_path, (new_name, method)) in enumerate(list(rename_map.items())[:15], 1):
            method_indicator = f"[T]" if method == 'tags' else f"[F]"
            print(f"{i}. {Colors.BLUE}{old_path.name}{Colors.OFF}")
            print(f"   → {Colors.GREEN}{new_name}{Colors.OFF} {Colors.MAGENTA}{method_indicator}{Colors.OFF}\n")
        
        if len(rename_map) > 15:
            print(f"... and {len(rename_map) - 15} more\n")
        
        if dry_run:
            print(f"{Colors.YELLOW}DRY RUN - No files will be renamed{Colors.OFF}")
            return [], [], []
        
        # Confirm
        response = input(f"{Colors.YELLOW}Proceed with renaming? (yes/no): {Colors.OFF}")
        if response.lower() != 'yes':
            print(f"{Colors.RED}Cancelled{Colors.OFF}")
            return [], [], []
        
        # Perform renames
        return self._execute_renames(rename_map)
    
    def _execute_renames(self, rename_map: Dict[Path, Tuple[str, str]]) -> Tuple[List, List, List]:
        """Execute the actual file renames."""
        renamed = []
        duplicates = []
        errors = []
        renamed_targets = set()
        
        print(f"\n{Colors.CYAN}=== Renaming Files ==={Colors.OFF}\n")
        
        for old_path, (new_name, method) in rename_map.items():
            new_path = old_path.parent / new_name
            
            # Check if target exists
            if new_path.exists() and new_path != old_path:
                print(f"{Colors.YELLOW}! Duplicate: {old_path.name} → {new_name}{Colors.OFF}")
                duplicates.append((old_path, new_name))
                continue
            
            # Check if we already renamed something to this name
            if str(new_path) in renamed_targets:
                print(f"{Colors.YELLOW}! Collision: {old_path.name} → {new_name}{Colors.OFF}")
                duplicates.append((old_path, new_name))
                continue
            
            # Rename
            try:
                old_path.rename(new_path)
                method_indicator = "[T]" if method == 'tags' else "[F]"
                print(f"{Colors.GREEN}+ {old_path.name} → {new_name} {method_indicator}{Colors.OFF}")
                renamed.append((old_path.name, new_name))
                renamed_targets.add(str(new_path))
            except Exception as e:
                print(f"{Colors.RED}x Failed: {old_path.name} - {e}{Colors.OFF}")
                errors.append((old_path, str(e)))
        
        # Summary
        print(f"\n{Colors.CYAN}=== Summary ==={Colors.OFF}")
        print(f"{Colors.GREEN}Renamed: {len(renamed)}{Colors.OFF}")
        if duplicates:
            print(f"{Colors.YELLOW}Duplicates: {len(duplicates)}{Colors.OFF}")
        if errors:
            print(f"{Colors.RED}Errors: {len(errors)}{Colors.OFF}")
        
        # Handle duplicates
        if duplicates:
            self._handle_duplicates(duplicates)
        
        return renamed, duplicates, errors
    
    def _handle_duplicates(self, duplicates: List[Tuple[Path, str]]):
        """Handle duplicate filenames."""
        print(f"\n{Colors.YELLOW}=== Duplicate Handling ==={Colors.OFF}")
        print("\nOptions:")
        print("  1. Auto-number (file_1.mp3, file_2.mp3)")
        print("  2. Skip")
        print("  3. Move to __duplicates folder")
        
        choice = input(f"\n{Colors.YELLOW}Choose option (1-3): {Colors.OFF}")
        
        if choice == '1':
            self._auto_number_duplicates(duplicates)
        elif choice == '3':
            self._move_to_dedup_folder(duplicates)
        else:
            print(f"{Colors.YELLOW}Skipping duplicates{Colors.OFF}")
    
    def _auto_number_duplicates(self, duplicates: List[Tuple[Path, str]]):
        """Auto-number duplicate files."""
        print(f"\n{Colors.CYAN}Auto-numbering duplicates...{Colors.OFF}\n")
        
        for old_path, base_name in duplicates:
            name_stem = Path(base_name).stem
            name_ext = Path(base_name).suffix
            
            counter = 1
            while True:
                numbered_name = f"{name_stem}_{counter}{name_ext}"
                new_path = old_path.parent / numbered_name
                if not new_path.exists():
                    break
                counter += 1
            
            try:
                old_path.rename(new_path)
                print(f"{Colors.GREEN}+ {old_path.name} → {numbered_name}{Colors.OFF}")
            except Exception as e:
                print(f"{Colors.RED}x Failed: {old_path.name} - {e}{Colors.OFF}")
    
    def _move_to_dedup_folder(self, duplicates: List[Tuple[Path, str]]):
        """Move duplicates to __duplicates folder."""
        dedup_dir = duplicates[0][0].parent / "__duplicates"
        dedup_dir.mkdir(exist_ok=True)
        
        print(f"\n{Colors.CYAN}Moving to: {dedup_dir}{Colors.OFF}\n")
        
        for old_path, _ in duplicates:
            target = dedup_dir / old_path.name
            try:
                old_path.rename(target)
                print(f"{Colors.GREEN}+ {old_path.name} → __duplicates/{old_path.name}{Colors.OFF}")
            except Exception as e:
                print(f"{Colors.RED}x Failed: {old_path.name} - {e}{Colors.OFF}")


def main():
    """Main entry point."""
    print(f"{Colors.CYAN}=== MP3 Filename Cleanup Tool (ID3 + Filename) ==={Colors.OFF}\n")
    
    if not MUTAGEN_AVAILABLE:
        print(f"{Colors.YELLOW}Note: mutagen not available. Will use filename parsing only.{Colors.OFF}")
        print(f"Install with: pip install mutagen --break-system-packages\n")
    
    # Get config file
    config_file = input("Enter config file path (default: cleanup_config.yml): ").strip()
    if not config_file:
        config_file = "cleanup_config.yml"
    
    # Get directory
    directory = input("Enter directory path: ").strip()
    if not directory:
        print(f"{Colors.RED}Directory required{Colors.OFF}")
        return
    
    # Create cleaner
    cleaner = MP3Cleaner(config_file)
    
    # Dry run first
    print(f"\n{Colors.CYAN}=== Preview Mode ==={Colors.OFF}\n")
    cleaner.process_directory(directory, dry_run=True)
    
    # Ask to proceed
    print(f"\n{Colors.YELLOW}Run actual rename?{Colors.OFF}")
    response = input("Type 'yes' to proceed: ")
    
    if response.lower() == 'yes':
        cleaner.process_directory(directory, dry_run=False)


if __name__ == '__main__':
    main()
