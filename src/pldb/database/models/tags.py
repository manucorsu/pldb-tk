from typing import TYPE_CHECKING, Literal

from sqlalchemy import Column, ForeignKey, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base

if TYPE_CHECKING:
    from .songs import Song


song_tags = Table(
    "song_tags",
    Base.metadata,
    Column[int]("song_id", ForeignKey("songs.id"), primary_key=True),
    Column[int]("tag_id", ForeignKey("tags.id"), primary_key=True),
)


class Tag(Base):
    __tablename__: Literal["tags"] = "tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False, unique=True)
    builtin: Mapped[bool] = mapped_column(nullable=False, default=False)
    songs: Mapped[list[Song]] = relationship(
        secondary=song_tags,
        back_populates="tags",
    )
    # Tags that are defined inside the Language dictionaries (lkeys prefixed `tag_`)
    # have builtin=True. The name field will store their lkey and will be translated
    # when displayed.
    # e.g. a Tag with name="tag_classical" and builtin=True will be displayed as
    # "Classical" in English and as "Clásica" in Spanish.
