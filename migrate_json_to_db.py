#!/usr/bin/env python3
"""Migrate movies from the old JSON filesystem log into the shared SQLite database."""

import sys
import json
from pathlib import Path

# ── Bootstrap Flask app path ──────────────────────────────────────────
sys.path.append('/home/malale/projects/web/toolweb')

# ── Config ────────────────────────────────────────────────────────────
JSON_PATH = Path('/home/malale/test/movie_files/movies.json')
DB_URI = 'sqlite:////home/malale/projects/web/toolweb/instance/app.db'
common_subtitle_exts = ["srt", "sub", "idx", "ssa", "ass", "vtt", "smi", "sami", "stl"]

def find_subtitle(filename, path, common_subtitle_exts=common_subtitle_exts):
    base_name = ".".join(filename.split(".")[:-1])  # Remove the extension
    for ext in common_subtitle_exts:
        subtitle_file = f"{base_name}.{ext}"
        if (path / subtitle_file).exists():
            return subtitle_file
    return None

def parse_movie_filename(filename):
    """Lightweight filename parser — no disk I/O, just title + metadata."""
    import re
    name = re.sub(r"\.[a-zA-Z0-9]+$", "", filename)
    year_match = re.search(r"\((\d{4})\)|[._](\d{4})[._]", name)
    year = year_match.group(1) or year_match.group(2) if year_match else "N/A"
    title = re.split(r"\(?\d{4}\)?[._]", name)[0].strip()
    title = re.sub(r"[._]", " ", title).strip()

    # extract_metadata logic inlined (no dependency on vorganize.core)
    source_pattern = r"(BluRay|BRRip|WEB-?DL|WEBRip|HDTV|DVDRip)"
    codec_pattern = r"(x264|h264|x265|hevc|xvid|av1)"
    resolution_pattern = r"(\d{3,4}p)"

    source_m = re.search(source_pattern, filename, re.IGNORECASE)
    codec_m = re.search(codec_pattern, filename, re.IGNORECASE)
    res_m = re.search(resolution_pattern, filename, re.IGNORECASE)

    return {
        "title": title,
        "year": year,
        "filename": filename,
        "subtitle": find_subtitle(filename, Path('.'), common_subtitle_exts),  # Placeholder for potential future subtitle extraction
        "metadata": {
            "source": source_m.group(0) if source_m else "Unknown",
            "codec": codec_m.group(0) if codec_m else "Unknown",
            "resolution": res_m.group(0) if res_m else "Unknown",
        },
    }


def main():
    if not JSON_PATH.exists():
        print(f"[ERROR] JSON file not found: {JSON_PATH}")
        sys.exit(1)

    # ── 1. Load JSON ──────────────────────────────────────────────
    with open(JSON_PATH) as f:
        raw = json.load(f)

    movies_list = raw.get("movies", [])
    if not movies_list or not isinstance(movies_list, list):
        print(f"[ERROR] No 'movies' list found in {JSON_PATH}")
        print(f"  Top-level keys: {list(raw.keys())}")
        print(f"  'movies' type:  {type(raw.get('movies')).__name__}")
        sys.exit(1)

    print(f"Loaded {len(movies_list)} movie filenames from {JSON_PATH}")

    # ── 2. Parse each filename into the dict format expected by store_movies_to_db ──
    movies_dict = {}
    for fn in movies_list:
        if not isinstance(fn, str):
            continue
        movies_dict[fn] = parse_movie_filename(fn)

    print(f"Parsed {len(movies_dict)} movies into metadata dicts")

    # ── 3. Batch-insert into shared SQLite DB ────────────────────
    from vorganize.db_store import store_movies_to_db
    store_movies_to_db(movies_dict)

    print("Migration complete.")


if __name__ == "__main__":
    main()
