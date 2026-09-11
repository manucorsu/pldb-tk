# pyright: reportImportCycles=false

import webbrowser
from typing import TYPE_CHECKING, Literal

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ...lang import Language
from ..base import Base

if TYPE_CHECKING:
    from .artists import Artist
    from .songs import Song


class Album(Base):
    __tablename__: Literal["albums"] = "albums"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(nullable=False)
    year: Mapped[int | None] = mapped_column(nullable=True)
    uploaded_manually: Mapped[bool] = mapped_column(nullable=False, default=False)
    note: Mapped[str | None] = mapped_column(nullable=True)
    path_to_picture: Mapped[str | None] = mapped_column(nullable=True)
    url: Mapped[str | None] = mapped_column(nullable=True)

    main_artist_id: Mapped[int] = mapped_column(
        ForeignKey("artists.id"), nullable=False
    )
    main_artist: Mapped[Artist] = relationship(back_populates="albums")
    songs: Mapped[list[Song]] = relationship(
        back_populates="album",
        order_by="Song.disc_number, Song.track_number",
    )

    def get_tags(self, language: Language) -> list[str]:
        """
        Returns a list of tags for this album, translated to the given language.
        It will iterate over all songs and collect all tags, returning them in
        an alphabetically sorted list.
        """
        tags: set[str] = set()
        for song in self.songs:
            for tag in song.tags:
                tag_name = (
                    tag.name if not tag.builtin else language.get_phrase(tag.name)
                )
                tags.add(tag_name)
        return sorted(tags)

    def open_in_browser(self) -> bool:
        """
        Opens the album URL in the browser, returning True if successful.
        If no URL is set or `webbrowser.open` fails, it will return False.
        """
        if self.url:
            return webbrowser.open(self.url)
        return False
