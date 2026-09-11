from dataclasses import dataclass
import platform 
import shutil
import json
import subprocess

from ..utils.maths import microseconds_to_seconds

@dataclass
class CurrentlyPlayingMetadata:
    title: str
    artists: list[str]
    album: str
    duration: int # IN SECONDS. if getting from playerctl, we need to convert from microseconds

def _split_artists(raw: str) -> list[str]:
    """
    Splits by `,` and `&` and returns a list of artists.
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
    artists = _split_artists(raw["artist"])
    duration = microseconds_to_seconds(int(raw["length"]))
    return CurrentlyPlayingMetadata(title=raw["title"], artists=artists, album=raw["album"], duration=duration)

def _get_currently_playing_metadata_windows() -> CurrentlyPlayingMetadata:
    
    
def get_currently_playing_metadata() -> CurrentlyPlayingMetadata:
    user_os = platform.system()
    match (user_os):
        case "Linux":
            return _get_currently_playing_metadata_linux()
        case "Windows":
            raise NotImplementedError("Windows support not yet implemented.")
        case _:
            raise ValueError(f"Platform '{user_os}' is not supported.")