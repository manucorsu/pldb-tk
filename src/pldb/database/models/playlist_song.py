# pyright: reportImportCycles=false
from typing import Any, Literal

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..base import Base


class PlaylistSong(Base):
    __tablename__: Literal["playlist_songs"] = "playlist_songs"

    id: Mapped[int] = mapped_column(primary_key=True)

    playlist_id: Mapped[int] = mapped_column(
        ForeignKey("playlists.id"),
        nullable=False,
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
