import json
import shutil
import subprocess

from pldb.lang.lang import ExceptionWithLang

from ...utils.audio_metadata.dclass import CurrentlyPlayingMetadata
from ...utils.fmt import split_artists
from ...utils.maths import microseconds_to_seconds

_PLAYERCTL_COMMAND = [
    "playerctl",
    "metadata",
    "--format",
    '{"player": "{{playerName}}", "title": "{{title}}", "artist": "{{artist}}", "album": "{{album}}", "length": "{{mpris:length}}"}',
]


def get_currently_playing_metadata_linux() -> CurrentlyPlayingMetadata:
    if shutil.which("playerctl") is None:
        raise ExceptionWithLang("err_install_playerctl")
    try:
        raw: dict[str, str] = json.loads(  # pyright: ignore[reportAny]
            subprocess.run(
                _PLAYERCTL_COMMAND, capture_output=True, text=True, check=False
            ).stdout
        )
    except json.JSONDecodeError as ex:
        raise ExceptionWithLang(
            message_lkey="err_playerctl_loads_failed", after_message=f"\n{ex}"
        )
    artists = split_artists(raw["artist"])
    duration = microseconds_to_seconds(int(raw["length"]))
    return CurrentlyPlayingMetadata(
        title=raw["title"], artists=artists, album=raw["album"], duration=duration
    )
