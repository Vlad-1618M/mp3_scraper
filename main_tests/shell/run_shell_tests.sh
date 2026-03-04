#!/usr/bin/env bash
# ___ Shell script tests for mp3-scraper:
# ___ Run from project root. Exit 0 = pass, 1 = fail.

set -euo pipefail

# ___ Colors:
_red='\033[0;31m'
_green='\033[0;32m'
_yellow='\033[1;33m'
_off='\033[0m'

# ___ Project root (parent of main_tests):
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
SHELL_SCRIPTS="$PROJECT_ROOT/shell_scripts"

cd "$PROJECT_ROOT"
FAILED=0

# ___ Test 1: Scripts exist and executable
test_scripts_exist() {
    echo -e "${_yellow}JOB:${_off} Test scripts exist..."
    for script in get_youtube_audio.sh mp3_fsnames_renamer.sh configure_cookies.sh files_mp3_count.sh; do
        if [[ -x "$SHELL_SCRIPTS/$script" ]]; then
            echo -e "  ${_green}PASS${_off} $script"
        else
            echo -e "  ${_red}FAIL${_off} $script (missing or not executable)"
            ((FAILED++)) || true
        fi
    done
}

# ___ Test 2: get_youtube_audio.sh usage (no args → exit 1)
test_get_youtube_audio_usage() {
    echo -e "\n${_yellow}JOB:${_off} Test get_youtube_audio.sh usage (no args)..."
    if "$SHELL_SCRIPTS/get_youtube_audio.sh" 2>/dev/null; then
        echo -e "  ${_red}FAIL${_off} Expected exit 1 when no URL provided"
        ((FAILED++)) || true
    else
        echo -e "  ${_green}PASS${_off} Exits with error when no URL"
    fi
}

# ___ Test 3: Dependencies available (yt-dlp, ffmpeg)
test_dependencies() {
    echo -e "\n${_yellow}JOB:${_off} Test dependencies..."
    if command -v yt-dlp &>/dev/null; then
        echo -e "  ${_green}PASS${_off} yt-dlp"
    else
        echo -e "  ${_red}FAIL${_off} yt-dlp not found"
        ((FAILED++)) || true
    fi
    if command -v ffmpeg &>/dev/null; then
        echo -e "  ${_green}PASS${_off} ffmpeg"
    else
        echo -e "  ${_red}FAIL${_off} ffmpeg not found"
        ((FAILED++)) || true
    fi
}

# ___ Test 4: Curl YouTube URLs from config
test_curl_urls() {
    echo -e "\n${_yellow}JOB:${_off} Curl YouTube URLs from config..."
    CURL_CFG="$SCRIPT_DIR/curl_urls.config"
    if [[ ! -f "$CURL_CFG" ]]; then
        echo -e "  ${_red}FAIL${_off} Config not found: $CURL_CFG"
        ((FAILED++)) || true
        return
    fi
    if ! command -v curl &>/dev/null; then
        echo -e "  ${_red}FAIL${_off} curl not found"
        ((FAILED++)) || true
        return
    fi
    COUNT=0
    TESTED=()
    while IFS= read -r line || [[ -n "$line" ]]; do
        line="${line%%#*}"
        line="${line#"${line%%[![:space:]]*}"}"
        line="${line%"${line##*[![:space:]]}"}"
        [[ -z "$line" ]] && continue
        COUNT=$((COUNT + 1))
        TESTED+=("$line")
        code=$(curl -sI -o /dev/null -w "%{http_code}" --max-time 15 "$line" 2>/dev/null || echo "000")
        if [[ "$code" =~ ^[23][0-9][0-9]$ ]]; then
            echo -e "  ${_green}PASS${_off} curl #$COUNT [$code]: $line"
        else
            echo -e "  ${_red}FAIL${_off} curl #$COUNT [$code]: $line"
            ((FAILED++)) || true
        fi
    done < "$CURL_CFG"
    echo -e "  ${_yellow}Summary:${_off} Tested $COUNT URL(s)"
    for u in "${TESTED[@]}"; do echo -e "    - $u"; done
}

# ___ Run all:
echo -e "\n${_green}=== Shell Tests ===${_off}"
test_scripts_exist
test_get_youtube_audio_usage
test_dependencies
test_curl_urls

echo -e "\n${_green}=== Shell tests complete ===${_off}"
exit $FAILED
