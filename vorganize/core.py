import logging
import re, os
from pathlib import Path
import shutil
from xml.parsers.expat import errors


# File patterns and subtitle extensions
video_ext = ['mp4', 'avi', 'mkv', 'mov', 'wmv']
common_subtitle_exts = ["srt", "sub", "idx", "ssa", "ass", "vtt", "smi", "sami", "stl"]

# Video file patterns
series_pattern = re.compile(r"(?i)(?:S|Season\s*)(\d{1,2})(?:E|Episode\s*|\.|-|x)\d{1,2}", re.IGNORECASE)    
series_pattern2 = re.compile(r'.+ S\d{2} E\d{2}\s+@Series_index_x\.mkv', re.IGNORECASE)
movie_pattern = re.compile(r".*\(\d{4}\).*", re.IGNORECASE)
movie_pattern2 = re.compile(r'^[\w\s\-\.]+?\.\d{4}\.?(?:720p|1080p)?\.?(?:BluRay|WEBRip|WEB-DL|BrRip)?\.?(?:x264|x265|HEVC|AAC)?\.?(?:6CH|DDP5\.1|10bit)?\.?(?:[\w\-\.\[\]]+)?\.(?:mkv|mp4)$')
movie_pattern3 = re.compile(r'^[\w\s\-\.]+_\d{4}_[\w\-\.]+?\.(?:mkv|mp4)$')
    

logger = logging.getLogger(__name__)

# Script dir 
script_dir = Path(os.path.expanduser("~")) / ".local" / "movies_script"

# JSON file paths
movies_json = str(Path(script_dir) / "movies.json")
shows_json = str(Path(script_dir) / "shows.json")
other_videos_json = str(Path(script_dir) / "other_videos.json")        
    

def find_subtitle(filename, path, common_subtitle_exts=common_subtitle_exts):
    base_name = ".".join(filename.split(".")[:-1])  # Remove the extension
    for ext in common_subtitle_exts:
        subtitle_file = f"{base_name}.{ext}"
        if (path / subtitle_file).exists():
            return subtitle_file
    return None

def extract_series_title(filename, pattern):
    """
    Extracts series title and season number from a single filename.
    Returns a tuple: (series_title, season_number) or None if not matched.
    """
    patterns = [
        # e.g. Alice in borderland S03 E05
        r"(?P<title>.+?)\s+[Ss](?P<season>\d{1,2})\s*[Ee]\d{1,2}",
        # e.g. Severance.S02E01
        r"(?P<title>.+?)[. _-]+[Ss](?P<season>\d{1,2})[Ee]\d{1,2}",
    ]
    for pat in patterns:
        m = re.search(pat, filename)
        if m:
            title = m.group("title")
            title = re.sub(r"[._-]+", " ", title).strip()
            season = int(m.group("season"))
            return (title, season)
    return None

def format_size(size):
    """Format file size in a human-readable way."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} PB"

def size_of_file(filename, path):
    """Get the size of a file."""
    base_path = Path(path).expanduser().resolve()
    filepath = base_path / filename
    try:
        return format_size(filepath.stat().st_size)
    except OSError as e:
        logger.error(f"Error getting size for {filepath}: {e}")
        return "Unknown"


def extract_metadata(name):
    # Patterns for Source and Codec
    source_pattern = r"(BluRay|BRRip|WEB-?DL|WEBRip|HDTV|DVDRip)"
    codec_pattern = r"(x264|h264|x265|hevc|xvid|av1)"
    resolution_pattern = r"(\d{3,4}p)"

    source = re.search(source_pattern, name, re.IGNORECASE)
    codec = re.search(codec_pattern, name, re.IGNORECASE)
    res = re.search(resolution_pattern, name, re.IGNORECASE)

    return {
        "source": source.group(0) if source else "Unknown",
        "codec": codec.group(0) if codec else "Unknown",
        "resolution": res.group(0) if res else "Unknown"
    }



def parse_movie_filename(filename, path):
	name = re.sub(r"\.[a-zA-Z0-9]+$", "", filename)
	year_match = re.search(r"\((\d{4})\)|[._](\d{4})[._]", name)
	year = year_match.group(1) or year_match.group(2) if year_match else "N/A"
	title = re.split(r"\(?\d{4}\)?[._]", name)[0].strip()
	title = re.sub(r"[._]", " ", title).strip()
	return {
	  "title": title,
	  "year": year,
	  "filename": filename,
      "subtitle": find_subtitle(filename, path),
	  "size": size_of_file(filename, path),
	  "plot":"None",
	  "metadata": extract_metadata(filename)
	}
 
 