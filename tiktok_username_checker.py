#!/usr/bin/env python3
"""
TikTok 3-Character Username Availability Checker

Checks if 3-character TikTok usernames are available by requesting
the public profile page and checking the HTTP response.

Usage:
    python3 tiktok_username_checker.py [options]

Requirements:
    pip3 install requests
"""

import argparse
import itertools
import random
import string
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

# TikTok minimum username length is 2 characters, allows letters, numbers, underscores, and periods.
# However, 3-char usernames are the target here.
ALLOWED_CHARS = string.ascii_lowercase + string.digits
PROFILE_URL = "https://www.tiktok.com/@{}"

# Rotating user agents to reduce blocking
USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0",
]


def check_username(username: str, timeout: int = 10) -> dict:
    """Check if a TikTok username is available.

    Returns a dict with 'username', 'available', and 'status' keys.
    """
    url = PROFILE_URL.format(username)
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }
    try:
        resp = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
        if resp.status_code == 404:
            return {"username": username, "available": True, "status": "not_found"}
        # TikTok sometimes returns 200 but with a "user not found" page
        text = resp.text.lower()
        not_found_signals = [
            "couldn't find this account",
            "couldn&#x27;t find this account",
            "user not found",
            '"statuscode":10202',  # TikTok internal "user not found" code
            '"statuscode": 10202',
        ]
        for signal in not_found_signals:
            if signal in text:
                return {"username": username, "available": True, "status": "not_found_page"}
        if resp.status_code == 200:
            return {"username": username, "available": False, "status": "taken"}
        return {"username": username, "available": None, "status": f"http_{resp.status_code}"}
    except requests.exceptions.Timeout:
        return {"username": username, "available": None, "status": "timeout"}
    except requests.exceptions.RequestException as e:
        return {"username": username, "available": None, "status": f"error: {e}"}


def generate_usernames(charset: str, length: int = 3) -> list[str]:
    """Generate all possible usernames of a given length from the charset."""
    return ["".join(combo) for combo in itertools.product(charset, repeat=length)]


def main():
    parser = argparse.ArgumentParser(
        description="Find available 3-character TikTok usernames"
    )
    parser.add_argument(
        "--chars",
        default="all",
        choices=["all", "letters", "digits", "letters_digits"],
        help="Character set to use (default: all = a-z + 0-9)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=3,
        help="Number of concurrent workers (default: 3, keep low to avoid rate limits)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Delay in seconds between requests per worker (default: 1.0)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="available_usernames.txt",
        help="Output file for available usernames (default: available_usernames.txt)",
    )
    parser.add_argument(
        "--shuffle",
        action="store_true",
        help="Randomize the order of usernames to check",
    )
    parser.add_argument(
        "--resume",
        type=str,
        default=None,
        help="Resume from a specific username (skip all before it alphabetically)",
    )
    parser.add_argument(
        "--test",
        type=str,
        default=None,
        help="Test a single username and exit",
    )
    args = parser.parse_args()

    # Single username test mode
    if args.test:
        print(f"Checking @{args.test} ...")
        result = check_username(args.test)
        if result["available"]:
            print(f"  ✅ @{args.test} appears to be AVAILABLE")
        elif result["available"] is False:
            print(f"  ❌ @{args.test} is TAKEN")
        else:
            print(f"  ⚠️  @{args.test} could not be determined: {result['status']}")
        return

    # Build charset
    charset_map = {
        "all": ALLOWED_CHARS,
        "letters": string.ascii_lowercase,
        "digits": string.digits,
        "letters_digits": string.ascii_lowercase + string.digits,
    }
    charset = charset_map[args.chars]

    usernames = generate_usernames(charset, length=3)

    if args.resume:
        try:
            idx = usernames.index(args.resume)
            usernames = usernames[idx:]
            print(f"Resuming from '{args.resume}', {len(usernames)} usernames remaining")
        except ValueError:
            print(f"Warning: '{args.resume}' not in generated list, starting from beginning")

    if args.shuffle:
        random.shuffle(usernames)

    total = len(usernames)
    print(f"Checking {total} possible 3-character usernames")
    print(f"Workers: {args.workers} | Delay: {args.delay}s | Output: {args.output}")
    print("-" * 50)

    available = []
    checked = 0
    errors = 0

    try:
        with open(args.output, "a") as outfile, ThreadPoolExecutor(max_workers=args.workers) as executor:
            # Submit in batches to respect rate limits
            futures = {}
            username_iter = iter(usernames)

            # Fill initial queue
            for _ in range(args.workers):
                try:
                    uname = next(username_iter)
                    futures[executor.submit(check_username, uname)] = uname
                except StopIteration:
                    break

            while futures:
                for future in as_completed(futures):
                    uname = futures.pop(future)
                    checked += 1
                    try:
                        result = future.result()
                    except Exception as e:
                        errors += 1
                        print(f"  [{checked}/{total}] @{uname} - ERROR: {e}")
                        continue

                    if result["available"]:
                        available.append(uname)
                        outfile.write(uname + "\n")
                        outfile.flush()
                        print(f"  [{checked}/{total}] @{uname} - ✅ AVAILABLE")
                    elif result["available"] is False:
                        print(f"  [{checked}/{total}] @{uname} - ❌ taken")
                    else:
                        errors += 1
                        print(f"  [{checked}/{total}] @{uname} - ⚠️  {result['status']}")

                    # Submit next username
                    try:
                        next_uname = next(username_iter)
                        time.sleep(args.delay)
                        futures[executor.submit(check_username, next_uname)] = next_uname
                    except StopIteration:
                        pass

    except KeyboardInterrupt:
        print("\n\nInterrupted! Partial results saved.")

    print("-" * 50)
    print(f"Done. Checked: {checked}/{total} | Available: {len(available)} | Errors: {errors}")
    if available:
        print(f"\nAvailable usernames saved to: {args.output}")
        print("Available usernames found:")
        for u in available:
            print(f"  @{u}")
    else:
        print("\nNo available usernames found yet.")


if __name__ == "__main__":
    main()
