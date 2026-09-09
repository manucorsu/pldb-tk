# pyright: reportImportCycles=false

from typing import TYPE_CHECKING, Literal

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base

if TYPE_CHECKING:
    from .artists import Artist
    from .songs import Song


class Album(Base):
    __tablename__: Literal["albums"] = "albums"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    year: Mapped[int | None] = mapped_column(nullable=True)
    uploaded_manually: Mapped[bool] = mapped_column(nullable=False, default=False)
    note: Mapped[str | None] = mapped_column(nullable=True)

    main_artist_id: Mapped[int] = mapped_column(
        ForeignKey("artists.id"), nullable=False
    )
    main_artist: Mapped[Artist] = relationship(back_populates="albums")
    songs: Mapped[list[Song]] = relationship(
        back_populates="album",
        order_by="Song.disc_number, Song.track_number",
    )
