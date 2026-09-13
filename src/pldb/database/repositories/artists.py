from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Artist


def get_all_artists(session: Session) -> list[Artist]:
    """Return all artists sorted alphabetically by name."""
    return list(session.scalars(select(Artist).order_by(Artist.name)).all())


def artist_name_exists(session: Session, name: str) -> bool:
    """Return whether an artist with the given name already exists."""
    existing_names = session.scalars(select(Artist.name)).all()
    folded_name = name.casefold()
    return any(
        existing_name.casefold() == folded_name for existing_name in existing_names
    )


def create_artist(
    session: Session,
    name: str,
    country_code: str | None,
) -> Artist:
    """Insert and return a new artist."""
    artist = Artist(name=name, country_code=country_code)
    session.add(artist)
    session.commit()
    return artist
