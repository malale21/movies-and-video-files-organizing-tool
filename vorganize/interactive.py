"""
Interactive video file organizer.
Review, re-categorize, rename, sort — for ALL file types (Shows, Movies, Other).
Then saves results to both JSON and the shared SQLite database.
"""

from pathlib import Path
import os
import sys
import logging
from collections import defaultdict
from .core import extract_series_title, find_subtitle, common_subtitle_exts, parse_movie_filename
from .storage import store_as_json
from .organize import move_series, move_items, move_movies
from .core import movies_json, shows_json, other_videos_json

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

logger = logging.getLogger(__name__)
console = Console()


# ── helpers ──────────────────────────────────────────────────────────

_CAT_LABELS = {'s': 'Show', 'm': 'Movie', 'o': 'Other'}


def _build_entries(series_dict, movies, other_videos):
    """Flatten all categorized data into one unified list of dicts."""
    entries = []
    for series_title, seasons in series_dict.items():
        for season, episodes in seasons.items():
            for filename, subtitle in episodes:
                entries.append({
                    'filename': filename,
                    'subtitle': subtitle,
                    'category': 's',
                    'series_title': series_title,
                    'season': season,
                    'info': f"S{season:02d} — {series_title}",
                })
    for filename, info in movies.items():
        entries.append({
            'filename': filename,
            'subtitle': info.get('subtitle'),
            'category': 'm',
            'series_title': None,
            'season': None,
            'info': info.get('title', ''),
        })
    for filename, subtitle in other_videos:
        entries.append({
            'filename': filename,
            'subtitle': subtitle,
            'category': 'o',
            'series_title': None,
            'season': None,
            'info': '',
        })
    return entries


def _rebuild_data(entries, source):
    """Convert unified entries back into (series_dict, movies, other_videos)."""
    series_dict = defaultdict(lambda: defaultdict(list))
    movies = {}
    other_videos = []
    for e in entries:
        fn = e['filename']
        sub = e['subtitle']
        cat = e['category']
        if cat == 's':
            st = e['series_title'] or 'Unknown Series'
            sn = e['season'] or 1
            series_dict[st][sn].append((fn, sub))
        elif cat == 'm':
            movies[fn] = parse_movie_filename(fn, source)
        else:
            other_videos.append((fn, sub))
    return series_dict, movies, other_videos


def _display_table(entries, selected):
    """Render the interactive selection table via Rich."""
    console.clear()
    table = Table(
        title="🎬 Media Manager — Review All Files",
        title_style="bold magenta",
        header_style="bold cyan",
    )
    table.add_column("ID", justify="right", style="cyan", width=4)
    table.add_column("Sel", justify="center", width=3)
    table.add_column("Type", justify="center", width=5)
    table.add_column("Filename", style="green")
    table.add_column("Details", style="yellow")

    for i, e in enumerate(entries):
        idx = i + 1
        sel = "✔" if idx in selected else "○"
        cat = _CAT_LABELS.get(e['category'], '?')
        table.add_row(str(idx), sel, cat, e['filename'], e['info'])

    console.print(table)
    rprint(Panel(
        "[bold yellow]\t\t+++++++++ Commands +++++++++++[/bold yellow]\n"
        "[cyan]ID[/cyan] --------------— Toggle single selection\n"
        "[cyan]ID,ID,...[/cyan]       — Toggle multiple selections (e.g. [cyan]3,4,5[/cyan])\n"
        "[cyan]all[/cyan] / [cyan]none[/cyan]        — Select / deselect all\n"
        "[cyan]r ID[/cyan]           — Rename file  (e.g. [cyan]r 3[/cyan])\n"
        "[cyan]rs ID[/cyan]          — Rename series title for a file and re-categorize to Show (e.g. [cyan]rs 3[/cyan])\n"
        "[cyan]rmult ID,ID,...[/cyan] — Rename multiple files (e.g. [cyan]rmult 3,4,5[/cyan])\n"
        "[cyan]c ID new_cat[/cyan]   — Change category  (e.g. [cyan]c 3 m[/cyan])\n"
        "[cyan]cat new_cat[/cyan]     — Re-categorise ALL selected  (m / s / o)\n"
        "[cyan]sort name[/cyan]      — Sort by filename\n"
        "[cyan]sort type[/cyan]      — Sort by category\n"
        "[cyan]done[/cyan]           — Finish & process files",
        title="Controls", expand=False, border_style="blue",
    ))


def _do_rename(entries, idx, source, series_pattern):
    e = entries[idx]
    old = e['filename']
    rprint(f"\n[bold yellow]Renaming:[/bold yellow] {old}")
    new = input("New name (extension optional): ").strip()
    if not new:
        return

    ext = Path(old).suffix
    if not Path(new).suffix:
        new += ext

    old_path = Path(source) / old
    new_path = Path(source) / new

    old_sub = e.get('subtitle')
    if old_sub:
        new_sub = Path(new).stem + Path(old_sub).suffix
        try:
            os.rename(Path(source) / old_sub, Path(source) / new_sub)
            e['subtitle'] = new_sub
        except OSError as exc:
            logger.error(f"Subtitle rename failed: {exc}", extra={"indent": 4})

    if old_path.exists():
        try:
            os.rename(old_path, new_path)
            e['filename'] = new
            _refresh_entry_info(e, source)
            rprint("[bold green]✓ Renamed[/bold green]")
        except OSError as exc:
            rprint(f"[red]Error: {exc}[/red]")
    else:
        e['filename'] = new
        _refresh_entry_info(e, source)
        rprint("[yellow]Updated in list (file not on disk)[/yellow]")

    # Log to JSON after rename
    _json_log_entry(e, source)
    input("Press Enter to continue...")

def _do_rename_series(entries, idx, source, series_pattern):
    """Rename series title for one or more files, re-categorize to Show."""
    if not idx:
        return
    # Show first file as reference
    first = entries[idx[0]]
    old_series = first.get('series_title') or Path(first['filename']).stem
    rprint(f"\n[bold yellow]Current series title:[/bold yellow] {old_series}")
    new_series = input("New series title: ").strip()
    if not new_series:
        return

    for i in idx:
        if i < 0 or i >= len(entries):
            rprint(f"[red]Invalid ID: {i+1}[/red]")
            continue
        e = entries[i]
        e['series_title'] = new_series
        if e['category'] != 's':
            e['category'] = 's'
        # Manually extract season from filename — do NOT call _refresh_entry_info
        # because it would overwrite the manually-set series_title.
        result = extract_series_title(e['filename'], series_pattern)
        if result:
            e['season'] = result[1]
        else:
            e['season'] = 1
        e['info'] = f"S{e['season']:02d} — {e['series_title']}"
        _json_log_entry(e, source)
    rprint("[bold green]✓ Series title updated[/bold green]")
    input("Press Enter to continue...")

def _do_recategorize(entries, idx, new_cat, source):
    if new_cat not in ('s', 'm', 'o'):
        rprint(f"[red]Invalid category '{new_cat}'. Use s, m, or o.[/red]")
        return

    e = entries[idx]
    old_cat = e['category']
    if new_cat == old_cat:
        return

    e['category'] = new_cat
    _refresh_entry_info(e, source)
    _json_log_entry(e, source)


def _refresh_entry_info(e, source):
    """Re-parse entry metadata after a rename or category change."""
    fn = e['filename']
    cat = e['category']
    if cat == 's':
        result = extract_series_title(fn, None)
        if result:
            e['series_title'], e['season'] = result
            e['info'] = f"S{e['season']:02d} — {e['series_title']}"
        else:
            e['series_title'] = Path(fn).stem
            e['season'] = 1
            e['info'] = f"S01 — {e['series_title']}"
    elif cat == 'm':
        info = parse_movie_filename(fn, source)
        e['series_title'] = None
        e['season'] = None
        e['info'] = info.get('title', '')
    else:
        e['series_title'] = None
        e['season'] = None
        e['info'] = ''


def _json_log_entry(e, source):
    """Log a single entry to the appropriate JSON file."""
    fn = e['filename']
    cat = e['category']
    sub = e['subtitle']
    if cat == 's':
        st = e['series_title'] or Path(fn).stem
        sn = e['season'] or 1
        store_as_json("s", (st, sn, fn), shows_json, source)
        store_as_json("m", parse_movie_filename(fn, source), movies_json, source)
        store_as_json("o", fn, other_videos_json, source)
    elif cat == 'm':
        info = parse_movie_filename(fn, source)
        store_as_json("m", info, movies_json, source)
    else:
        store_as_json("o", fn, other_videos_json, source)


# ── public API ───────────────────────────────────────────────────────

def handle_inter(source, series_dict, movies, other_videos, dest_dict, series_pattern, common_subtitle_exts):
    """
    Interactive review of ALL detected video files.
    Returns modified (series_dict, movies, other_videos).
    """
    entries = _build_entries(series_dict, movies, other_videos)
    if not entries:
        logger.info("No files to review interactively.", extra={"indent": 0})
        return series_dict, movies, other_videos

    if series_pattern is None:
        from .core import series_pattern

    selected = set()

    while True:
        _display_table(entries, selected)
        cmd = input("\nAction: ").strip().lower()

        if not cmd:
            continue
        if cmd == 'done':
            break
        if cmd == 'all':
            selected = set(range(1, len(entries) + 1))
            continue
        if cmd == 'none':
            selected.clear()
            continue

        # sort name / sort type
        if cmd.startswith('sort '):
            _, field = cmd.split(maxsplit=1)
            if field in ('name', 'filename'):
                entries.sort(key=lambda e: e['filename'].lower())
            elif field in ('type', 'category'):
                entries.sort(key=lambda e: (e['category'], e['filename'].lower()))
            continue

        # cat m|s|o  → batch apply to all selected
        if cmd.startswith('cat '):
            _, new_cat = cmd.split(maxsplit=1)
            if new_cat not in ('s', 'm', 'o'):
                rprint(f"[red]Invalid category '{new_cat}'[/red]")
                input("Press Enter...")
                continue
            changed = 0
            for sel in sorted(selected, reverse=True):
                idx = sel - 1
                if entries[idx]['category'] != new_cat:
                    _do_recategorize(entries, idx, new_cat, source)
                    changed += 1
            rprint(f"[green]✓ {changed} file(s) re-categorised to {new_cat.upper()}[/green]")
            selected.clear()
            input("Press Enter...")
            continue

        # r ID
        if cmd.startswith('r '):
            try:
                idx = int(cmd.split()[1]) - 1
                if 0 <= idx < len(entries):
                    _do_rename(entries, idx, source, series_pattern)
            except (ValueError, IndexError):
                rprint("[red]Usage: r [ID]   (e.g. 'r 3')[/red]")
                input("Press Enter...")
            continue

        # r batch rename like "r 3,4,5" to rename multiple files in sequence
        if cmd.startswith('rmult '):
            try:
                ids = [int(x) - 1 for x in cmd.split()[1].split(',')]
                for idx in ids:
                    if 0 <= idx < len(entries):
                        _do_rename(entries, idx, source, series_pattern)
            except (ValueError, IndexError):
                rprint("[red]Usage: rmult [ID,ID,...]   (e.g. 'rmult 3,4,5')[/red]")
                input("Press Enter...")
            continue
        
        # rename series title for a file and re-categorize to Show (if not already) like "rs 13-20" to rename multiple files in sequence
        if cmd.startswith('rs '):
            try:
                # if the user passes a range like "rs 3-5", expand it to "3,4,5"
                if '-' in cmd:
                    start, end = cmd.split()[1].split('-')
                    ids = range(int(start) - 1, int(end))
                # if the user passes the old series title like this "rs Old Series Title", find all matching entries and rename them
                elif not cmd.split()[1].isdigit():
                    old_title = cmd.split(' ', 1)[1].strip().lower()
                    rprint(f"Looking for series title matches for: [yellow]{old_title}[/yellow]")

                    ids = [i for i, e in enumerate(entries) if e.get('category') == 's' and (e.get('series_title', '').lower() == old_title)]
                    if not ids:
                        rprint(f"[red]No entries found with series title matching '{old_title}'[/red]")
                        input("Press Enter...")
                        continue
                    rprint(f"Found {len(ids)} matching entries:")
                    for ei in ids:
                        if ei + 1 not in selected:
                            selected.add(ei + 1)
                        rprint(f"  {ei+1}. {entries[ei].get('series_title', '')} — {entries[ei]['filename']}")
                    # Don't auto-call _do_rename_series here — let user see & confirm
                    input("Press Enter to rename these files...")
                else:
                    ids = [int(x) - 1 for x in cmd.split()[1].split(',')]

                _do_rename_series(entries, ids, source, series_pattern)
                
            except (ValueError, IndexError):
                rprint("[red]Usage: rs [ID,ID,...]   (e.g. 'rs 3,4,5')[/red]")
                input("Press Enter...")
            continue


        # c ID new_cat
        if cmd.startswith('c '):
            parts = cmd.split()
            if len(parts) == 3:
                try:
                    idx = int(parts[1]) - 1
                    if 0 <= idx < len(entries):
                        _do_recategorize(entries, idx, parts[2], source)
                        rprint(f"[green]✓ File {parts[1]} → {parts[2].upper()}[/green]")
                except (ValueError, IndexError):
                    rprint("[red]Usage: c [ID] [s|m|o]   (e.g. 'c 3 m')[/red]")
                input("Press Enter...")
            else:
                rprint("[red]Usage: c [ID] [s|m|o][/red]")
                input("Press Enter...")
            continue

        # Toggle single
        if cmd.isdigit():
            val = int(cmd)
            if 1 <= val <= len(entries):
                if val in selected:
                    selected.remove(val)
                else:
                    selected.add(val)
            continue
        # Check if the user gives range like "3-5" to toggle multiple
        if '-' in cmd:
            try:
                start, end = map(int, cmd.split('-'))
                for val in range(start, end + 1):
                    if 1 <= val <= len(entries):
                        if val in selected:
                            selected.remove(val)
                        else:
                            selected.add(val)
            except ValueError:
                rprint("[red]Invalid range format. Use 'start-end' (e.g. '3-5')[/red]")
                input("Press Enter...")
            continue
        # check if user gives a command like "3,4,5,5,6" to toggle multiple
        if all(part.isdigit() for part in cmd.split(',')):
            for part in cmd.split(','):
                val = int(part)
                if 1 <= val <= len(entries):
                    if val in selected:
                        selected.remove(val)
                    else:
                        selected.add(val)
            continue

        rprint(f"[red]Unknown command: {cmd}[/red]")
        input("Press Enter...")

    logger.info(
        f"Interactive review complete. {len(selected)} file(s) selected.",
        extra={"indent": 0},
    )
    return _rebuild_data(entries, source)
