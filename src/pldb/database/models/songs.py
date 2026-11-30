# pyright: reportImportCycles=false

import webbrowser
from typing import TYPE_CHECKING, Any, Literal

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ...utils.fmt import format_split_duration
from ...utils.maths import split_duration
from ..base import Base
from .playlist_song import PlaylistSong
from .song_artists import SongArtist

if TYPE_CHECKING:
    from .albums import Album
    from .artists import Artist
    from .tags import Tag


class Song(Base):
    __tablename__: Literal["songs"] = "songs"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(nullable=False)
    duration: Mapped[int] = mapped_column(nullable=False)  # in seconds
    note: Mapped[str | None] = mapped_column(nullable=True)
    url: Mapped[str | None] = mapped_column(nullable=True)

    album_id: Mapped[int] = mapped_column(ForeignKey("albums.id"), nullable=False)
    album: Mapped[Album] = relationship(back_populates="songs")

    disc_number: Mapped[int] = mapped_column(nullable=False, default=1)
    track_number: Mapped[int] = mapped_column(nullable=False)
    artist_links: Mapped[list[SongArtist]] = relationship(
        back_populates="song", order_by="SongArtist.position"
    )
    playlist_links: Mapped[list[PlaylistSong]] = relationship(
        back_populates="song",
    )
    tags: Mapped[list[Tag]] = relationship(
        secondary="song_tags",
        back_populates="songs",
    )

    language: Mapped[str | None] = mapped_column(nullable=True, default=None)

    __table_args__: Any = (  # pyright: ignore[reportExplicitAny, reportAny]
        CheckConstraint("duration > 0", name="duration_positive"),
        CheckConstraint(
            "disc_number >= 1",
            name="disc_number_positive",
        ),
        CheckConstraint(
            "track_number >= 1",
            name="track_number_positive",
        ),
        UniqueConstraint(
            "album_id",
            "disc_number",
            "track_number",
            name="uq_songs_album_disc_track",
        ),
    )

    def open_in_browser(self) -> bool:
        """
        Opens the song URL in the browser, returning True if successful.
        If no URL is set or `webbrowser.open` fails, it will return False.
        """
        if self.url:
            return webbrowser.open(self.url)
        return False

    def get_formatted_duration(self) -> str:
        mm, ss = split_duration(self.duration, "mm:ss")
        return format_split_duration(0, mm, ss)

    def get_artists(self) -> list[Artist]:
        """
        Returns the list of artists for this song, sorted by position.
        """
        artists_dict: dict[int, Artist] = {}
        for arl in self.artist_links:
            artists_dict[arl.position] = arl.artist
        artists_dict = dict(sorted(artists_dict.items()))
        return list(artists_dict.values())

    def get_artists_strs(self) -> list[str]:
        """
        Returns a list of the names of the artists for this song, sorted by position.
        """
        return [artist.name for artist in self.get_artists()]
