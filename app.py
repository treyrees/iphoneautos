#!/usr/bin/env python3
"""
iPhone Daily Wallpaper Server

A simple Flask server that serves a different wallpaper each day.
Works with iOS Shortcuts to automatically change your iPhone wallpaper.
"""

import os
import hashlib
from datetime import datetime
from pathlib import Path

from flask import Flask, send_file, jsonify, redirect, url_for
from PIL import Image

app = Flask(__name__)

WALLPAPERS_DIR = Path(__file__).parent / "wallpapers"
WALLPAPERS_DIR.mkdir(exist_ok=True)


def get_wallpaper_files():
    """Get all image files from the wallpapers directory."""
    extensions = {'.jpg', '.jpeg', '.png', '.webp', '.heic'}
    files = []
    for f in WALLPAPERS_DIR.iterdir():
        if f.is_file() and f.suffix.lower() in extensions:
            files.append(f)
    return sorted(files, key=lambda x: x.name)


def get_daily_wallpaper():
    """
    Get today's wallpaper based on the date.
    Uses the day of year to cycle through wallpapers.
    """
    files = get_wallpaper_files()
    if not files:
        return None

    # Use day of year to select wallpaper (cycles through all images)
    day_of_year = datetime.now().timetuple().tm_yday
    index = (day_of_year - 1) % len(files)
    return files[index]


def get_wallpaper_by_hash(date_str=None):
    """
    Get a wallpaper using a hash of the date for more randomness.
    """
    files = get_wallpaper_files()
    if not files:
        return None

    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")

    # Hash the date to get a pseudo-random but consistent selection
    hash_val = int(hashlib.md5(date_str.encode()).hexdigest(), 16)
    index = hash_val % len(files)
    return files[index]


@app.route('/')
def index():
    """Show info about available wallpapers."""
    files = get_wallpaper_files()
    today = get_daily_wallpaper()

    return jsonify({
        "service": "iPhone Daily Wallpaper",
        "total_wallpapers": len(files),
        "today": today.name if today else None,
        "endpoints": {
            "/wallpaper": "Get today's wallpaper image",
            "/wallpaper/random": "Get a random wallpaper",
            "/wallpaper/<filename>": "Get a specific wallpaper",
            "/list": "List all available wallpapers"
        }
    })


@app.route('/wallpaper')
@app.route('/wallpaper/today')
def today_wallpaper():
    """Serve today's wallpaper."""
    wallpaper = get_daily_wallpaper()
    if wallpaper is None:
        return jsonify({"error": "No wallpapers found. Add images to the wallpapers folder."}), 404
    return send_file(wallpaper, mimetype=f'image/{wallpaper.suffix[1:]}')


@app.route('/wallpaper/random')
def random_wallpaper():
    """Serve a random wallpaper (changes each request)."""
    import random
    files = get_wallpaper_files()
    if not files:
        return jsonify({"error": "No wallpapers found. Add images to the wallpapers folder."}), 404
    wallpaper = random.choice(files)
    return send_file(wallpaper, mimetype=f'image/{wallpaper.suffix[1:]}')


@app.route('/wallpaper/<filename>')
def specific_wallpaper(filename):
    """Serve a specific wallpaper by filename."""
    wallpaper = WALLPAPERS_DIR / filename
    if not wallpaper.exists():
        return jsonify({"error": f"Wallpaper '{filename}' not found"}), 404
    return send_file(wallpaper, mimetype=f'image/{wallpaper.suffix[1:]}')


@app.route('/list')
def list_wallpapers():
    """List all available wallpapers."""
    files = get_wallpaper_files()
    return jsonify({
        "count": len(files),
        "wallpapers": [f.name for f in files]
    })


@app.route('/info')
def info():
    """Get detailed info about the current rotation."""
    files = get_wallpaper_files()
    today = get_daily_wallpaper()
    day_of_year = datetime.now().timetuple().tm_yday

    return jsonify({
        "date": datetime.now().strftime("%Y-%m-%d"),
        "day_of_year": day_of_year,
        "total_wallpapers": len(files),
        "current_index": (day_of_year - 1) % len(files) if files else None,
        "current_wallpaper": today.name if today else None,
        "days_until_cycle_repeats": len(files) - ((day_of_year - 1) % len(files)) if files else None
    })


if __name__ == '__main__':
    print(f"Wallpapers directory: {WALLPAPERS_DIR}")
    print(f"Found {len(get_wallpaper_files())} wallpapers")
    app.run(host='0.0.0.0', port=5000, debug=True)
