from sqlalchemy import delete, func, nulls_last, select
from sqlalchemy.orm import Session, selectinload

from ..models import Album, Artist, PlaylistSong, Song, SongArtist, Tag
from ..models.tags import song_tags


def get_all_albums(session: Session) -> list[Album]:
    return list(
        session.scalars(
            select(Album)
            .join(Album.main_artist)
            .options(selectinload(Album.main_artist))
            .order_by(
                nulls_last(Album.year),
                func.lower(Artist.name),
                func.lower(Album.title),
            )
        ).all()
    )


def get_album(session: Session, album_id: int) -> Album | None:
    return session.scalar(
        select(Album)
        .where(Album.id == album_id)
        .options(
            selectinload(Album.main_artist),
            selectinload(Album.songs)
            .selectinload(Song.artist_links)
            .selectinload(SongArtist.artist),
        )
    )


def create_album(
    session: Session,
    title: str,
    main_artist_id: int,
    year: int | None,
    note: str | None,
    uploaded_manually: bool,
    path_to_picture: str | None,
    url: str | None,
) -> Album:
    album = Album(
        title=title,
        main_artist_id=main_artist_id,
        year=year,
        note=note,
        uploaded_manually=uploaded_manually,
        path_to_picture=path_to_picture,
        url=url,
    )
    session.add(album)
    session.commit()
    return album


def update_album(
    session: Session,
    album_id: int,
    title: str,
    main_artist_id: int,
    year: int | None,
    note: str | None,
    uploaded_manually: bool,
    path_to_picture: str | None,
    url: str | None,
) -> Album:
    album = session.get(Album, album_id)
    if album is None:
        raise ValueError(f"Album with id {album_id} does not exist")
    album.title = title
    album.main_artist_id = main_artist_id
    album.year = year
    album.note = note
    album.uploaded_manually = uploaded_manually
    album.path_to_picture = path_to_picture
    album.url = url
    session.commit()
    return album


def delete_album(session: Session, album_id: int) -> None:
    album = session.get(Album, album_id)
    if album is None:
        raise ValueError(f"Album with id {album_id} does not exist")
    song_ids = list(session.scalars(select(Song.id).where(Song.album_id == album_id)))
    session.execute(delete(PlaylistSong).where(PlaylistSong.song_id.in_(song_ids)))
    session.execute(delete(song_tags).where(song_tags.c.song_id.in_(song_ids)))
    session.execute(delete(SongArtist).where(SongArtist.song_id.in_(song_ids)))
    session.execute(delete(Song).where(Song.id.in_(song_ids)))
    session.delete(album)
    session.commit()


def create_song(
    session: Session,
    album_id: int,
    title: str,
    duration: int,
    note: str | None,
    disc_number: int,
    track_number: int,
) -> Song:
    song = Song(
        album_id=album_id,
        title=title,
        duration=duration,
        note=note,
        disc_number=disc_number,
        track_number=track_number,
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
) -> Song:
    song = session.get(Song, song_id)
    if song is None:
        raise ValueError(f"Song with id {song_id} does not exist")
    song.title = title
    song.duration = duration
    song.note = note
    song.disc_number = disc_number
    song.track_number = track_number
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
    session.query(SongArtist).filter(SongArtist.song_id == song_id).delete(
        synchronize_session=False
    )
    session.add_all(
        SongArtist(song_id=song_id, artist_id=artist_id, position=position)
        for position, artist_id in enumerate(artist_ids)
    )
    song.tags = list(session.query(Tag).filter(Tag.id.in_(tag_ids)).all())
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
