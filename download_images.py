#!/usr/bin/env python3
"""
Image Downloader for iPhone Wallpapers

This script helps download images from various sources.
You can use it to build your wallpaper collection.
"""

import os
import re
import sys
import time
import requests
from pathlib import Path
from urllib.parse import urlparse, urljoin
from concurrent.futures import ThreadPoolExecutor, as_completed

WALLPAPERS_DIR = Path(__file__).parent / "wallpapers"
WALLPAPERS_DIR.mkdir(exist_ok=True)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'image/webp,image/apng,image/*,*/*;q=0.8',
}


def download_image(url, filename=None, retries=3):
    """Download a single image from a URL."""
    if filename is None:
        parsed = urlparse(url)
        filename = os.path.basename(parsed.path)
        if not filename or '.' not in filename:
            filename = f"image_{hash(url) % 10000}.jpg"

    filepath = WALLPAPERS_DIR / filename

    if filepath.exists():
        print(f"  Skipping (exists): {filename}")
        return filepath

    for attempt in range(retries):
        try:
            response = requests.get(url, headers=HEADERS, timeout=30, stream=True)
            response.raise_for_status()

            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            print(f"  Downloaded: {filename}")
            return filepath
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
            else:
                print(f"  Failed: {filename} - {e}")
                return None
    return None


def download_from_url_list(urls):
    """Download images from a list of URLs."""
    print(f"Downloading {len(urls)} images...")

    successful = 0
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(download_image, url): url for url in urls}
        for future in as_completed(futures):
            if future.result():
                successful += 1

    print(f"\nDownloaded {successful}/{len(urls)} images to {WALLPAPERS_DIR}")
    return successful


def download_from_file(filepath):
    """Download images from a file containing URLs (one per line)."""
    with open(filepath, 'r') as f:
        urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]
    return download_from_url_list(urls)


def extract_twitter_media(tweet_url):
    """
    Extract image URLs from a Twitter/X post.
    Note: Due to X's restrictions, this may not work directly.
    You may need to use browser developer tools to get the actual image URLs.
    """
    print(f"""
To get images from X/Twitter posts:

1. Open the tweet in your browser: {tweet_url}
2. Right-click on each image and select "Open image in new tab"
3. Copy the URL (it will look like https://pbs.twimg.com/media/...)
4. Add ?format=jpg&name=4096x4096 to get the highest quality
5. Save the URLs to a file called 'urls.txt' (one per line)
6. Run: python download_images.py urls.txt

Alternative method using browser console:
1. Open the tweet, press F12 to open Developer Tools
2. Go to Network tab, filter by "media"
3. Scroll through images, copy the URLs from the network requests
""")


def main():
    if len(sys.argv) < 2:
        print("""
iPhone Wallpaper Image Downloader
==================================

Usage:
    python download_images.py <url_file>     Download from file with URLs
    python download_images.py <url> [urls..] Download specific URLs
    python download_images.py --help-twitter Show how to get Twitter images

Examples:
    python download_images.py urls.txt
    python download_images.py https://example.com/image1.jpg https://example.com/image2.jpg

The images will be saved to the 'wallpapers' folder.
""")
        return

    if sys.argv[1] == '--help-twitter':
        extract_twitter_media("https://x.com/JJBAmanga/status/1883617155016524103")
        return

    if os.path.isfile(sys.argv[1]):
        download_from_file(sys.argv[1])
    else:
        # Treat all arguments as URLs
        download_from_url_list(sys.argv[1:])


if __name__ == '__main__':
    main()
