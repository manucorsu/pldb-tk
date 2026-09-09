# pyright: reportImportCycles=false
from typing import TYPE_CHECKING, Any, Literal

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base

if TYPE_CHECKING:
    from .playlists import Playlist
    from .songs import Song


class PlaylistSong(Base):
    __tablename__: Literal["playlist_songs"] = "playlist_songs"

    id: Mapped[int] = mapped_column(primary_key=True)

    playlist_id: Mapped[int] = mapped_column(
        ForeignKey("playlists.id"),
        nullable=False,
    )
    playlist: Mapped[Playlist] = relationship(
        back_populates="song_links",
    )
    song: Mapped[Song] = relationship(
        back_populates="playlist_links",
    )
    song_id: Mapped[int] = mapped_column(
        ForeignKey("songs.id"),
        nullable=False,
    )

    position: Mapped[int] = mapped_column(nullable=False)
    __table_args__: Any = (  # pyright: ignore[reportExplicitAny, reportAny]
        CheckConstraint(
            "position >= 1",
            name="position_positive",
        ),
        UniqueConstraint(
            "playlist_id",
            "position",
            name="uq_playlist_songs_playlist_position",
        ),
    )
