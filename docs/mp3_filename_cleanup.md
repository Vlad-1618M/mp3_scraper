# MP3 Filename Cleanup Tool

Python-based tool for cleaning up messy MP3 filenames using configurable rules.

## Features

- Remove unwanted patterns (Official Video, Instrumental, etc.)
- Handle duplicate detection with multiple strategies
- Preview changes before applying (dry-run mode)
- Configurable via YAML file
- Collision detection for files that would clean to same name
- Color-coded output

## Requirements

```bash
pip install pyyaml --break-system-packages
```

## Usage

### Basic Usage

```bash
python3 mp3_cleanup.py
```

The script will prompt you for:
1. Config file path (default: `cleanup_config.yml`)
2. Directory to process

### Config File

Edit `cleanup_config.yml` to customize:

**removal_patterns**: Patterns to remove from filenames
```yaml
removal_patterns:
  - "Official Music Video"
  - "Instrumental"
  - "Demo"
  # Add more patterns as needed
```

**word_separators**: Characters to convert to underscores
```yaml
word_separators:
  - "&"
  - "-"
  - ","
```

**use_camel_case**: Apply CamelCase to words (true/false)
```yaml
use_camel_case: true
```

## Examples

### Input → Output

```
01_Alan Walker & Georgia Ku - Don't You Hold Me Down (Official Music Video).mp3
→ Alan_Walker_Georgia_Ku_Dont_You_Hold_Me_Down.mp3

18_🔴 Call of Duty LIVE with Alan Walker, Syndicate, EggertUnnar, Sven Fields.mp3
→ Alan_Walker_Syndicate_Eggertunnar_Sven_Fields.mp3

Nine_Inch_Nails_-_All_The_Love_In_The_World__Vinyl_01_Nine Inch Nails - All The Love In The World [Vinyl].mp3
→ Nine_Inch_Nails_All_The_Love_In_The_World.mp3
```

## Workflow

1. **Preview Mode**: Shows what changes would be made
2. **Confirmation**: Asks before making any changes
3. **Rename**: Executes the file renames
4. **Duplicate Handling**: If duplicates detected, offers:
   - Auto-numbering (file_1.mp3, file_2.mp3)
   - Skip
   - Move to __duplicates folder

## Duplicate Detection

The tool detects two types of duplicates:

1. **Existing file**: Target filename already exists in directory
2. **Collision**: Multiple files would clean to the same name

Both are caught before any renames happen.

## Adding New Patterns

If you encounter edge cases, simply add them to `cleanup_config.yml`:

```yaml
removal_patterns:
  - "Your New Pattern"
  - "Another Pattern"
```

Then re-run the script. No code changes needed.

## Safety

- Always runs preview first
- Requires explicit "yes" confirmation
- Original files never modified until confirmed
- Duplicate files preserved, not overwritten

## Testing

Test with sample filenames:
```bash
python3 test_cleanup.py
```
