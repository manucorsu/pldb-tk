"""
Provides the CurrentlyPlayingMetadata class, to avoid circular imports.
"""

from dataclasses import dataclass


@dataclass
class CurrentlyPlayingMetadata:
    title: str
    artists: list[str]
    album: str
    duration: int | None
    # duration must be IN SECONDS.
    # if getting from playerctl, we need to convert
    # from microseconds. Windows support is very
    # clunky so we just return None
