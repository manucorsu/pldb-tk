import asyncio
import platform
from typing import TYPE_CHECKING

from pldb.lang.lang import ExceptionWithLang

from .linux import get_currently_playing_metadata_linux
from .windows import get_currently_playing_metadata_windows

if TYPE_CHECKING:
    from .dclass import CurrentlyPlayingMetadata


def get_currently_playing_metadata() -> CurrentlyPlayingMetadata:
    user_os = platform.system()
    match user_os:
        case "Linux":
            return get_currently_playing_metadata_linux()
        case "Windows":
            return asyncio.run(get_currently_playing_metadata_windows())
        case _:
            raise ExceptionWithLang(
                message_lkey="err_unsupported_platform", after_message=user_os
            )
