#!/bin/bash

# YouTube Cookies Setup for yt-dlp
# This helps bypass 403 Forbidden errors by using your browser's authenticated session

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== YouTube Cookies Setup for yt-dlp ===${NC}\n"

# Check if yt-dlp is installed
if ! command -v yt-dlp &> /dev/null; then
    echo -e "${RED}ERROR:${NC} yt-dlp not found"
    echo -e "${YELLOW}Install:${NC} pip3 install yt-dlp"
    exit 1
fi

YT_DLP_PATH=$(which yt-dlp)
echo -e "${GREEN}✓${NC} yt-dlp found at: ${CYAN}$YT_DLP_PATH${NC}"

# Create config directory
COOKIES_DIR="$HOME/.config/yt-dlp"
COOKIES_FILE="$COOKIES_DIR/cookies.txt"

echo -e "${YELLOW}INFO:${NC} yt-dlp looks for cookies at: ${CYAN}$COOKIES_FILE${NC}"
echo -e "${YELLOW}INFO:${NC} This is independent of where yt-dlp binary is installed\n"

mkdir -p "$COOKIES_DIR"
echo -e "${GREEN}✓${NC} Created directory: ${CYAN}$COOKIES_DIR${NC}\n"

# __ Helper function for portable stat command:
get_file_date() {
    local file="$1"
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        stat -f "%Sm" -t "%Y-%m-%d %H:%M:%S" "$file" 2>/dev/null
    else
        # Linux
        stat -c "%y" "$file" 2>/dev/null | cut -d'.' -f1
    fi
}

# Check if cookies file already exists
if [ -f "$COOKIES_FILE" ]; then
    echo -e "${YELLOW}WARNING:${NC} Cookies file already exists: ${CYAN}$COOKIES_FILE${NC}"
    
    # Show file info
    FILE_SIZE=$(du -h "$COOKIES_FILE" | cut -f1)
    FILE_LINES=$(wc -l < "$COOKIES_FILE" | tr -d ' ')
    # __ FIXED: Use portable stat function:
    FILE_DATE=$(get_file_date "$COOKIES_FILE")
    
    echo -e "   Size: $FILE_SIZE"
    echo -e "   Lines: $FILE_LINES"
    echo -e "   Modified: $FILE_DATE"
    
    echo -e "\n${PURPLE}Options:${NC}"
    echo -e "  [1] Backup existing and create new"
    echo -e "  [2] Overwrite existing"
    echo -e "  [3] Keep existing and exit"
    echo -e "  [4] View manual instructions only"
    echo -n -e "\n${PURPLE}Choose [1-4]:${NC} "
    read -r choice
    
    case $choice in
        1)
            BACKUP_FILE="$COOKIES_FILE.backup.$(date +%Y%m%d_%H%M%S)"
            cp "$COOKIES_FILE" "$BACKUP_FILE"
            echo -e "${GREEN}✓${NC} Backed up to: ${CYAN}$BACKUP_FILE${NC}"
            ;;
        2)
            echo -e "${YELLOW}WARNING:${NC} Will overwrite existing file"
            ;;
        3)
            echo -e "${GREEN}INFO:${NC} Keeping existing cookies file"
            echo -e "${GREEN}INFO:${NC} Test with: ${CYAN}yt-dlp --cookies \"$COOKIES_FILE\" <youtube_url>${NC}"
            exit 0
            ;;
        4)
            # Skip to manual instructions
            ;;
        *)
            echo -e "${RED}ERROR:${NC} Invalid choice"
            exit 1
            ;;
    esac
fi

echo -e "\n${BLUE}=== Cookie Export Methods ===${NC}\n"

# Method 1: Browser Extension (Recommended)
echo -e "${GREEN}METHOD 1: Browser Extension (RECOMMENDED)${NC}"
echo -e "${YELLOW}────────────────────────────────────────${NC}"
echo -e "1. Install browser extension:"
echo -e "   ${CYAN}Chrome/Edge:${NC} https://chrome.google.com/webstore/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc"
echo -e "   ${CYAN}Firefox:${NC}     https://addons.mozilla.org/en-US/firefox/addon/cookies-txt/"
echo -e ""
echo -e "2. Open YouTube in your browser: ${CYAN}https://www.youtube.com${NC}"
echo -e ""
echo -e "3. Make sure you're ${PURPLE}logged in${NC} to your YouTube account"
echo -e ""
echo -e "4. Click the extension icon (looks like a cookie)"
echo -e ""
echo -e "5. Click '${PURPLE}Export${NC}' or '${PURPLE}Get cookies.txt${NC}'"
echo -e ""
echo -e "6. Save the file as: ${CYAN}$COOKIES_FILE${NC}"
echo -e ""
echo -e "${YELLOW}TIP:${NC} If you download to Downloads folder, move it:"
echo -e "      ${CYAN}mv ~/Downloads/cookies.txt $COOKIES_FILE${NC}"
echo -e ""

# Method 2: yt-dlp built-in (for browsers with saved login)
echo -e "${GREEN}METHOD 2: yt-dlp Built-in Browser Export${NC}"
echo -e "${YELLOW}────────────────────────────────────────${NC}"
echo -e "If you have Chrome/Firefox with YouTube login saved:"
echo -e ""
echo -e "For ${CYAN}Chrome${NC}:"
echo -e "  yt-dlp --cookies-from-browser chrome --cookies \"$COOKIES_FILE\" \\"
echo -e "    \"https://www.youtube.com/watch?v=dQw4w9WgXcQ\""
echo -e ""
echo -e "For ${CYAN}Firefox${NC}:"
echo -e "  yt-dlp --cookies-from-browser firefox --cookies \"$COOKIES_FILE\" \\"
echo -e "    \"https://www.youtube.com/watch?v=dQw4w9WgXcQ\""
echo -e ""
echo -e "For ${CYAN}Safari${NC}:"
echo -e "  yt-dlp --cookies-from-browser safari --cookies \"$COOKIES_FILE\" \\"
echo -e "    \"https://www.youtube.com/watch?v=dQw4w9WgXcQ\""
echo -e ""
echo -e "${YELLOW}NOTE:${NC} This extracts cookies and saves them to the file"
echo -e ""

# Method 3: Manual cookie extraction
echo -e "${GREEN}METHOD 3: Manual Cookie Extraction (Advanced)${NC}"
echo -e "${YELLOW}────────────────────────────────────────${NC}"
echo -e "1. Open YouTube: ${CYAN}https://www.youtube.com${NC}"
echo -e "2. Open Developer Tools (F12 or Cmd+Option+I)"
echo -e "3. Go to ${PURPLE}Application${NC} tab (Chrome) or ${PURPLE}Storage${NC} tab (Firefox)"
echo -e "4. Click ${PURPLE}Cookies${NC} → ${PURPLE}https://www.youtube.com${NC}"
echo -e "5. Right-click → ${PURPLE}Copy All${NC}"
echo -e "6. Save to: ${CYAN}$COOKIES_FILE${NC}"
echo -e ""
echo -e "${RED}WARNING:${NC} This method requires proper formatting (Netscape format)"
echo -e ""

# Interactive export helper
echo -e "\n${PURPLE}═══════════════════════════════════════${NC}"
echo -e "${PURPLE}Would you like to try automatic export now?${NC}"
echo -e "${PURPLE}═══════════════════════════════════════${NC}\n"

echo -e "Choose your browser:"
echo -e "  [1] Chrome"
echo -e "  [2] Firefox"
echo -e "  [3] Safari"
echo -e "  [4] Skip (manual setup)"
echo -n -e "\n${PURPLE}Choose [1-4]:${NC} "
read -r browser_choice

case $browser_choice in
    1)
        BROWSER="chrome"
        ;;
    2)
        BROWSER="firefox"
        ;;
    3)
        BROWSER="safari"
        ;;
    4)
        echo -e "\n${YELLOW}INFO:${NC} Skipping automatic export"
        echo -e "${YELLOW}INFO:${NC} Please export cookies manually using METHOD 1 above"
        echo -e "\n${GREEN}✓${NC} When done, test with:"
        echo -e "   ${CYAN}yt-dlp --cookies \"$COOKIES_FILE\" \"https://www.youtube.com/watch?v=dQw4w9WgXcQ\"${NC}\n"
        exit 0
        ;;
    *)
        echo -e "${RED}ERROR:${NC} Invalid choice"
        exit 1
        ;;
esac

echo -e "\n${YELLOW}Attempting to extract cookies from $BROWSER...${NC}\n"

# __ FIXED: Use secure temp file and capture exit code properly:
TEMP_LOG=$(mktemp /tmp/cookie_export.XXXXXX)
trap "rm -f $TEMP_LOG" EXIT

# Try to extract cookies
if yt-dlp --cookies-from-browser "$BROWSER" \
          --cookies "$COOKIES_FILE" \
          --skip-download \
          "https://www.youtube.com/watch?v=dQw4w9WgXcQ" 2>&1 | tee "$TEMP_LOG"; then
    
    COOKIE_EXIT_CODE=${PIPESTATUS[0]}
    
    if [ $COOKIE_EXIT_CODE -eq 0 ]; then
        echo -e "\n${GREEN}✓${NC} Cookie extraction completed"
        
        if [ -f "$COOKIES_FILE" ]; then
            FILE_SIZE=$(du -h "$COOKIES_FILE" | cut -f1)
            FILE_LINES=$(wc -l < "$COOKIES_FILE" | tr -d ' ')
            
            echo -e "${GREEN}✓${NC} Cookies file created:"
            echo -e "   Location: ${CYAN}$COOKIES_FILE${NC}"
            echo -e "   Size: $FILE_SIZE"
            echo -e "   Lines: $FILE_LINES"
            
            # Verify cookies contain YouTube data
            if grep -q "youtube.com" "$COOKIES_FILE"; then
                echo -e "${GREEN}✓${NC} Cookies contain YouTube data"
                
                # Count YouTube cookies
                YOUTUBE_COOKIES=$(grep -c "youtube.com" "$COOKIES_FILE" || echo "0")
                echo -e "${GREEN}✓${NC} YouTube cookies found: $YOUTUBE_COOKIES"
            else
                echo -e "${RED}WARNING:${NC} No YouTube cookies found in file"
                echo -e "${YELLOW}TIP:${NC} Make sure you're logged into YouTube in $BROWSER"
            fi
        else
            echo -e "${RED}ERROR:${NC} Cookies file not created"
            echo -e "${YELLOW}TIP:${NC} Try manual export using METHOD 1"
        fi
    else
        echo -e "\n${RED}ERROR:${NC} Cookie extraction failed (exit code: $COOKIE_EXIT_CODE)"
        echo -e "${YELLOW}Common issues:${NC}"
        echo -e "  1. Browser not installed or not default"
        echo -e "  2. Not logged into YouTube in $BROWSER"
        echo -e "  3. Browser profile locked (close $BROWSER and try again)"
        echo -e ""
        echo -e "${YELLOW}Solution:${NC} Use METHOD 1 (browser extension) instead"
    fi
else
    echo -e "\n${RED}ERROR:${NC} Cookie extraction failed"
    echo -e "${YELLOW}Common issues:${NC}"
    echo -e "  1. Browser not installed or not default"
    echo -e "  2. Not logged into YouTube in $BROWSER"
    echo -e "  3. Browser profile locked (close $BROWSER and try again)"
    echo -e ""
    echo -e "${YELLOW}Solution:${NC} Use METHOD 1 (browser extension) instead"
fi

# Final instructions
echo -e "\n${BLUE}=== Next Steps ===${NC}\n"

echo -e "${GREEN}1. Verify cookies file:${NC}"
echo -e "   ${CYAN}ls -lh $COOKIES_FILE${NC}"
echo -e ""

echo -e "${GREEN}2. Test with a YouTube video:${NC}"
echo -e "   ${CYAN}yt-dlp --cookies \"$COOKIES_FILE\" \"https://www.youtube.com/watch?v=dQw4w9WgXcQ\"${NC}"
echo -e ""

echo -e "${GREEN}3. Use with your Python script:${NC}"
echo -e "   ${CYAN}python3 get_mp3.py \"<youtube_url>\"${NC}"
echo -e "   ${YELLOW}(The script will automatically use cookies from $COOKIES_FILE)${NC}"
echo -e ""

echo -e "${GREEN}4. Use with your shell script:${NC}"
echo -e "   ${CYAN}bash get_youtube_audio.sh \"<youtube_url>\"${NC}"
echo -e "   ${YELLOW}(Add --cookies flag if needed)${NC}"
echo -e ""

echo -e "${YELLOW}TIP:${NC} Cookies expire! Re-export every ${PURPLE}few weeks${NC} if downloads start failing"
echo -e ""

# Create a test script
TEST_SCRIPT="$HOME/test_youtube_cookies.sh"
# __ FIXED: Check if test script exists before overwriting:
if [ -f "$TEST_SCRIPT" ]; then
    echo -e "${YELLOW}INFO:${NC} Test script already exists at: ${CYAN}$TEST_SCRIPT${NC}"
else
    cat > "$TEST_SCRIPT" << 'EOF'
#!/bin/bash
# Quick test script for YouTube cookies

COOKIES="$HOME/.config/yt-dlp/cookies.txt"

if [ ! -f "$COOKIES" ]; then
    echo "ERROR: Cookies file not found at $COOKIES"
    exit 1
fi

echo "Testing YouTube cookies..."
echo ""

# Test with a known-working video
yt-dlp --cookies "$COOKIES" \
       --get-title \
       --no-warnings \
       "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

if [ $? -eq 0 ]; then
    echo ""
    echo "✓ Cookies working!"
else
    echo ""
    echo "✗ Cookies test failed"
    echo "Try re-exporting cookies from your browser"
fi
EOF

    chmod +x "$TEST_SCRIPT"
    echo -e "${GREEN}✓${NC} Created test script: ${CYAN}$TEST_SCRIPT${NC}"
fi

echo -e "   Run: ${CYAN}bash $TEST_SCRIPT${NC} to verify cookies\n"

echo -e "${BLUE}═══════════════════════════════════════${NC}"
echo -e "${GREEN}Setup complete!${NC}"
echo -e "${BLUE}═══════════════════════════════════════${NC}\n"
