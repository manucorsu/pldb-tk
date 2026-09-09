# pyright: reportImportCycles=false

from typing import TYPE_CHECKING, Any, Literal

from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base

if TYPE_CHECKING:
    from .artists import Artist
    from .songs import Song


class SongArtist(Base):
    __tablename__: Literal["song_artists"] = "song_artists"

    song_id: Mapped[int] = mapped_column(
        ForeignKey("songs.id"),
        primary_key=True,
    )
    artist_id: Mapped[int] = mapped_column(
        ForeignKey("artists.id"),
        primary_key=True,
    )
    position: Mapped[int] = mapped_column(nullable=False)

    song: Mapped[Song] = relationship(back_populates="artist_links")
    artist: Mapped[Artist] = relationship(back_populates="song_links")

    __table_args__: Any = (  # pyright: ignore[reportAny, reportExplicitAny]
        CheckConstraint("position >= 0", name="position_nonnegative"),
    )
