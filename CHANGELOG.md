# Changelog — Vorganize

All notable changes to the vorganize script and its integration with the shared SQLite database.

---

## [Unreleased]

### Added

#### New file: `vorganize/db_store.py`
- **`_get_app()`** — Lazily creates and caches a single Flask application instance pointing at
  `/home/malale/projects/web/toolweb/instance/app.db`. Overrides `Config.SQLALCHEMY_DATABASE_URI`
  **before** `create_app()` runs so that `db.create_all()` creates tables in the correct location.
- **`store_movies_to_db(movies_dict)`** — Batch-inserts movie records. Matches existing records by
  `filename` OR `title` to prevent unique-constraint crashes. Single `commit()` with `rollback()` on failure.
- **`store_shows_to_db(series_dict)`** — Same pattern for shows. Creates a `Show` record per unique
  `series_title`, using a generated `LOCAL_<md5>` imdbID placeholder (the Flask model requires a
  non-null `imdbID`).

#### New file: `migrate_json_to_db.py`
- Standalone one-shot script that reads the old JSON log at
  `/home/malale/test/movie_files/movies.json` (list-of-filenames format), parses title + metadata
  from each filename, and batch-inserts into the shared SQLite database.
- Parsed and migrated **195 movies** on first run.

#### Interactive mode: `vorganize/interactive.py`
- **Unified file list** — Shows, movies, and other videos are flattened into a single table; the user
  sees everything at once instead of only "other" leftovers.
- **`rs ID` / `rs range` / `rs "Series Title"`** — Rename series title for one or more episodes and
  re-categorize them to Show. Supports comma-separated IDs (e.g. `rs 3,4,5`), ranges (e.g. `rs 3-5`),
  and matching by existing series name (e.g. `rs Severance`).
- **`rmult ID,ID,...`** — Batch-rename multiple files in sequence, each prompted individually.
- **`cat s|m|o`** — Re-categorise all currently selected files at once.
- **`sort name` / `sort type`** — Reorder the file table.
- **`ID-ID` range toggling** — `3-5` selects/deselects IDs 3, 4, 5.
- **`ID,ID,...` multiple toggling** — `3,4,5` selects/deselects a comma-separated list.
- Each modify/rename/recategorize logs the new state to the appropriate JSON file via
  `_json_log_entry()`.

#### DB integration: `main.py`
- Calls both `store_movies_to_db(movies)` and `store_shows_to_db(series_dict)` after all file
  operations (moving, renaming) complete — single batch per type.
- In interactive mode, all three data structures (`series_dict`, `movies`, `other_videos`) are
  passed to `handle_inter()` and the returned (potentially modified) dicts are used for moving + DB
  writing.

---

### Changed

#### `main.py` — Rewritten flow
| Before | After |
|---|---|
| Interactive mode only received `other_videos` | Interactive mode receives **all** files (shows, movies, other) |
| `print()` debug line left in | Removed |
| Movies stored as list of tuples | Stored as `{filename: info_dict}` |
| `store_movies_to_db()` called only | Both `store_movies_to_db()` and `store_shows_to_db()` called |
| Imported `store_movies_to_db` only | Imports `store_shows_to_db` as well |

#### `vorganize/interactive.py` — Complete rewrite
| Before | After |
|---|---|
| Dead commented-out code (~150 lines) | Zero dead code |
| Only handled `other_videos` list | Handles all three categories via unified `entries` list |
| `display_menu` showed `(filename, _)` only | `_display_table` shows ID, selection status, type, filename, details |
| Single-file rename only (`r ID`) | `r ID`, `rmult ID,ID,...`, `rs ID` series rename |
| No sorting | `sort name`, `sort type` |
| No batch category | `cat s|m|o` applies category to all selected |
| No range selection | `ID-ID` and `ID,ID,...` supported |
| `_refresh_entry_info` overwrote manual series titles | `_do_rename_series` sets title manually without calling `_refresh_entry_info` |

#### `vorganize/db_store.py` — Rewritten
- Added `store_shows_to_db()` for show records.
- Added `_get_app()` caching so Flask is only created once.
- Changed DB path from `instances/app.db` → `instance/app.db` (singular).

#### `vorganize/organize.py` — Performance
- **Removed `time.sleep(0.5)`** from `move_series()`. Was adding 0.5 s *per episode* (~50 s for 100
  episodes). Moves are now instantaneous.

#### `vorganize/__init__.py`
- Added `store_shows_to_db` to imports and `__all__`.

---

### Fixed

#### `_do_rename_series` (interactive.py)
1. **`_refresh_entry_info` was overwriting user's manual series title** — The function calls
   `extract_series_title(filename, pattern)` which re-parses the filename and returns the
   auto-detected title, stomping whatever the user typed. Fixed by not calling `_refresh_entry_info`;
   instead the season is extracted and `info` is built directly: `"S{season:02d} — {new_title}"`.
2. **`entries[idx]['filename']` crash** — `idx` is a list; you can't use a list as a list index.
   Fixed → `entries[idx[0]]['filename']`.
3. **`print()` instead of `rprint()`** in title-match branch — Rich markup (`[yellow]`) wouldn't
   render. Fixed.

---

### Database

| Detail | Value |
|---|---|
| DB path | `/home/malale/projects/web/toolweb/instance/app.db` |
| Schema | All Flask tables (`movie`, `show`, `movie_api_data`, `show_api_data`, `favorite`, `review`, `user`) |
| Movies migrated | 195 (from old JSON log) |
| Total movies in DB | 214 (195 migrated + 19 pre-existing) |
| Duplicate prevention | Matches `filename` OR `title` before inserting |

### Files changed

```
main.py                  |  115 +++++++----------
vorganize/__init__.py    |    8 +++--
vorganize/db_store.py    |  106 +++++++++++++++++++++++     [NEW]
vorganize/interactive.py |  441 ++++++++++++++++++++++++++++----------
vorganize/organize.py    |    1 -     (removed time.sleep)
migrate_json_to_db.py    |   71 ++++++++++++++++++     [NEW]
CHANGELOG.md             |  107 +++++++++++++++++++++     [NEW]
```
