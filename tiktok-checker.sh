#!/bin/bash
#
# TikTok 3-Character Username Availability Checker
# Works on macOS out of the box (uses curl only)
#
# Usage:
#   ./tiktok-checker.sh              Check all 3-char combos (a-z, 0-9)
#   ./tiktok-checker.sh --letters    Letters only (a-z)
#   ./tiktok-checker.sh --digits     Digits only (0-9)
#   ./tiktok-checker.sh --test abc   Test a single username
#   ./tiktok-checker.sh --delay 2    Set delay between checks (default: 1s)
#
# Results saved to: available_usernames.txt

set -euo pipefail

DELAY=1
MODE="all"
TEST_USER=""
OUTPUT="available_usernames.txt"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --letters)  MODE="letters"; shift ;;
        --digits)   MODE="digits"; shift ;;
        --delay)    DELAY="$2"; shift 2 ;;
        --test)     TEST_USER="$2"; shift 2 ;;
        --output)   OUTPUT="$2"; shift 2 ;;
        --help|-h)
            head -12 "$0" | tail -10
            exit 0 ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

check_username() {
    local user="$1"
    local url="https://www.tiktok.com/@${user}"
    local ua="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    local http_code
    local body
    body=$(curl -s -L -o - -w "\n%{http_code}" \
        -H "User-Agent: $ua" \
        -H "Accept: text/html" \
        -H "Accept-Language: en-US,en;q=0.9" \
        --max-time 10 \
        "$url" 2>/dev/null) || { echo "error"; return; }

    http_code=$(echo "$body" | tail -1)
    body=$(echo "$body" | sed '$d')

    if [[ "$http_code" == "404" ]]; then
        echo "available"
        return
    fi

    # Check for TikTok "user not found" signals in the page
    if echo "$body" | grep -qi "couldn.*find this account\|statuscode.*10202\|user not found"; then
        echo "available"
        return
    fi

    if [[ "$http_code" == "200" ]]; then
        echo "taken"
        return
    fi

    echo "unknown_${http_code}"
}

# --- Single username test ---
if [[ -n "$TEST_USER" ]]; then
    echo "Checking @${TEST_USER} ..."
    result=$(check_username "$TEST_USER")
    case "$result" in
        available) echo "  AVAILABLE  @${TEST_USER}" ;;
        taken)     echo "  TAKEN      @${TEST_USER}" ;;
        *)         echo "  UNKNOWN    @${TEST_USER} ($result)" ;;
    esac
    exit 0
fi

# --- Build character list ---
LETTERS="a b c d e f g h i j k l m n o p q r s t u v w x y z"
DIGITS="0 1 2 3 4 5 6 7 8 9"

case "$MODE" in
    letters) CHARS="$LETTERS" ;;
    digits)  CHARS="$DIGITS" ;;
    all)     CHARS="$LETTERS $DIGITS" ;;
esac

# --- Generate all 3-char combos ---
usernames=()
for a in $CHARS; do
    for b in $CHARS; do
        for c in $CHARS; do
            usernames+=("${a}${b}${c}")
        done
    done
done

total=${#usernames[@]}
checked=0
found=0

echo "TikTok 3-Char Username Checker"
echo "Mode: $MODE | Total: $total | Delay: ${DELAY}s"
echo "Results saved to: $OUTPUT"
echo "Press Ctrl+C to stop (partial results are saved)"
echo "------------------------------------------------"

trap 'echo -e "\n\nStopped. Checked: $checked/$total | Found: $found"; exit 0' INT

for user in "${usernames[@]}"; do
    checked=$((checked + 1))
    result=$(check_username "$user")

    case "$result" in
        available)
            found=$((found + 1))
            echo "  [$checked/$total]  AVAILABLE  @${user}"
            echo "$user" >> "$OUTPUT"
            ;;
        taken)
            echo "  [$checked/$total]  taken      @${user}"
            ;;
        *)
            echo "  [$checked/$total]  ???        @${user} ($result)"
            ;;
    esac

    sleep "$DELAY"
done

echo "------------------------------------------------"
echo "Done. Checked: $checked | Available: $found"
if [[ $found -gt 0 ]]; then
    echo "Results in: $OUTPUT"
fi
