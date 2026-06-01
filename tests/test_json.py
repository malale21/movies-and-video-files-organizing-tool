import json

json_file = "/home/malale/.local/movies_script/movies.json"


with open(json_file, "r") as f:
    file = f.read()
    data = json.loads(file)

# for keys in data:
#     for kye in data[keys]:
# print(kye["title"])
movies = data.get("movies")
# print(movies.get("the_fast_and_the_furious_2001_phonofilm.mkv").get("title"))
for keys in movies:
    title = movies.get(keys).get("title")
    title_dict = {title: movies.get(keys)}
    print(title_dict)
