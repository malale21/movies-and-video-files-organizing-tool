"""Batch store processed movie and show metadata into the shared Flask SQLite database."""

import os
import logging
import hashlib
from pathlib import Path

logger = logging.getLogger(__name__)

#use the .env file
from dotenv import load_dotenv
load_dotenv()

FLASK_DB_PATH = Path(os.getenv('FLASK_DB_PATH'))
_DB_URI = os.getenv('_DB_URI')
print(_DB_URI)
print(FLASK_DB_PATH)

def _get_app():
    """Create and cache the Flask application once for all DB operations."""
    if not hasattr(_get_app, '_app'):
        FLASK_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        from app.config.config import Config
        Config.SQLALCHEMY_DATABASE_URI = _DB_URI
        from app import create_app
        _get_app._app = create_app()
        _get_app._app.config['SQLALCHEMY_DATABASE_URI'] = _DB_URI
    return _get_app._app


def store_movies_to_db(movies_dict):
    """Batch-insert movie records. Skips existing (matched by filename or title)."""
    if not movies_dict:
        return

    app = _get_app()
    from app.extensions import db
    from app.models.movies import Movie

    with app.app_context():
        new_count = 0
        for filename, info in movies_dict.items():
            title = info.get('title', 'N/A')
            subtitle = info.get('subtitle')
            year = info.get('year')
            metadata = info.get('metadata', {})

            existing = Movie.query.filter(
                (Movie.filename == filename) | (Movie.title == title)
            ).first()

            if not existing:
                movie = Movie(
                    title=title,
                    filename=filename,
                    year=year,
                    subtitle=subtitle,
                    resolution=metadata.get('resolution'),
                    source=metadata.get('source'),
                    codec=metadata.get('codec'),
                )
                db.session.add(movie)
                new_count += 1   
            
            # If the movie already exists but we found a subtitle, update the record to include it
            if subtitle:
                # commit subtitle to the database for existing entries as well
                existing = Movie.query.filter(
                    (Movie.filename == filename) | (Movie.title == title)
                ).first()
                if existing and not existing.subtitle:
                    existing.subtitle = subtitle
                    db.session.add(existing)
                    new_count += 1

        if new_count > 0:
            try:
                db.session.commit()
                logger.info(
                    f"Database: Stored {new_count} new movie(s)",
                    extra={"indent": 0},
                )
            except Exception as e:
                db.session.rollback()
                logger.error(
                    f"Database: Failed to write movies: {e}",
                    extra={"indent": 0},
                )
        else:
            logger.info(
                "Database: No new movies to store (all records already exist)",
                extra={"indent": 0},
            )


def store_shows_to_db(series_dict):
    """Batch-insert show records for each unique series title.
    Skips existing shows (matched by name or local_name).
    """
    if not series_dict:
        return

    app = _get_app()
    from app.extensions import db
    from app.models.shows import Show

    with app.app_context():
        new_count = 0
        for series_title in series_dict:
            existing = Show.query.filter(
                (Show.name == series_title) | (Show.local_name == series_title)
            ).first()

            if not existing:
                imdb_id = f"LOCAL_{hashlib.md5(series_title.encode()).hexdigest()[:12]}"
                show = Show(
                    name=series_title,
                    local_name=series_title,
                    imdbID=imdb_id,
                )
                db.session.add(show)
                new_count += 1

        if new_count > 0:
            try:
                db.session.commit()
                logger.info(
                    f"Database: Stored {new_count} new show(s)",
                    extra={"indent": 0},
                )
            except Exception as e:
                db.session.rollback()
                logger.error(
                    f"Database: Failed to write shows: {e}",
                    extra={"indent": 0},
                )
        else:
            logger.info(
                "Database: No new shows to store (all records already exist)",
                extra={"indent": 0},
            )
