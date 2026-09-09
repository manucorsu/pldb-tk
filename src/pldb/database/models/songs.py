from typing import TYPE_CHECKING, Any, Literal

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base
from .playlist_song import PlaylistSong
from .song_artists import SongArtist

if TYPE_CHECKING:
    from .albums import Album


class Song(Base):
    __tablename__: Literal["songs"] = "songs"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(nullable=False)
    duration: Mapped[int] = mapped_column(nullable=False)  # in seconds
    note: Mapped[str | None] = mapped_column(nullable=True)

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
    __table_args__: Any = (  # pyright: ignore[reportExplicitAny, reportAny]
        CheckConstraint("duration >= 0", name="duration_nonnegative"),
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
