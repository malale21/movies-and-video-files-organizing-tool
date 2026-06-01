import json
from  pathlib import Path
import re

f_path = "files/movies.json"


def find_subtitle(filename, path, common_subtitle_exts):
    base_name = ".".join(filename.split(".")[:-1])  # Remove the extension
    for ext in common_subtitle_exts:
        subtitle_file = f"{base_name}.{ext}"
        if (path / subtitle_file).exists():
            return subtitle_file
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
        print(f"Error getting size for {filepath}: {e}")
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
    
def parse_movie_filename(filename):
        name = re.sub(r"\.[a-zA-Z0-9]+$", "", filename)
        year_match = re.search(r"\((\d{4})\)|[._](\d{4})[._]", name)
        year = year_match.group(1) or year_match.group(2) if year_match else "N/A"
        title = re.split(r"\(?\d{4}\)?[._]", name)[0].strip()
        title = re.sub(r"[._]", " ", title).strip()
        return {
          "title": title,
          "year": year,
          "filename": filename,
      "subtitle": None,
          "size": None,
          "plot":"None",
          "metadata": extract_metadata(filename)
        }

def write_improved_movies(improved_movies, output_path):
    with open(output_path, "w") as f:
        json.dump(improved_movies, f, indent=4)

with open(f_path, "r") as f:
    movies = json.load(f).get("movies", [])
    
improved_movies = {}
for movie in movies:
    movie_info = parse_movie_filename(movie)
    
    improved_movies[movie] = movie_info
    
improved_movies = {"movies": list(improved_movies.values())}

write_improved_movies(improved_movies, "files/improved_movies.json")