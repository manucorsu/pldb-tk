# pyright: reportImportCycles=false
import webbrowser
from typing import TYPE_CHECKING, Any, Literal, override

from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base

if TYPE_CHECKING:
    from .albums import Album
    from .song_artists import SongArtist


class Artist(Base):
    __tablename__: Literal["artists"] = "artists"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    country_code: Mapped[str | None] = mapped_column(
        String(2), nullable=True
    )  # ISO 3166-1 alpha-2 code

    path_to_picture: Mapped[str | None] = mapped_column(nullable=True)
    url: Mapped[str | None] = mapped_column(nullable=True)

    albums: Mapped[list[Album]] = relationship(
        back_populates="main_artist"
    )  # albums of which this artist is the main artist

    song_links: Mapped[list[SongArtist]] = relationship(
        back_populates="artist",
    )
    __table_args__: Any = (  # pyright: ignore[reportExplicitAny, reportAny]
        CheckConstraint(
            "country_code IS NULL OR length(country_code) = 2",
            name="country_code_length",
        ),
    )

    def open_in_browser(self) -> bool:
        """
        Opens the artist URL in the browser, returning True if successful.
        If no URL is set or `webbrowser.open` fails, it will return False.
        """
        if self.url:
            return webbrowser.open(self.url)
        return False

    @override
    def __str__(self) -> str:
        return self.name
