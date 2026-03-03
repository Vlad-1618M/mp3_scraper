#!/bin/bash

# Line Ending Checker for Python Files
# Shows which files have CRLF (Windows) vs LF (Unix) line endings

echo "=========================================="
echo "Python File Line Ending Analysis"
echo "=========================================="
echo ""

# Color codes
red='\033[0;31m'
green='\033[0;32m'
yellow='\033[1;33m'
_off='\033[0m' # No Color

CLEAN_COUNT=0
CRLF_COUNT=0

echo -e "\nChecking ${green}Python${_off} files ..."
echo ""

# Find all .py files and check their line endings
while IFS= read -r line; do
    # Parse: filename: file type description
    FILE=$(echo "$line" | cut -d: -f1)
    TYPE=$(echo "$line" | cut -d: -f2-)
    
    # Check if file has CRLF line endings
    if echo "$TYPE" | grep -qi "CRLF"; then
        echo -e "${red}✗ CRLF${_off} $FILE"
        echo "    $TYPE"
        ((CRLF_COUNT++))
    elif echo "$TYPE" | grep -qi "CR line terminators"; then
        echo -e "${red}✗ CR${_off} $FILE"
        echo "    $TYPE"
        ((CRLF_COUNT++))
    else
        echo -e "${green}✓ LF${_off}   $FILE"
        ((CLEAN_COUNT++))
    fi
done < <(find . -name "*.py" -type f -exec file {} \;)

echo ""
echo "=========================================="
echo "Summary:"
echo "=========================================="
echo -e "${green}Clean (LF):${_off}    $CLEAN_COUNT files"
echo -e "${red}CRLF issues:${_off}  $CRLF_COUNT files"
echo ""

if [ $CRLF_COUNT -gt 0 ]; then
    echo -e "${yellow}To fix CRLF issues, run:${_off}"
    echo "  find . -name \"*.py\" -exec sed -i '' 's/\r\$//' {} \;"
    echo ""
    exit 1
else
    echo -e "${green}All Python files have correct Unix line endings!${_off}"
    exit 0
fi