from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Artist


def get_all_artists(session: Session) -> list[Artist]:
    """Return all artists sorted alphabetically by name."""
    return list(session.scalars(select(Artist).order_by(Artist.name)).all())


def artist_name_exists(
    session: Session,
    name: str,
    exclude_artist_id: int | None = None,
) -> bool:
    """Return whether an artist with the given name already exists."""
    artists = session.scalars(select(Artist)).all()
    folded_name = name.casefold()
    return any(
        artist.id != exclude_artist_id and artist.name.casefold() == folded_name
        for artist in artists
    )


def create_artist(
    session: Session,
    name: str,
    country_code: str | None,
    path_to_picture: str | None = None,
) -> Artist:
    """Insert and return a new artist."""
    artist = Artist(
        name=name,
        country_code=country_code,
        path_to_picture=path_to_picture,
    )
    session.add(artist)
    session.commit()
    return artist


def update_artist(
    session: Session,
    artist_id: int,
    name: str,
    country_code: str | None,
    path_to_picture: str | None = None,
) -> Artist:
    """Update and return an existing artist."""
    artist = session.get(Artist, artist_id)
    if artist is None:
        raise ValueError(f"Artist with id {artist_id} does not exist")
    artist.name = name
    artist.country_code = country_code
    artist.path_to_picture = path_to_picture
    session.commit()
    return artist
