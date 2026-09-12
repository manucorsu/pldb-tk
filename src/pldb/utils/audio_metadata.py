import asyncio
import json
import platform
import shutil
import subprocess
from dataclasses import dataclass

from ..utils.maths import microseconds_to_seconds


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

def split_artists(raw: str) -> list[str]:
    """
    Splits by `,` and `&`.
    """
    artists = raw.split(",")
    final_artists: list[str] = []
    for artist in artists:
        final_artists.extend(artist.split("&"))
    return [a.strip() for a in final_artists]

_PLAYERCTL_COMMAND = ["playerctl", "metadata", "--format", 
               '{"player": "{{playerName}}", "title": "{{title}}", "artist": "{{artist}}", "album": "{{album}}", "length": "{{mpris:length}}"}']
        
def _get_currently_playing_metadata_linux() -> CurrentlyPlayingMetadata:
    if shutil.which("playerctl") is None:
        raise RuntimeError("playerctl is not installed.")
    raw: dict[str, str] = json.loads( # pyright: ignore[reportAny]
        subprocess.run(_PLAYERCTL_COMMAND, capture_output=True, text=True).stdout
    )
    artists = split_artists(raw["artist"])
    duration = microseconds_to_seconds(int(raw["length"]))
    return CurrentlyPlayingMetadata(title=raw["title"], artists=artists, album=raw["album"], duration=duration)

async def _get_currently_playing_metadata_windows() -> CurrentlyPlayingMetadata:
    from winsdk.windows.media.control import (
        GlobalSystemMediaTransportControlsSessionManager as MediaManager,
    )
    manager = await MediaManager.request_async()
    mm_session = manager.get_current_session() # As a personal convention, the name "session" is reserved for SQLAlchemy sessions
    if mm_session is None:
        raise RuntimeError("No media session is active.")

    properties = await mm_session.try_get_media_properties_async()

    return CurrentlyPlayingMetadata(
        title=properties.title,
        artists=split_artists(properties.artist),
        album=properties.album_title,
        duration=None
    )
    
def get_currently_playing_metadata() -> CurrentlyPlayingMetadata:
    user_os = platform.system()
    match (user_os):
        case "Linux":
            return _get_currently_playing_metadata_linux()
        case "Windows":
            return asyncio.run(_get_currently_playing_metadata_windows())
        case _:
            raise ValueError(f"Platform '{user_os}' is not supported.")