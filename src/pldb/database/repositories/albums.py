from sqlalchemy import delete, func, nulls_last, select
from sqlalchemy.orm import Session, selectinload

from ..models import Album, Artist, PlaylistSong, Song, SongArtist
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
            selectinload(Album.songs).selectinload(Song.album),
            selectinload(Album.songs)
            .selectinload(Song.artist_links)
            .selectinload(SongArtist.artist),
            selectinload(Album.songs).selectinload(Song.tags),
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
