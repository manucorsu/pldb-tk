lazy from sqlalchemy import delete, func, or_, select
lazy from sqlalchemy.orm import Session

lazy from ..models import Album, Artist, PlaylistSong, Song, SongArtist
lazy from ..models.tags import song_tags


def get_all_artists(session: Session) -> list[Artist]:
    """Return all artists sorted alphabetically by name."""
    return list(session.scalars(select(Artist).order_by(func.lower(Artist.name))).all())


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
    url: str | None = None,
) -> Artist:
    """Insert and return a new artist."""
    artist = Artist(
        name=name,
        country_code=country_code,
        path_to_picture=path_to_picture,
        url=url,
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
    url: str | None = None,
) -> Artist:
    """Update and return an existing artist."""
    artist = session.get(Artist, artist_id)
    if artist is None:
        raise ValueError(f"Artist with id {artist_id} does not exist")
    artist.name = name
    artist.country_code = country_code
    artist.path_to_picture = path_to_picture
    artist.url = url
    session.commit()
    return artist


def delete_artist(session: Session, artist_id: int) -> None:
    """Delete an artist and all songs and albums owned by that artist."""
    artist = session.get(Artist, artist_id)
    if artist is None:
        raise ValueError(f"Artist with id {artist_id} does not exist")

    album_ids = select(Album.id).where(Album.main_artist_id == artist_id)
    artist_song_ids = select(SongArtist.song_id).where(
        SongArtist.artist_id == artist_id
    )
    song_ids = select(Song.id).where(
        or_(Song.album_id.in_(album_ids), Song.id.in_(artist_song_ids))
    )
    affected_song_ids = list(session.scalars(song_ids))

    session.execute(
        delete(PlaylistSong).where(PlaylistSong.song_id.in_(affected_song_ids))
    )
    session.execute(delete(song_tags).where(song_tags.c.song_id.in_(affected_song_ids)))
    session.execute(delete(SongArtist).where(SongArtist.song_id.in_(affected_song_ids)))
    session.execute(delete(Song).where(Song.id.in_(affected_song_ids)))
    session.execute(delete(Album).where(Album.id.in_(album_ids)))
    session.delete(artist)
    session.commit()
