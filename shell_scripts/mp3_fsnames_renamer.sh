#!/usr/bin/env bash

set -uo pipefail
IFS=$'\n\t'

# Color codes
_red='\033[0;31m'
_green='\033[0;32m'
_yellow='\033[0;33m'
_blue='\033[0;34m'
_cyan='\033[0;36m'
_off='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_TARGET="$SCRIPT_DIR/../youtube_processed_mop3_library/__coroutine_metadata"
DEDUP_DIR="__deduplicates_$(date +%Y%m%d_%H%M%S)"

# Configuration defaults
REMOVE_YOUTUBE_CODES=1
REMOVE_PARENTHESES_CONTENT=1
REMOVE_COMMON_QUALIFIERS=0
KEEP_ALBUM_NAMES=1

# Common qualifiers to potentially remove
COMMON_QUALIFIERS=(
    "Official" "Audio" "Video" "Lyric" "Visualizer" "Music" "HD" "4K"
    "Instrumental" "Demo" "Remaster" "Remix" "Mix" "Version" "Clean"
    "Acoustic" "Live" "Studio" "Cover" "Original" "Extended"
    "Radio" "Edit" "Explicit" "Unplugged"
)

# Album names to potentially keep
COMMON_ALBUMS=(
    "Hybrid_Theory" "Reanimation" "Meteora" "Minutes_to_Midnight"
    "A_Thousand_Suns" "Living_Things" "The_Hunting_Party"
    "One_More_Light" "Nevermind" "In_Utero" "Bleach"
)

# Analyze what elements a filename contains (Bash 3.2 compatible)
analyze_filename() {
    local filename="$1"
    local analysis=""
    
    # Check for YouTube code in brackets [VIDEO_ID] - 11 chars
    if echo "$filename" | grep -q '\[[A-Za-z0-9_-]\{11\}\]'; then
        analysis="${analysis}YouTube code in brackets, "
    fi
    
    # Check for YouTube code at end _VIDEO_ID
    if echo "$filename" | grep -q '_[A-Za-z0-9_-]\{11\}\.mp3$'; then
        analysis="${analysis}YouTube code at end, "
    fi
    
    # Check for parentheses content
    if echo "$filename" | grep -q '([^)]*)'; then
        analysis="${analysis}Parentheses content, "
    fi
    
    # Check for common qualifiers
    for qualifier in "${COMMON_QUALIFIERS[@]}"; do
        if echo "$filename" | grep -q "_${qualifier}\([^A-Za-z]\|$\)"; then
            analysis="${analysis}Qualifier: $qualifier, "
            break
        fi
    done
    
    # Check for album names
    for album in "${COMMON_ALBUMS[@]}"; do
        if echo "$filename" | grep -q "_${album}\([^A-Za-z]\|$\)"; then
            analysis="${analysis}Album: $album, "
            break
        fi
    done
    
    # Remove trailing comma and space
    analysis="${analysis%, }"
    echo "$analysis"
}

# Interactive configuration setup
setup_configuration() {
    echo -e "${_cyan}=== Cleanup Configuration ===${_off}"
    echo
    
    echo -n "Remove YouTube codes (e.g., [VIDEO_ID], _VIDEO_ID)? [Y/n]: "
    read -r answer
    if [[ "$answer" == "n" ]] || [[ "$answer" == "N" ]]; then
        REMOVE_YOUTUBE_CODES=0
    else
        REMOVE_YOUTUBE_CODES=1
    fi
    
    echo -n "Remove content in parentheses? [Y/n]: "
    read -r answer
    if [[ "$answer" == "n" ]] || [[ "$answer" == "N" ]]; then
        REMOVE_PARENTHESES_CONTENT=0
    else
        REMOVE_PARENTHESES_CONTENT=1
    fi
    
    echo -n "Remove common qualifiers (Official, Demo, Instrumental, etc.)? [y/N]: "
    read -r answer
    if [[ "$answer" == "y" ]] || [[ "$answer" == "Y" ]]; then
        REMOVE_COMMON_QUALIFIERS=1
    else
        REMOVE_COMMON_QUALIFIERS=0
    fi
    
    echo -n "Keep album names (Hybrid_Theory, Meteora, etc.)? [Y/n]: "
    read -r answer
    if [[ "$answer" == "n" ]] || [[ "$answer" == "N" ]]; then
        KEEP_ALBUM_NAMES=0
    else
        KEEP_ALBUM_NAMES=1
    fi
    
    echo
    echo -e "${_cyan}=== Current Configuration ===${_off}"
    if [[ $REMOVE_YOUTUBE_CODES -eq 1 ]]; then
        echo -e "${_green}+ YouTube codes removal: ENABLED${_off}"
    else
        echo -e "${_yellow}- YouTube codes removal: DISABLED${_off}"
    fi
    
    if [[ $REMOVE_PARENTHESES_CONTENT -eq 1 ]]; then
        echo -e "${_green}+ Parentheses removal: ENABLED${_off}"
    else
        echo -e "${_yellow}- Parentheses removal: DISABLED${_off}"
    fi
    
    if [[ $REMOVE_COMMON_QUALIFIERS -eq 1 ]]; then
        echo -e "${_green}+ Common qualifiers removal: ENABLED${_off}"
    else
        echo -e "${_yellow}- Common qualifiers removal: DISABLED${_off}"
    fi
    
    if [[ $KEEP_ALBUM_NAMES -eq 1 ]]; then
        echo -e "${_green}+ Album names kept: ENABLED${_off}"
    else
        echo -e "${_yellow}- Album names kept: DISABLED${_off}"
    fi
    echo
}

# Clean up filename based on configuration
cleanup_name() {
    local filename="$1"
    local base="${filename%.*}"
    local ext="${filename##*.}"
    
    # Apply YouTube code removal if enabled
    if [[ $REMOVE_YOUTUBE_CODES -eq 1 ]]; then
        # Remove [VIDEO_ID] - any content in brackets
        base="$(echo "$base" | sed 's/\[[^]]*\]//g')"
        # Remove _VIDEO_ID at end (11 character codes)
        base="$(echo "$base" | sed 's/_[A-Za-z0-9_-]\{11\}$//')"
    fi
    
    # Apply parentheses removal if enabled
    if [[ $REMOVE_PARENTHESES_CONTENT -eq 1 ]]; then
        base="$(echo "$base" | sed 's/([^)]*)//g')"
    fi
    
    # Apply common qualifiers removal if enabled
    if [[ $REMOVE_COMMON_QUALIFIERS -eq 1 ]]; then
        for qualifier in "${COMMON_QUALIFIERS[@]}"; do
            # Remove _Qualifier_ in middle
            base="$(echo "$base" | sed "s/_${qualifier}_/_/g")"
            # Remove _Qualifier at end
            base="$(echo "$base" | sed "s/_${qualifier}$//")"
        done
    fi
    
    # Standard cleanup - always applied
    base="$(echo "$base" | sed -e '
        # ________________________ | Remove leading numeric prefixes (0001_, 0002_, etc.):
        s/^[0-9]\{1,\}_//g
        # ________________________ | Normalize fullwidth characters to ASCII:
        s/：/:/g
        s/｜/|/g
        s/＊/*/g
        s/？/?/g
        s/！/!/g
        # ________________________ | Replace special dashes with regular hyphen:
        s/–/-/g
        s/—/-/g
        s/−/-/g
        # ________________________ | Replace special slashes with space:
        s/⧸/ /g
        # ________________________ | Collapse extremely long sequences (50+ underscores):
        s/__\{50,\}/long_prefix_/g
        # ________________________ | Collapse long sequences (10-49 underscores) to triple:
        s/__\{10,49\}/___/g
        # ________________________ | Remove leading/trailing spaces and underscores:
        s/^[ _]\{1,\}//g
        s/[ _]\{1,\}$//g
        # ________________________ | Replace periods and punctuation with space:
        s/[.,;:]/ /g
        # ________________________ | Collapse multiple spaces to single underscore:
        s/[[:space:]]\{1,\}/_/g
        # ________________________ | Collapse multiple underscores (4+) to triple:
        s/__\{4,\}/___/g
        # ________________________ | Remove problematic characters:
        s/[<>:"/\\|?*]//g
        # ________________________ | Collapse period-underscore patterns:
        s/\._/_/g
        s/_\./_/g
        # ________________________ | Collapse underscore-hyphen-underscore:
        s/_-_/_/g
        s/_-$//g
        s/^-_//g
        # ________________________ | Final cleanup - remove double underscores:
        s/__\{2,\}/_/g
        # ________________________ | Remove leading/trailing underscores:
        s/^_\{1,\}//g
        s/_\{1,\}$//g
    ')"
    
    echo "${base}.${ext}"
}

# Show before/after comparison
show_comparison() {
    local original="$1"
    local cleaned="$2"
    local analysis="$3"
    
    echo -e "${_blue}Original:${_off} $original"
    if [[ -n "$analysis" ]]; then
        echo -e "${_yellow}Contains:${_off} $analysis"
    fi
    echo -e "${_green}Cleaned:${_off}  $cleaned"
    
    if [[ "$original" != "$cleaned" ]]; then
        echo -e "${_cyan}Status: Changed${_off}"
    else
        echo -e "${_yellow}Status: No changes${_off}"
    fi
    echo
}

# Process all files
process_all_files() {
    local dir="$1"
    shift
    local -a files=("$@")
    
    echo
    echo -e "${_cyan}=== Processing All ${#files[@]} Files ===${_off}"
    echo
    
    # Build rename map using parallel arrays (Bash 3.2 compatible)
    local -a old_files
    local -a new_names
    
    for file in "${files[@]}"; do
        local filename="$(basename "$file")"
        local cleaned="$(cleanup_name "$filename")"
        
        if [[ "$filename" != "$cleaned" ]]; then
            old_files+=("$file")
            new_names+=("$cleaned")
        fi
    done
    
    if [[ ${#old_files[@]} -eq 0 ]]; then
        echo -e "${_yellow}No files need cleaning with current configuration.${_off}"
        return
    fi
    
    echo -e "${_cyan}${#old_files[@]} files will be renamed:${_off}"
    echo
    
    # Show first 10 changes
    local count=0
    local idx=0
    while [[ $idx -lt ${#old_files[@]} ]]; do
        if [[ $count -ge 10 ]]; then
            echo "... and $((${#old_files[@]} - 10)) more"
            break
        fi
        local filename="$(basename "${old_files[$idx]}")"
        echo "  $filename -> ${new_names[$idx]}"
        count=$((count + 1))
        idx=$((idx + 1))
    done
    
    echo
    echo -e -n "${_yellow}Proceed with renaming? (yes/no): ${_off}"
    read -r confirm
    
    if [[ "$confirm" != "yes" ]]; then
        echo -e "${_red}Renaming cancelled.${_off}"
        return
    fi
    
    # Perform renaming
    echo
    echo -e "${_cyan}=== Renaming Files ===${_off}"
    
    local success=0
    local failed=0
    local -a duplicates
    
    idx=0
    while [[ $idx -lt ${#old_files[@]} ]]; do
        local file="${old_files[$idx]}"
        local filename="$(basename "$file")"
        local filepath="$(dirname "$file")"
        local newname="${new_names[$idx]}"
        local newpath="$filepath/$newname"
        
        # __ FIXED: Use mv -n to handle race condition:
        if [[ -e "$newpath" ]] && [[ "$file" != "$newpath" ]]; then
            echo -e "${_yellow}! Would create duplicate: $filename -> $newname${_off}"
            duplicates+=("$file")
            idx=$((idx + 1))
            continue
        fi
        
        # __ FIXED: Check return code and handle errors:
        if mv -n -- "$file" "$newpath" 2>/dev/null; then
            echo -e "${_green}+ $filename -> $newname${_off}"
            success=$((success + 1))
        else
            echo -e "${_red}x Failed: $filename -> $newname${_off}"
            failed=$((failed + 1))
        fi
        
        idx=$((idx + 1))
    done
    
    echo
    echo -e "${_cyan}=== Renaming Complete ===${_off}"
    echo -e "${_green}Success: $success${_off}"
    if [[ $failed -gt 0 ]]; then
        echo -e "${_red}Failed: $failed${_off}"
    fi
    
    # Handle duplicates
    if [[ ${#duplicates[@]} -gt 0 ]]; then
        handle_duplicates "$dir" "${duplicates[@]}"
    fi
}

# Handle duplicates
handle_duplicates() {
    local dir="$1"
    shift
    local -a duplicates=("$@")
    
    echo
    echo -e "${_yellow}=== Duplicates Detected (${#duplicates[@]} files) ===${_off}"
    echo "These renames would create duplicate filenames:"
    echo
    
    for file in "${duplicates[@]}"; do
        local filename="$(basename "$file")"
        echo "  $filename"
    done
    
    echo
    echo "Options:"
    echo "  1. Auto-number duplicates (file_1.mp3, file_2.mp3)"
    echo "  2. Skip these files"
    echo "  3. Move to dedup folder ($DEDUP_DIR)"
    echo
    echo -n "Choose option (1-3): "
    read -r dup_option
    
    case "$dup_option" in
        1)
            handle_duplicates_autonumber "${duplicates[@]}"
            ;;
        2)
            echo -e "${_yellow}Skipping duplicates.${_off}"
            ;;
        3)
            handle_duplicates_dedup_folder "${duplicates[@]}"
            ;;
        *)
            echo -e "${_red}Invalid option. Skipping duplicates.${_off}"
            ;;
    esac
}

# Auto-number duplicates
handle_duplicates_autonumber() {
    local -a duplicates=("$@")
    
    echo -e "${_cyan}Auto-numbering duplicates...${_off}"
    
    for file in "${duplicates[@]}"; do
        local filename="$(basename "$file")"
        local filepath="$(dirname "$file")"
        local base="${filename%.*}"
        local ext="${filename##*.}"
        
        local counter=1
        while [[ -e "$filepath/${base}_${counter}.${ext}" ]]; do
            counter=$((counter + 1))
        done
        
        local numbered="${base}_${counter}.${ext}"
        
        if mv -- "$file" "$filepath/$numbered" 2>/dev/null; then
            echo -e "${_green}+ $filename -> $numbered${_off}"
        else
            echo -e "${_red}x Failed: $filename -> $numbered${_off}"
        fi
    done
}

# Move duplicates to dedup folder
handle_duplicates_dedup_folder() {
    local -a duplicates=("$@")
    
    echo -e "${_cyan}Moving duplicates to: $DEDUP_DIR${_off}"
    
    for file in "${duplicates[@]}"; do
        local filename="$(basename "$file")"
        local filepath="$(dirname "$file")"
        local target_dir="$filepath/$DEDUP_DIR"
        
        mkdir -p "$target_dir"
        
        if mv -- "$file" "$target_dir/" 2>/dev/null; then
            echo -e "${_green}+ $filename -> $DEDUP_DIR/$filename${_off}"
        else
            echo -e "${_red}x Failed: $filename${_off}"
        fi
    done
}

# Process sample of files
process_sample_files() {
    local dir="$1"
    local sample_size="$2"
    shift 2
    local -a files=("$@")
    
    echo
    echo -e "${_cyan}=== Processing $sample_size Sample Files ===${_off}"
    echo
    
    # Limit sample size to available files
    if [[ $sample_size -gt ${#files[@]} ]]; then
        sample_size=${#files[@]}
    fi
    
    # Take first N files (Bash 3.2 compatible)
    local -a sample_files
    local idx=0
    while [[ $idx -lt $sample_size ]]; do
        sample_files+=("${files[$idx]}")
        idx=$((idx + 1))
    done
    
    process_all_files "$dir" "${sample_files[@]}"
}

# Main interactive cleanup
interactive_cleanup() {
    local dir="$1"
    
    echo -e "${_cyan}=== Interactive MP3 Filename Cleanup ===${_off}"
    echo "Directory: $dir"
    echo
    
    # Setup configuration
    setup_configuration
    
    # Find all mp3 files
    local -a files
    while IFS= read -r file; do
        files+=("$file")
    done < <(find "$dir" -maxdepth 1 -name "*.mp3" -type f | sort)
    
    if [[ ${#files[@]} -eq 0 ]]; then
        echo -e "${_red}No MP3 files found in directory.${_off}"
        exit 0
    fi
    
    echo -e "${_green}Found ${#files[@]} MP3 files.${_off}"
    echo
    
    # Show sample analysis
    echo -e "${_cyan}=== Sample Analysis (first 5 files) ===${_off}"
    echo
    
    local count=0
    for file in "${files[@]}"; do
        # __ FIXED: Changed from 200 to 5:
        if [[ $count -ge 5 ]]; then
            break
        fi
        
        local filename="$(basename "$file")"
        local analysis="$(analyze_filename "$filename")"
        local cleaned="$(cleanup_name "$filename")"
        
        echo "$((count + 1))."
        show_comparison "$filename" "$cleaned" "$analysis"
        
        count=$((count + 1))
    done
    
    echo -e "${_cyan}=== Options ===${_off}"
    echo "  all     - Process all ${#files[@]} files"
    echo "  sample  - Process a sample"
    echo "  config  - Change configuration"
    echo "  quit    - Exit without changes"
    echo
    
    echo -n "Choose option: "
    read -r option
    
    case "$option" in
        all)
            process_all_files "$dir" "${files[@]}"
            ;;
        sample)
            echo -n "How many files to sample? (default: 10): "
            read -r sample_size
            sample_size="${sample_size:-10}"
            process_sample_files "$dir" "$sample_size" "${files[@]}"
            ;;
        config)
            interactive_cleanup "$dir"
            ;;
        quit|*)
            echo -e "${_yellow}Exiting without changes.${_off}"
            exit 0
            ;;
    esac
}

# Main execution
echo -e "${_cyan}=== Interactive MP3 Filename Cleanup ===${_off}"
echo
echo "Enter directory path (leave empty to use default):"
echo "Default: $DEFAULT_TARGET"
read -r TARGET_DIR

if [[ -z "$TARGET_DIR" ]]; then
    TARGET_DIR="$DEFAULT_TARGET"
fi

if [[ ! -d "$TARGET_DIR" ]]; then
    echo -e "${_red}ERROR: Directory not found: $TARGET_DIR${_off}"
    exit 1
fi

interactive_cleanup "$TARGET_DIR"
