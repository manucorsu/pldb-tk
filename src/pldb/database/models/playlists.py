from typing import TYPE_CHECKING, Literal, override

from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base
from .playlist_song import PlaylistSong

if TYPE_CHECKING:
    from .songs import Song


class Playlist(Base):
    __tablename__: Literal["playlists"] = "playlists"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(nullable=False)
    description: Mapped[str] = mapped_column(nullable=False)
    song_links: Mapped[list[PlaylistSong]] = relationship(
        back_populates="playlist",
        order_by="PlaylistSong.position",
    )

    @override
    def __str__(self) -> str:
        return self.title

    def get_songs_set(self) -> set[Song]:
        """
        Returns a set of all the songs in the playlist.
        """
        return {link.song for link in self.song_links}
