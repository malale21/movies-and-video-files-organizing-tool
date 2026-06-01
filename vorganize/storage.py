from pathlib import Path
import json
import logging
from .core import find_subtitle
"""_summary_:
Save video metadata to JSON files.
This module provides functionality to store video metadata in JSON files for Movies, TV Shows, and Other Videos.
It handles the creation of directories, checks for existing files, and appends new entries as needed.
"""

logger = logging.getLogger(__name__)
        
def store_as_json(video_type, data, json_file, path=None):
    """Store video metadata in JSON files."""
    file_type = {"s": "shows", "m": "movies", "o": "videos"}[video_type]
    json_path = Path(json_file)
    
    # 1. Load existing data or initialize if file doesn't exist
    if json_path.exists():
        with open(json_path, "r") as f:
            try:
                json_data = json.load(f)
            except json.JSONDecodeError:
                json_data = {}
    else:
        json_data = {}

    # 2. Ensure the specific category key exists
    if file_type not in json_data:
        # Movies use a dict for {filename: {info}}, others use a list
        json_data[file_type] = {} if video_type == "m" else []

    # 3. Add the data based on type
    if video_type == "s":
        item_to_add = data[0]
        if item_to_add not in json_data[file_type]:
            json_data[file_type].append(item_to_add)
            json_data[file_type].sort()

    elif video_type == "m":
        movie_key = data['filename']
        # Check if the movie already exists in the JSON, if not add it
        if movie_key not in json_data[file_type]:
             json_data[file_type][movie_key] = data
        
        # If it exists, we could update it or keep the existing one. Here we choose to keep the existing one, but you could implement logic to update it if needed.
        # For example, if you want to update the existing entry with new data, you could do:
        # else:
        #     json_data[file_type][movie_key].update(data)  # This would update the existing entry with any new fields from data, but be cautious as it may overwrite existing information.
    else: # "o" for other videos
        if data not in json_data[file_type]:
            json_data[file_type].append(data)
            json_data[file_type].sort()

    # 4. Save the updated structure
    with open(json_path, "w") as f:
        json.dump(json_data, f, indent=4, sort_keys=True)