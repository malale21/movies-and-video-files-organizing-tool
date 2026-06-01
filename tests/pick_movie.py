import json
import sys

"""
EXAMPLE LAYOUT OF THE JSON FILE:
    _summary_  {
   2   │     "movies": {
   3   │         "28YL.BT.720p.WEB-DL.x265.10Bit-Pahe.in2.mkv": {
   4   │             "title": "28YL BT 720p WEB-DL x265 10Bit-Pahe in2",
   5   │             "year": "N/A",
   6   │             "filename": "28YL.BT.720p.WEB-DL.x265.10Bit-Pahe.in2.mkv",
   7   │             "subtitle": null,
   8   │             "size": null,
   9   │             "plot": "None",
  10   │             "metadata": {
  11   │                 "source": "WEB-DL",
  12   │                 "codec": "x265",
  13   │                 "resolution": "720p"
  14   │             }
  15   │         },
  16   │         "@MJ_Linkz Mean Girls (2004) 720p BluRay x264-Pahe.mkv": {
  17   │             "title": "@MJ Linkz Mean Girls (2004) 720p BluRay x264-Pahe",
  18   │             "year": "2004",
  19   │             "filename": "@MJ_Linkz Mean Girls (2004) 720p BluRay x264-Pahe.mkv",
  20   │             "subtitle": null,
  21   │             "size": null,
  22   │             "plot": "None",
  23   │             "metadata": {
  24   │                 "source": "BluRay",
  25   │                 "codec": "x264" """

index = int(sys.argv[1]) if len(sys.argv) > 1 else 0

json_path = 'files/improved_movies_no_list.json'

def pick_movie(index):
    with open(json_path, 'r') as f:
        movies = json.load(f).get('movies', [])
        movies_list = list(movies.values())
        #print(movies_list) # Convert the movies dictionary to a list
    return movies_list[index] if 0 <= index < len(movies_list) else None


# Example usage:
if __name__ == "__main__":
    #sindex = 0  # Change this index to pick a different movie
    movie = pick_movie(index)
    if movie:
        print(f"Movie at index {index}: {movie['title']} ({movie['year']})")
    else:
        print(f"No movie found at index {index}.")