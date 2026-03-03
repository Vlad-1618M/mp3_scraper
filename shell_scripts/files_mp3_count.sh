#!/usr/bin/env bash

# ---- color controls ----
GREEN="\033[0;32m"
OFF="\033[0m"

# ---- prompt for directory ----
read -r -p "Enter directory to scan: " TARGET_DIR

if [[ -z "$TARGET_DIR" ]]; then
    echo "Error: no directory provided"
    exit 1
fi

if [[ ! -d "$TARGET_DIR" ]]; then
    echo "Error: not a valid directory: $TARGET_DIR"
    exit 1
fi

# ---- totals ----
TOTAL_FILES=$(find "$TARGET_DIR" -type f 2>/dev/null | wc -l | tr -d ' ')
TOTAL_DIRS=$(find "$TARGET_DIR" -type d 2>/dev/null | wc -l | tr -d ' ')

echo
echo -e "${GREEN}Scan Directory:${OFF} $TARGET_DIR"
echo -e "${GREEN}Total Files:${OFF} $TOTAL_FILES"
echo -e "${GREEN}Total Directories:${OFF} $TOTAL_DIRS"
echo

# ---- per-directory file counts ----
echo -e "${GREEN}Files per directory:${OFF}"

while IFS= read -r dir; do
    COUNT=$(find "$dir" -maxdepth 1 -type f 2>/dev/null | wc -l | tr -d ' ')
    printf "  %s : %s\n" "$dir" "$COUNT"
done < <(find "$TARGET_DIR" -type d 2>/dev/null)

exit 0
