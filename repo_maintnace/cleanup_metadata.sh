#!/usr/bin/env bash

set -euo pipefail

# ___ Colors:
_red='\033[0;31m'
_green='\033[0;32m'
_yellow='\033[1;33m'
_cyan='\033[0;36m'
_off='\033[0m'

# ___ Paths:
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# ___ Dirs to remove (relative to project root):
remove_these=(
    "main_tests/output_test_results"
    "youtube_audio_downloads"
    "failed_downloads"
    "download_logs"
    "temp_downloads"
)

cd "$PROJECT_ROOT"

cleanup() {
    local count=0
    for dir in "${remove_these[@]}"; do
        path="$PROJECT_ROOT/$dir"
        if [[ -d "$path" ]]; then
            echo -e "${_yellow}Removing:${_off} $path"
            rm -rf "$path"
            ((count++)) || true
        fi
    done
    if [[ -f "$PROJECT_ROOT/last_report.html" ]]; then
        echo -e "${_yellow}Removing:${_off} last_report.html"
        rm -f "$PROJECT_ROOT/last_report.html"
        ((count++)) || true
    fi
    echo -e "\n${_green}Removed $count item(s)${_off}"
}

cleanup