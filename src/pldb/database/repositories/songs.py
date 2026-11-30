from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from ..models import PlaylistSong, Song, SongArtist
from ..models.tags import Tag, song_tags


def get_all_songs_set(session: Session) -> set[Song]:
    """
    Returns a set of all the songs in the database.

    Useful for comparing against other sets of songs
    (such as `Playlist.get_songs_set()` outputs)
    """
    return set(
        session.scalars(
            select(Song).options(
                selectinload(Song.album),
                selectinload(Song.artist_links).selectinload(SongArtist.artist),
                selectinload(Song.tags),
            )
        ).all()
    )


def create_song(
    session: Session,
    album_id: int,
    title: str,
    duration: int,
    note: str | None,
    disc_number: int,
    track_number: int,
    language: str | None = None,
) -> Song:
    song = Song(
        album_id=album_id,
        title=title,
        duration=duration,
        note=note,
        disc_number=disc_number,
        track_number=track_number,
        language=language,
    )
    session.add(song)
    session.commit()
    return song


def update_song(
    session: Session,
    song_id: int,
    title: str,
    duration: int,
    note: str | None,
    disc_number: int,
    track_number: int,
    language: str | None = None,
) -> Song:
    song = session.get(Song, song_id)
    if song is None:
        raise ValueError(f"Song with id {song_id} does not exist")
    song.title = title
    song.duration = duration
    song.note = note
    song.disc_number = disc_number
    song.track_number = track_number
    song.language = language
    session.commit()
    return song


def update_song_artists_and_tags(
    session: Session,
    song_id: int,
    artist_ids: list[int],
    tag_ids: list[int],
) -> None:
    """Replace the artists and tags assigned to a song."""
    song = session.get(Song, song_id)
    if song is None:
        raise ValueError(f"Song with id {song_id} does not exist")
    session.execute(delete(SongArtist).where(SongArtist.song_id == song_id))
    session.add_all(
        SongArtist(song_id=song_id, artist_id=artist_id, position=position)
        for position, artist_id in enumerate(artist_ids)
    )
    song.tags = list(session.scalars(select(Tag).where(Tag.id.in_(tag_ids))))
    session.commit()


def delete_song(session: Session, song_id: int) -> None:
    song = session.get(Song, song_id)
    if song is None:
        return
    session.execute(delete(PlaylistSong).where(PlaylistSong.song_id == song_id))
    session.execute(delete(song_tags).where(song_tags.c.song_id == song_id))
    session.execute(delete(SongArtist).where(SongArtist.song_id == song_id))
    session.delete(song)
    session.commit()
