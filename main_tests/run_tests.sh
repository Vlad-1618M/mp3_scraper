#!/usr/bin/env bash
# ___ Interactive test runner: pytest, shell, or both.
# ___ Run from project root. Pytest metadata → main_tests/output_test_results/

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
DR_DIR="$PROJECT_ROOT/main_tests/output_test_results"

cd "$PROJECT_ROOT"

# ___ Ensure output dir exists:
mkdir -p "$DR_DIR"

run_pytest_simple() {
    local extra=""
    [[ "${1:-}" == "no_network" ]] && extra='-m "not network"'
    echo -e "\n${_cyan}JOB:${_off} Pytest (simple + pytest-html)..."
    eval pytest $extra --html="$DR_DIR/report.html" --self-contained-html
    echo -e "\n${_green}Test report:${_off} $DR_DIR/report.html"
}

run_pytest_coverage() {
    local extra=""
    [[ "${1:-}" == "no_network" ]] && extra='-m "not network"'
    echo -e "\n${_cyan}JOB:${_off} Pytest with coverage + pytest-html..."
    eval pytest $extra --cov=pysrc --cov-report=term-missing --cov-report=html:"$DR_DIR/htmlcov" \
        --html="$DR_DIR/report.html" --self-contained-html
    echo -e "\n${_green}Reports:${_off}"
    echo -e "  Coverage: $DR_DIR/htmlcov/index.html"
    echo -e "  Tests:    $DR_DIR/report.html"
}

run_shell_tests() {
    echo -e "\n${_cyan}JOB:${_off} Shell tests..."
    bash "$PROJECT_ROOT/main_tests/shell/run_shell_tests.sh"
}

# ___ Menu:
show_menu() {
    echo -e "\n${_green}=== Test Runner ===${_off}"
    echo -e "  ${_yellow}[1]${_off} Pytest only"
    echo -e "  ${_yellow}[2]${_off} Shell tests only"
    echo -e "  ${_yellow}[3]${_off} Both (pytest + shell)"
    echo -e "  ${_yellow}[0]${_off} Cancel"
    echo -en "\n${_cyan}Choice${_off} [0-3]: "
}

show_pytest_submenu() {
    echo -e "\n${_green}Pytest options:${_off}"
    echo -e "  ${_yellow}[s]${_off} Simple (pytest-html)"
    echo -e "  ${_yellow}[c]${_off} Coverage + pytest-html"
    echo -e "  ${_yellow}[n]${_off} Skip network tests (offline mode)"
    echo -en "\n${_cyan}Choice${_off} [s/c/n]: "
}

# ___ Main:
if [[ $# -gt 0 ]]; then
    # ___ Non-interactive: $1 = choice [1|2|3], $2 = pytest mode [s|c|n]
    choice="${1:-}"
    sub="${2:-s}"
    skip_net=""
    [[ "$sub" == "n" ]] && skip_net="no_network"
    case "$choice" in
        1) [[ "$sub" == "c" ]] && run_pytest_coverage "$skip_net" || run_pytest_simple "$skip_net" ;;
        2) run_shell_tests ;;
        3) [[ "$sub" == "c" ]] && run_pytest_coverage "$skip_net" || run_pytest_simple "$skip_net"; run_shell_tests ;;
        *) echo -e "${_red}Usage:${_off} $0 [1|2|3] [s|c|n]  # s=simple, c=coverage, n=skip network"; exit 1 ;;
    esac
else
    show_menu
    read -r choice
    case "$choice" in
        1) show_pytest_submenu; read -r sub; skip_net=""; [[ "$sub" == "n" ]] && skip_net="no_network"; [[ "$sub" == "c" ]] && run_pytest_coverage "$skip_net" || run_pytest_simple "$skip_net" ;;
        2) run_shell_tests ;;
        3) show_pytest_submenu; read -r sub; skip_net=""; [[ "$sub" == "n" ]] && skip_net="no_network"; [[ "$sub" == "c" ]] && run_pytest_coverage "$skip_net" || run_pytest_simple "$skip_net"; run_shell_tests ;;
        0) echo "Cancelled"; exit 0 ;;
        *) echo -e "${_red}Invalid choice${_off}"; exit 1 ;;
    esac
fi

echo -e "\n${_green}=== Done ===${_off}"
