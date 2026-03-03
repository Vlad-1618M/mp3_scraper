#!/bin/bash

# YouTube Audio Downloader - Simple & Reliable
set -e

# Colors
red='\033[0;31m'
green='\033[0;32m'
yellow='\033[1;33m'
blue='\033[0;34m'
cyan='\033[0;36m'
orange='\033[1;91m'
purple='\033[0;35m'
magenta='\033[0;35m'
_off='\033[0m'

decorator_init="echo -e \t${orange}$(printf '_%.0s' {1..75})${_off}"
decorator_done="echo -e ${purple}$(printf '=%.0s' {1..93})${_off}"
#sys_decorator="echo -e ${pink}$(printf '__%.0s' {1..30})${_off}"
#job_stat="echo -e ${white}$(printf '=%.0s' {1..76})${_off}"

# Configuration
DOWNLOAD_DIR="youtube_audio_downloads"
LOG_DIR="download_logs"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
SCRIPT_LOG="$LOG_DIR/download_${TIMESTAMP}.log"

mkdir -p "$DOWNLOAD_DIR" "$LOG_DIR"

# Temp directory for concurrent-safe temp files
TEMP_DIR=$(mktemp -d)
cleanup_temp_files() {
    rm -rf "$TEMP_DIR" 2>/dev/null || true
}
trap cleanup_temp_files EXIT INT TERM

log_message() {
    echo -e "$(date '+%Y-%m-%d %H:%M:%S') [INFO] $1" | tee -a "$SCRIPT_LOG"
}

echo -e "${blue}=== YouTube Audio Downloader ===${_off}\n"

# Check dependencies
if ! command -v yt-dlp &> /dev/null; then
    echo -e "${green}JOB:${_off} yt-dlp not found. Installing..."
    pip3 install yt-dlp 2>/dev/null || python3 -m pip install yt-dlp
fi

if ! command -v yt-dlp &> /dev/null; then
    echo -e "${green}JOB:${_off} Failed to install yt-dlp. Please install manually."
    exit 1
fi

if [ $# -eq 0 ]; then
    echo -e "${red}Usage:${_off} $0 <youtube_url>"
    echo -e "${yellow}Examples:${_off}"
    echo -e "  $0 \"https://youtube.com/watch?v=xxx\""
    echo -e "  $0 \"https://youtube.com/playlist?list=xxx\""
    exit 1
fi

URL="$1"
log_message "Processing URL: $URL"

# Check if it's a playlist
if [[ "$URL" == *"list="* ]]; then
    echo -e "${green}JOB:${_off} ${magenta}Fetching track list${_off}"

    # Get playlist info
    PLAYLIST_TITLE=$(yt-dlp --get-title --flat-playlist --no-warnings "$URL" 2>/dev/null | head -1)
    TRACK_COUNT=$(yt-dlp --flat-playlist --print "%(title)s" --no-warnings "$URL" 2>/dev/null | wc -l | tr -d ' ')

    if [ "$TRACK_COUNT" -gt 0 ]; then
        echo -e "${green}JOB:${_off} Found $TRACK_COUNT tracks in playlist"

        if [ -n "$PLAYLIST_TITLE" ]; then
            echo -e "${green}JOB:${_off} Playlist: ${purple}$PLAYLIST_TITLE${_off}"
        fi

        # Check if this looks like an album (5-30 tracks, contains "album" in title)
        PLAYLIST_TITLE_LOWER=$(echo "$PLAYLIST_TITLE" | tr '[:upper:]' '[:lower:]')
        if ([ "$TRACK_COUNT" -ge 5 ] && [ "$TRACK_COUNT" -le 30 ]) || \
           [[ "$PLAYLIST_TITLE_LOWER" == *"album"* ]] || \
           [[ "$PLAYLIST_TITLE_LOWER" == *"full"* ]]; then
            echo -e "${green}JOB:${_off} This appears to be an album"
            IS_ALBUM=true
        else
            IS_ALBUM=false
        fi

        # Show all tracks with pagination
        echo -e "\n${green}JOB:${_off} Track List (${TRACK_COUNT} tracks):"

        if [ "$TRACK_COUNT" -gt 20 ]; then
            echo -e "\n${yellow}Showing first 20 tracks:${_off}"
#            ${decorator_init}
            ${decorator_done}
            yt-dlp --flat-playlist --print "%(title)s" --no-warnings "$URL" 2>/dev/null | head -20 | nl -w3 -s'. '

            echo -en "\n${yellow}Show all tracks${purple} ? ${yellow}[${green}y${_off}/${red}N${yellow}]${_off}: "
            read -r show_all
            if [[ "$show_all" =~ ^[Yy]$ ]]; then
                echo -e "${yellow}All ${magenta}${TRACK_COUNT} ${yellow}tracks:${_off}"
                yt-dlp --flat-playlist --print "%(title)s" --no-warnings "$URL" 2>/dev/null | nl -w3 -s'. '
            fi
        else
            yt-dlp --flat-playlist --print "%(title)s" --no-warnings "$URL" 2>/dev/null | nl -w3 -s'. '
        fi
        ${decorator_done}
        echo -e "\n${green}JOB:${_off} Download options:"

        if [ "$IS_ALBUM" = true ]; then
            echo -e "\t${green}[1]${_off} Download full album ($TRACK_COUNT tracks)"
            echo -e "\t${green}[2]${_off} Download as album with numbered tracks"
            echo -e "\t${yellow}[3]${_off} Download specific tracks (e.g., 1,3,5)"
            echo -e "\t${yellow}[4]${_off} Download range (e.g., 1-10)"
            echo -e "\t${yellow}[5]${_off} Download first X tracks"
            echo -e "\t${yellow}[6]${_off} Download last X tracks"
            echo -e "\t${red}[0]${_off} Cancel"
            echo -e "\n\t${purple}What would you like to do${yellow}?\n\t${green}Available options${_off} --> ${yellow}[${_off}0-${green}6${yellow}]${_off}: \c"
            read -r choice
        else
            echo -e "\t${green}[1]${_off} Download all $TRACK_COUNT tracks"
            echo -e "\t${yellow}[2]${_off} Download specific tracks (e.g., 1,3,5)"
            echo -e "\t${yellow}[3]${_off} Download range (e.g., 1-10)"
            echo -e "\t${red}[0]${_off} Cancel"
            echo -e "\n\t${purple}What would you like to do${yellow}?\n\t${green}Available options${_off} --> ${yellow}[${_off}0-${green}3${yellow}]${_off}: \c"
            read -r choice
        fi

        case $choice in
            0)
                echo -e "\t${green}JOB:${_off} ${red}Download cancelled${_off}"
                exit 0
                ;;
            1)
                if [ "$IS_ALBUM" = true ]; then
                    echo -e "${green}JOB:${_off} ${magenta}Full album${_off} ($TRACK_COUNT tracks)"
                    ALBUM_NAME=$(echo "$PLAYLIST_TITLE" | sed 's/[^a-zA-Z0-9 _-]/_/g' | tr ' ' '_' | cut -c 1-80)
                    echo -e "${green}JOB:${_off} Album name: ${purple}$ALBUM_NAME${_off}"

                    yt-dlp --extract-audio --audio-format mp3 --audio-quality 0 \
                           --embed-thumbnail --add-metadata \
                           --output "$DOWNLOAD_DIR/${ALBUM_NAME}_%(playlist_index)s_%(title)s.%(ext)s" \
                           --no-warnings "$URL"
                else
                    echo -e "${green}JOB:${_off} ${magenta}All tracks${_off} ($TRACK_COUNT tracks)"
                    yt-dlp --extract-audio --audio-format mp3 --audio-quality 0 \
                           --embed-thumbnail --add-metadata \
                           --output "$DOWNLOAD_DIR/%(playlist_index)s_%(title)s.%(ext)s" \
                           --no-warnings "$URL"
                fi
                ;;
            2)
                if [ "$IS_ALBUM" = true ]; then
                    echo -e "${green}JOB:${_off} ${magenta}Numbered album tracks${_off}"
                    ALBUM_NAME=$(echo "$PLAYLIST_TITLE" | sed 's/[^a-zA-Z0-9 _-]/_/g' | tr ' ' '_' | cut -c 1-80)
                    echo -e "${green}JOB:${_off} Album name: ${purple}$ALBUM_NAME${_off}"

                    yt-dlp --extract-audio --audio-format mp3 --audio-quality 0 \
                           --embed-thumbnail --add-metadata \
                           --parse-metadata "title:%(album)s" \
                           --output "$DOWNLOAD_DIR/${ALBUM_NAME}_%(playlist_index)02d_%(title)s.%(ext)s" \
                           --no-warnings "$URL"
                else
                    download_selected_tracks
                fi
                ;;
            3)
                download_selected_tracks
                ;;
            4)
                if [ "$IS_ALBUM" = true ]; then
                    echo -n "Enter range (e.g., 1-10): "
                    read -r range
                    echo -e "${green}JOB:${_off} ${magenta}Range${_off}: $range"

                    START=${range%-*}
                    END=${range#*-}

                    TEMP_FILE="$TEMP_DIR/range_tracks.txt"
                    yt-dlp --flat-playlist --get-url --no-warnings "$URL" 2>/dev/null | \
                        awk -v start="$START" -v end="$END" \
                        'NR >= start && NR <= end {print}' > "$TEMP_FILE"

                    yt-dlp --extract-audio --audio-format mp3 --audio-quality 0 \
                           --embed-thumbnail --add-metadata \
                           --batch-file "$TEMP_FILE" \
                           --output "$DOWNLOAD_DIR/%(title)s.%(ext)s" \
                           --no-warnings
                else
                    echo -e "${green}JOB:${_off} Invalid choice"
                    exit 1
                fi
                ;;
            5)
                if [ "$IS_ALBUM" = true ]; then
                    echo -n "Download first how many tracks? (1-$TRACK_COUNT): "
                    read -r count
                    if [ "$count" -ge 1 ] && [ "$count" -le "$TRACK_COUNT" ]; then
                        echo -e "${green}JOB:${_off} ${magenta}First $count tracks${_off}"

                        TEMP_FILE="$TEMP_DIR/first_tracks.txt"
                        yt-dlp --flat-playlist --get-url --no-warnings "$URL" 2>/dev/null | head -n "$count" > "$TEMP_FILE"

                        ALBUM_NAME=$(echo "$PLAYLIST_TITLE" | sed 's/[^a-zA-Z0-9 _-]/_/g' | tr ' ' '_' | cut -c 1-80)

                        idx=1
                        while read -r url; do
                            [ -z "$url" ] && continue
                            echo -e "${green}JOB:${_off} Track $idx of $count"
                            yt-dlp --extract-audio --audio-format mp3 --audio-quality 0 \
                                   --embed-thumbnail --add-metadata \
                                   --output "$DOWNLOAD_DIR/${ALBUM_NAME}_$(printf "%02d" "$idx")_%(title)s.%(ext)s" \
                                   --no-warnings "$url"
                            ((idx++))
                        done < "$TEMP_FILE"
                    else
                        echo -e "${green}JOB:${_off} Invalid number"
                        exit 1
                    fi
                else
                    echo -e "${green}JOB:${_off} Invalid choice"
                    exit 1
                fi
                ;;
            6)
                if [ "$IS_ALBUM" = true ]; then
                    echo -n "Download last how many tracks? (1-$TRACK_COUNT): "
                    read -r count
                    if [ "$count" -ge 1 ] && [ "$count" -le "$TRACK_COUNT" ]; then
                        echo -e "${green}JOB:${_off} ${magenta}Last $count tracks${_off}"

                        TEMP_FILE="$TEMP_DIR/last_tracks.txt"
                        TOTAL_URLS="$TEMP_DIR/all_urls.txt"
                        yt-dlp --flat-playlist --get-url --no-warnings "$URL" 2>/dev/null > "$TOTAL_URLS"

                        START=$((TRACK_COUNT - count + 1))
                        sed -n "${START},${TRACK_COUNT}p" "$TOTAL_URLS" > "$TEMP_FILE"

                        ALBUM_NAME=$(echo "$PLAYLIST_TITLE" | sed 's/[^a-zA-Z0-9 _-]/_/g' | tr ' ' '_' | cut -c 1-80)

                        idx=$START
                        while read -r url; do
                            [ -z "$url" ] && continue
                            echo -e "${green}JOB:${_off} Track $idx of $TRACK_COUNT"
                            yt-dlp --extract-audio --audio-format mp3 --audio-quality 0 \
                                   --embed-thumbnail --add-metadata \
                                   --output "$DOWNLOAD_DIR/${ALBUM_NAME}_$(printf "%02d" "$idx")_%(title)s.%(ext)s" \
                                   --no-warnings "$url"
                            ((idx++))
                        done < "$TEMP_FILE"
                    else
                        echo -e "${green}JOB:${_off} Invalid number"
                        exit 1
                    fi
                else
                    echo -e "${green}JOB:${_off} Invalid choice"
                    exit 1
                fi
                ;;
            *)
                echo -e "${green}JOB:${_off} Invalid choice. Downloading all tracks"
                yt-dlp --extract-audio --audio-format mp3 --audio-quality 0 \
                       --embed-thumbnail --add-metadata \
                       --output "$DOWNLOAD_DIR/%(playlist_index)s_%(title)s.%(ext)s" \
                       --no-warnings "$URL"
                ;;
        esac
    else
        echo -e "${green}JOB:${_off} No tracks found in playlist. Trying as single video..."
        yt-dlp --extract-audio --audio-format mp3 --audio-quality 0 \
               --embed-thumbnail --add-metadata \
               --output "$DOWNLOAD_DIR/%(title)s.%(ext)s" \
               --no-warnings "$URL"
    fi
else
    # Single video
    echo -e "${green}JOB:${_off} ${magenta}Single video detected${_off}"
    VIDEO_TITLE=$(yt-dlp --get-title --no-warnings "$URL" 2>/dev/null | head -1)
    echo -e "${green}JOB:${_off} Video: ${purple}$VIDEO_TITLE${_off}"

    echo -n "Download? [Y/n]: "
    read -r confirm
    if [[ "$confirm" =~ ^[Nn]$ ]]; then
        echo -e "${green}JOB:${_off} Download cancelled"
        exit 0
    fi

    yt-dlp --extract-audio --audio-format mp3 --audio-quality 0 \
           --embed-thumbnail --add-metadata \
           --output "$DOWNLOAD_DIR/%(title)s.%(ext)s" \
           --no-warnings "$URL"
fi

# Summary
echo -e "\n${green}JOB:${_off} ${magenta}Download finished${_off}"
echo -e "${green}JOB:${_off} Files saved to: ${blue}$DOWNLOAD_DIR${_off}"
FILES_COUNT=$(find "$DOWNLOAD_DIR" -name "*.mp3" -type f 2>/dev/null | wc -l | tr -d ' ')
echo -e "${green}JOB:${_off} Files downloaded: ${cyan}$FILES_COUNT${_off}"
echo -e "${green}JOB:${_off} Total size: $(du -sh "$DOWNLOAD_DIR" 2>/dev/null | cut -f1 || echo "Unknown")"

# List downloaded files
if [ "$FILES_COUNT" -gt 0 ] && [ "$FILES_COUNT" -le 10 ]; then
    echo -e "\n${green}JOB:${_off} Downloaded files:"
    find "$DOWNLOAD_DIR" -name "*.mp3" -type f 2>/dev/null | sort | head -10 | while read -r file; do
        filename=$(basename "$file")
        echo -e "\t${green}[OK]${_off} $filename"
    done
fi

# Open folder on macOS
if [ "$(uname)" = "Darwin" ] && [ -d "$DOWNLOAD_DIR" ] && [ "$FILES_COUNT" -gt 0 ]; then
    echo ""
    echo -n "Open download folder? [y/N]: "
    read -r open_folder
    if [[ "$open_folder" =~ ^[Yy]$ ]]; then
        open "$DOWNLOAD_DIR"
    fi
fi

# ___ Helper: download selected tracks (options 2/3 for non-album, option 3)
download_selected_tracks() {
    echo -n "Enter track numbers (e.g., 1,3,5 or 1-5): "
    read -r tracks
    echo -e "${green}JOB:${_off} ${magenta}Selected tracks${_off}: $tracks"

    TEMP_FILE="$TEMP_DIR/selected_tracks.txt"
    ALL_URLS="$TEMP_DIR/all_urls.txt"
    yt-dlp --flat-playlist --get-url --no-warnings "$URL" 2>/dev/null > "$ALL_URLS"

    if [[ "$tracks" == *-* ]]; then
        START=${tracks%-*}
        END=${tracks#*-}
        sed -n "${START},${END}p" "$ALL_URLS" > "$TEMP_FILE"
    else
        echo "$tracks" | tr ',' '\n' | while read -r num; do
            [ -n "$num" ] && sed -n "${num}p" "$ALL_URLS"
        done > "$TEMP_FILE"
    fi

    yt-dlp --extract-audio --audio-format mp3 --audio-quality 0 \
           --embed-thumbnail --add-metadata \
           --batch-file "$TEMP_FILE" \
           --output "$DOWNLOAD_DIR/%(title)s.%(ext)s" \
           --no-warnings
}