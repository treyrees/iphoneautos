#!/usr/bin/env python3
"""
WSB Ticker Extractor - Extract trending stock tickers from r/wallstreetbets

This script scrapes the daily discussion thread from r/wallstreetbets,
extracts mentioned stock tickers, validates them against known exchange
symbols, and returns a ranked list of interesting/trending tickers.

Usage:
    python wsb_ticker_extractor.py                    # Get today's trending tickers
    python wsb_ticker_extractor.py --top 20           # Get top 20 tickers
    python wsb_ticker_extractor.py --json             # Output as JSON
    python wsb_ticker_extractor.py --update-tickers   # Update ticker list from exchanges

Requirements:
    - PRAW library for Reddit API access
    - Reddit API credentials in praw.ini or environment variables

Setup:
    1. Create a Reddit app at https://www.reddit.com/prefs/apps
    2. Choose "script" as the app type
    3. Set credentials via environment variables or praw.ini:
       - REDDIT_CLIENT_ID
       - REDDIT_CLIENT_SECRET
       - REDDIT_USER_AGENT (optional, defaults to wsb_ticker_extractor)
"""

import os
import re
import json
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from collections import Counter
from typing import Optional

import requests

# Try to import praw, provide helpful error if missing
try:
    import praw
except ImportError:
    print("Error: PRAW library not installed.")
    print("Install with: pip install praw")
    exit(1)

# Common English words that look like tickers (false positives to filter out)
FALSE_POSITIVE_WORDS = {
    # Common words
    'I', 'A', 'AM', 'AN', 'AS', 'AT', 'BE', 'BY', 'DO', 'GO', 'HE', 'IF', 'IN',
    'IS', 'IT', 'ME', 'MY', 'NO', 'OF', 'OK', 'ON', 'OR', 'SO', 'TO', 'UP', 'US',
    'WE', 'CEO', 'CFO', 'COO', 'CTO', 'DD', 'EPS', 'ETF', 'FDA', 'FED', 'GDP',
    'IMO', 'IPO', 'ITM', 'IV', 'LOL', 'LMAO', 'MOON', 'OTM', 'PE', 'PM', 'PT',
    'SEC', 'TD', 'TL', 'DR', 'TLDR', 'USA', 'USD', 'WSB', 'YOLO', 'RH', 'NYC',
    'LA', 'SF', 'DC', 'UK', 'EU', 'ATH', 'ATL', 'BTC', 'ETH', 'NFT', 'DRS',
    'HODL', 'FOMO', 'FUD', 'TA', 'FA', 'DD', 'MOASS', 'APE', 'APES', 'FOR',
    'THE', 'AND', 'NOT', 'YOU', 'ALL', 'CAN', 'HAD', 'HER', 'WAS', 'ONE', 'OUR',
    'OUT', 'ARE', 'HAS', 'HIS', 'HOW', 'MAN', 'NEW', 'NOW', 'OLD', 'SEE', 'WAY',
    'WHO', 'BOY', 'DID', 'GET', 'HIM', 'LET', 'PUT', 'SAY', 'SHE', 'TOO', 'USE',
    'DAY', 'GOT', 'HIT', 'LOW', 'RUN', 'TOP', 'WIN', 'BIG', 'HIGH', 'LONG',
    'ONLY', 'OVER', 'SUCH', 'TAKE', 'COME', 'THAN', 'THEM', 'WELL', 'BEEN',
    'CALL', 'HAVE', 'INTO', 'JUST', 'LIKE', 'LOOK', 'MADE', 'MAKE', 'MORE',
    'MOST', 'MUCH', 'MUST', 'NAME', 'NEED', 'NEXT', 'OPEN', 'PART', 'PLAY',
    'SELL', 'SHIT', 'SOME', 'SURE', 'TELL', 'THAT', 'THIS', 'TIME', 'VERY',
    'WANT', 'WEEK', 'WHAT', 'WHEN', 'WITH', 'WORK', 'YEAR', 'YOUR', 'ZERO',
    'PUMP', 'DUMP', 'HOLD', 'LONG', 'SHORT', 'BEAR', 'BULL', 'CALL', 'PUTS',
    'ROPE', 'GAIN', 'LOSS', 'LAMBO', 'WIFE', 'FANS', 'FREE', 'FUCK', 'GOOD',
    'HOLY', 'LIFE', 'LOVE', 'NICE', 'POOR', 'REAL', 'RICH', 'RISK', 'SAME',
    'SAVE', 'STOP', 'THEN', 'TRUE', 'WILL', 'ALSO', 'BACK', 'BEST', 'BOTH',
    'BUY', 'CASH', 'COME', 'DOWN', 'EACH', 'EVEN', 'FIND', 'GIVE', 'HAND',
    'HERE', 'HOME', 'KEEP', 'KNOW', 'LAST', 'LESS', 'LIVE', 'MANY', 'ONCE',
    'ONLY', 'SAID', 'SHOW', 'SIDE', 'TALK', 'TURN', 'WAIT', 'WENT', 'WHY',
    'EDIT', 'IMHO', 'AFAIK', 'BTW', 'TBH', 'STFU', 'SMH', 'WTF', 'FFS', 'RIP',
    'MAMA', 'PAPA', 'BABY', 'BABE', 'DUDE', 'GUYS', 'HOPE', 'PRAY', 'LETS',
    'LETS', 'BOYS', 'GIRL', 'GONE', 'HARD', 'MOVE', 'DEAD', 'DROP', 'EASY',
    'EPIC', 'FAIL', 'FAST', 'FEELS', 'FIRE', 'HALF', 'HATE', 'HUGE', 'JUMP',
    'KILL', 'KING', 'LUCK', 'NEWS', 'PAID', 'PASS', 'PUSH', 'RIDE', 'SAFE',
    'SEND', 'SHIT', 'SOLD', 'STAY', 'SUCK', 'TANK', 'THRU', 'WALL', 'WILD',
}

# Data directory for storing ticker lists
DATA_DIR = Path(__file__).parent / "data"
TICKER_CACHE_FILE = DATA_DIR / "valid_tickers.json"
CACHE_MAX_AGE_DAYS = 7


def get_reddit_client() -> praw.Reddit:
    """Create and return a Reddit API client using environment variables or praw.ini."""
    client_id = os.environ.get('REDDIT_CLIENT_ID')
    client_secret = os.environ.get('REDDIT_CLIENT_SECRET')
    user_agent = os.environ.get('REDDIT_USER_AGENT', 'wsb_ticker_extractor/1.0')

    if client_id and client_secret:
        return praw.Reddit(
            client_id=client_id,
            client_secret=client_secret,
            user_agent=user_agent,
        )
    else:
        # Try to use praw.ini
        try:
            return praw.Reddit('bot1', user_agent=user_agent)
        except Exception:
            print("Error: Reddit API credentials not found.")
            print("\nSet environment variables:")
            print("  export REDDIT_CLIENT_ID='your_client_id'")
            print("  export REDDIT_CLIENT_SECRET='your_client_secret'")
            print("\nOr create a praw.ini file with:")
            print("  [bot1]")
            print("  client_id=your_client_id")
            print("  client_secret=your_client_secret")
            print("\nGet credentials at: https://www.reddit.com/prefs/apps")
            exit(1)


def fetch_exchange_tickers() -> set:
    """Fetch valid stock tickers from major exchanges using dumbstockapi.com."""
    print("Fetching ticker lists from exchanges...")
    valid_tickers = set()

    exchanges = ['NASDAQ', 'NYSE', 'AMEX']
    base_url = "https://dumbstockapi.com/stock"

    for exchange in exchanges:
        try:
            url = f"{base_url}?exchange={exchange}"
            response = requests.get(url, timeout=30)
            response.raise_for_status()

            data = response.json()
            for stock in data:
                ticker = stock.get('ticker', '')
                if ticker and 1 <= len(ticker) <= 5:
                    valid_tickers.add(ticker.upper())

            print(f"  {exchange}: {len(data)} tickers")
        except Exception as e:
            print(f"  Warning: Failed to fetch {exchange} tickers: {e}")

    return valid_tickers


def load_ticker_cache() -> Optional[set]:
    """Load cached ticker list if it exists and is fresh."""
    if not TICKER_CACHE_FILE.exists():
        return None

    try:
        with open(TICKER_CACHE_FILE, 'r') as f:
            data = json.load(f)

        cached_date = datetime.fromisoformat(data['date'])
        if datetime.now() - cached_date > timedelta(days=CACHE_MAX_AGE_DAYS):
            print("Ticker cache is stale, refreshing...")
            return None

        return set(data['tickers'])
    except Exception as e:
        print(f"Warning: Failed to load ticker cache: {e}")
        return None


def save_ticker_cache(tickers: set):
    """Save ticker list to cache file."""
    DATA_DIR.mkdir(exist_ok=True)

    data = {
        'date': datetime.now().isoformat(),
        'count': len(tickers),
        'tickers': sorted(list(tickers))
    }

    with open(TICKER_CACHE_FILE, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"Saved {len(tickers)} tickers to cache")


def get_valid_tickers(force_update: bool = False) -> set:
    """Get set of valid stock tickers, using cache if available."""
    if not force_update:
        cached = load_ticker_cache()
        if cached:
            print(f"Using cached ticker list ({len(cached)} tickers)")
            return cached

    tickers = fetch_exchange_tickers()
    if tickers:
        save_ticker_cache(tickers)
    return tickers


def extract_tickers_from_text(text: str, valid_tickers: set) -> list:
    """
    Extract stock tickers from text.

    Looks for:
    - $TICKER format (explicit ticker mentions)
    - Standalone uppercase words that match valid tickers
    """
    found_tickers = []

    # Pattern 1: $TICKER format (most reliable)
    dollar_pattern = r'\$([A-Z]{1,5})\b'
    for match in re.finditer(dollar_pattern, text.upper()):
        ticker = match.group(1)
        if ticker in valid_tickers and ticker not in FALSE_POSITIVE_WORDS:
            found_tickers.append(ticker)

    # Pattern 2: Standalone uppercase words (less reliable, more strict filtering)
    # Only match words that are entirely uppercase and surrounded by non-word chars
    word_pattern = r'\b([A-Z]{2,5})\b'
    for match in re.finditer(word_pattern, text):
        ticker = match.group(1)
        if (ticker in valid_tickers and
            ticker not in FALSE_POSITIVE_WORDS and
            len(ticker) >= 2):
            found_tickers.append(ticker)

    return found_tickers


def find_daily_discussion(subreddit) -> Optional[object]:
    """Find the daily discussion thread in WSB."""
    # Look for pinned posts first
    for submission in subreddit.hot(limit=10):
        title_lower = submission.title.lower()
        if ('daily discussion' in title_lower or
            'what are your moves' in title_lower or
            'weekend discussion' in title_lower or
            'daily thread' in title_lower):
            return submission

    # Search recent posts if not found in hot
    for submission in subreddit.new(limit=50):
        title_lower = submission.title.lower()
        if ('daily discussion' in title_lower or
            'what are your moves' in title_lower):
            return submission

    return None


def scrape_wsb_daily(reddit: praw.Reddit, valid_tickers: set,
                     comment_limit: int = 500) -> Counter:
    """
    Scrape the daily discussion thread and count ticker mentions.

    Args:
        reddit: Authenticated Reddit client
        valid_tickers: Set of valid stock ticker symbols
        comment_limit: Maximum number of comments to process

    Returns:
        Counter of ticker mentions
    """
    subreddit = reddit.subreddit('wallstreetbets')
    ticker_counts = Counter()

    # Find the daily discussion thread
    print("Looking for daily discussion thread...")
    discussion = find_daily_discussion(subreddit)

    if not discussion:
        print("Warning: Could not find daily discussion thread")
        print("Falling back to recent posts...")
        # Fallback: scrape recent hot posts
        for submission in subreddit.hot(limit=25):
            tickers = extract_tickers_from_text(submission.title, valid_tickers)
            tickers += extract_tickers_from_text(submission.selftext, valid_tickers)
            ticker_counts.update(tickers)
        return ticker_counts

    print(f"Found: {discussion.title[:60]}...")
    print(f"Processing up to {comment_limit} comments...")

    # Extract tickers from the post itself
    tickers = extract_tickers_from_text(discussion.title, valid_tickers)
    tickers += extract_tickers_from_text(discussion.selftext, valid_tickers)
    ticker_counts.update(tickers)

    # Process comments
    discussion.comments.replace_more(limit=0)  # Skip "more comments" links for speed
    comment_count = 0

    for comment in discussion.comments.list()[:comment_limit]:
        if hasattr(comment, 'body'):
            tickers = extract_tickers_from_text(comment.body, valid_tickers)
            ticker_counts.update(tickers)
            comment_count += 1

    print(f"Processed {comment_count} comments")
    return ticker_counts


def format_results(ticker_counts: Counter, top_n: int = 15) -> list:
    """Format ticker counts as a list of dicts with metadata."""
    results = []
    for ticker, count in ticker_counts.most_common(top_n):
        results.append({
            'ticker': ticker,
            'mentions': count,
            'rank': len(results) + 1,
        })
    return results


def print_results(results: list):
    """Print formatted results to console."""
    if not results:
        print("\nNo tickers found.")
        return

    print("\n" + "=" * 50)
    print("WSB Daily Discussion - Trending Tickers")
    print("=" * 50)
    print(f"{'Rank':<6}{'Ticker':<10}{'Mentions':<10}")
    print("-" * 50)

    for item in results:
        print(f"{item['rank']:<6}${item['ticker']:<9}{item['mentions']:<10}")

    print("=" * 50)
    print(f"Extracted at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


def main():
    parser = argparse.ArgumentParser(
        description='Extract trending stock tickers from r/wallstreetbets daily discussion'
    )
    parser.add_argument('--top', type=int, default=15,
                        help='Number of top tickers to show (default: 15)')
    parser.add_argument('--json', action='store_true',
                        help='Output results as JSON')
    parser.add_argument('--output', '-o', type=str,
                        help='Save results to file')
    parser.add_argument('--comments', type=int, default=500,
                        help='Maximum comments to process (default: 500)')
    parser.add_argument('--update-tickers', action='store_true',
                        help='Force update of ticker list from exchanges')

    args = parser.parse_args()

    # Get valid tickers
    valid_tickers = get_valid_tickers(force_update=args.update_tickers)

    if args.update_tickers and not args.json:
        print("Ticker list updated successfully.")
        if not args.output:
            return

    # Initialize Reddit client
    reddit = get_reddit_client()

    # Scrape WSB
    ticker_counts = scrape_wsb_daily(reddit, valid_tickers, args.comments)

    # Format results
    results = format_results(ticker_counts, args.top)

    # Output
    output_data = {
        'timestamp': datetime.now().isoformat(),
        'source': 'r/wallstreetbets daily discussion',
        'total_unique_tickers': len(ticker_counts),
        'top_tickers': results,
    }

    if args.json:
        print(json.dumps(output_data, indent=2))
    else:
        print_results(results)

    if args.output:
        with open(args.output, 'w') as f:
            json.dump(output_data, f, indent=2)
        if not args.json:
            print(f"\nResults saved to: {args.output}")


if __name__ == '__main__':
    main()
