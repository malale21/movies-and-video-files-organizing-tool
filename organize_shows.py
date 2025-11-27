import re
import json
import shutil
import logging
from pathlib import Path
from collections import defaultdict
import colorama
from colorama import Fore, Style

# Initialize colorama for colored output
colorama.init()

# Custom logging formatter for colored output
class CustomFormatter(logging.Formatter):
    def format(self, record):
        if record.levelno == logging.INFO:
            return Fore.GREEN + super().format(record) + Style.RESET_ALL
        elif record.levelno == logging.WARNING:
            return Fore.YELLOW + super().format(record) + Style.RESET_ALL
        elif record.levelno == logging.ERROR:
            return Fore.RED + super().format(record) + Style.RESET_ALL
        else:
            return super().format(record)

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
handler = logging.getLogger().handlers[0]
handler.setFormatter(CustomFormatter())

# Define paths and video extensions
source_dir = "/home/malale/Downloads/Telegram Desktop/" # Update this to your source directory
dest_dir = "/home/malale/dump/"  # Update this to your destination directory
path = Path(source_dir)
video_ext = ['mp4', 'avi', 'mkv', 'mov', 'wmv']

# Regex pattern for series (e.g., S01E02)
series_pattern = re.compile(r"S\d{1,2}E\d{1,2}", re.IGNORECASE)
movie_pattern = re.compile(r".*\(\d{4}\).*")  # Matches titles with a year, e.g., "Movie (2020)"

# Function to extract series title from filename
def extract_series_title(filename):
    match = series_pattern.search(filename)
    if match:
        return filename[:match.start()].strip().rstrip('.')
    return None

def extract_movie_title(filename):
    match = series_pattern.search(filename)
    if match:
        return filename[:match.start()].strip().rstrip('.')
    return None

# Categorize files
series_dict = defaultdict(list)
movies_dict = defaultdict(list)
other_videos = []

for item in path.iterdir():
    if item.is_file() and item.suffix[1:].lower() in video_ext:
        series_title = extract_series_title(item.name)
        movie_title = extract_series_title(item.name)
        if series_title:
            print("movies")
            series_dict[series_title].append(item.name)
        elif movie_title:
                movies_dict[movie_title].append(item.name)
                print("movies")
        else:
            other_videos.append(item.name)

# Prepare JSON data
#series_dict = 
#movies_dict = 
#other_videos
shows_data = {
    "from": source_dir,
    "to": str(Path(dest_dir) / "tv-shows"),
    "shows": dict(series_dict)
}
movies_data = {
    "from": source_dir,
    "to": str(Path(dest_dir) / "movies"),
    "movies": sorted(dict(movies_dict))
}
others_data = {
    "from": source_dir,
    "to": str(Path(dest_dir) / "other_videos"),
    "videos": sorted(other_videos)
}

# Create destination directories and move files
#shows_base_dir = Path(shows_data["to"])
#shows_base_dir.mkdir(exist_ok=True)
#Path(others_data["to"]).mkdir(exist_ok=True)
#
## Move series episodes
#for series_title, episodes in series_dict.items():
    #series_dir = shows_base_dir / series_title
    #series_dir.mkdir(exist_ok=True)
    #for episode in episodes:
        #source = path / episode
        #dest = series_dir / episode
        #if dest.exists():
            #logging.warning(f"Skipping {episode}: {dest} already exists.")
        #else:
            #shutil.move(str(source), str(dest))
            #logging.info(f"Moved {episode} to {series_dir}")
#
## Move other videos
#for video in other_videos:
    #source = path / video
    #dest = Path(others_data["to"]) / video
    #if dest.exists():
        #logging.warning(f"Skipping {video}: {dest} already exists.")
    #else:
        #shutil.move(str(source), str(dest))
        #logging.info(f"Moved {video} to {others_data['to']}")

# Save to JSON files
#with open("shows.json", "w") as file:
 #   json.dump(shows_data, file, indent=2)
with open("movies.json", "w") as file:
    json.dump(movies_data, file, indent=2)
with open("other_videos.json", "a+") as file:
    json.dump(others_data, file, indent=2)

#with open("all_shows.json", "r+") as file:
 #   all_shows_data = json.load(file)
  #  all_shows_data["All_Shows"].append(sorted(dict(series_dict)))
   # json.dump(all_shows_data, file, indent=2)


logging.info("File organization complete!")