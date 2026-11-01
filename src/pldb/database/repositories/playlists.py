from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from ..models import Playlist, PlaylistSong, Song, SongArtist


def get_all_playlists(session: Session) -> list[Playlist]:
    return list(session.scalars(select(Playlist).order_by(Playlist.title)).all())


def get_playlist(session: Session, playlist_id: int) -> Playlist | None:
    return session.scalar(
        select(Playlist)
        .where(Playlist.id == playlist_id)
        .options(
            selectinload(Playlist.song_links)
            .selectinload(PlaylistSong.song)
            .selectinload(Song.album),
            selectinload(Playlist.song_links)
            .selectinload(PlaylistSong.song)
            .selectinload(Song.artist_links)
            .selectinload(SongArtist.artist),
            selectinload(Playlist.song_links)
            .selectinload(PlaylistSong.song)
            .selectinload(Song.tags),
        )
    )


def get_all_songs(session: Session) -> list[Song]:
    return list(
        session.scalars(
            select(Song).options(selectinload(Song.album)).order_by(Song.title)
        ).all()
    )


def create_playlist(session: Session, title: str, description: str) -> Playlist:
    playlist = Playlist(title=title, description=description)
    session.add(playlist)
    session.commit()
    return playlist


def update_playlist(
    session: Session, playlist_id: int, title: str, description: str
) -> Playlist:
    playlist = session.get(Playlist, playlist_id)
    if playlist is None:
        raise ValueError(f"Playlist with id {playlist_id} does not exist")
    playlist.title = title
    playlist.description = description
    session.commit()
    return playlist


def delete_playlist(session: Session, playlist_id: int) -> None:
    playlist = session.get(Playlist, playlist_id)
    if playlist is None:
        raise ValueError(f"Playlist with id {playlist_id} does not exist")
    session.execute(delete(PlaylistSong).where(PlaylistSong.playlist_id == playlist_id))
    session.delete(playlist)
    session.commit()


def add_song(session: Session, playlist_id: int, song_id: int) -> None:
    if session.scalar(
        select(PlaylistSong).where(
            PlaylistSong.playlist_id == playlist_id,
            PlaylistSong.song_id == song_id,
        )
    ):
        return
    last_position = (
        session.scalar(
            select(PlaylistSong.position)
            .where(PlaylistSong.playlist_id == playlist_id)
            .order_by(PlaylistSong.position.desc())
            .limit(1)
        )
        or 0
    )
    session.add(
        PlaylistSong(
            playlist_id=playlist_id,
            song_id=song_id,
            position=last_position + 1,
        )
    )
    session.commit()


def remove_song(session: Session, link_id: int) -> None:
    link = session.get(PlaylistSong, link_id)
    if link is None:
        return
    playlist_id = link.playlist_id
    session.delete(link)
    session.flush()
    _renumber(session, playlist_id)
    session.commit()


def move_song(session: Session, playlist_id: int, link_id: int, offset: int) -> None:
    playlist = get_playlist(session, playlist_id)
    if playlist is None:
        return
    links = playlist.song_links
    current_index = next(
        (index for index, link in enumerate(links) if link.id == link_id), None
    )
    if current_index is None:
        return
    new_index = current_index + offset
    if not 0 <= new_index < len(links):
        return
    links[current_index], links[new_index] = links[new_index], links[current_index]
    _assign_positions(session, links)
    session.commit()


def _renumber(session: Session, playlist_id: int) -> None:
    playlist = get_playlist(session, playlist_id)
    if playlist is not None:
        _assign_positions(session, playlist.song_links)


def _assign_positions(session: Session, links: list[PlaylistSong]) -> None:
    for index, link in enumerate(links, start=1):
        link.position = 1_000_000 + index
    session.flush()
    for index, link in enumerate(links, start=1):
        link.position = index
