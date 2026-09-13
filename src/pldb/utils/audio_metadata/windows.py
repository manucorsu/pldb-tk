# pyright: basic
from ...lang import ExceptionWithLang
from ..fmt import split_artists
from .dclass import CurrentlyPlayingMetadata


async def get_currently_playing_metadata_windows() -> CurrentlyPlayingMetadata:
    from winsdk.windows.media.control import (  # pyright: ignore[reportMissingImports]
        GlobalSystemMediaTransportControlsSessionManager as MediaManager,
    )

    manager = await MediaManager.request_async()
    mm_session = manager.get_current_session()
    # As a personal convention, the name "session" is reserved for SQLAlchemy sessions
    if mm_session is None:
        raise ExceptionWithLang("err_no_media_session")

    properties = await mm_session.try_get_media_properties_async()

    return CurrentlyPlayingMetadata(
        title=properties.title,
        artists=split_artists(properties.artist),
        album=properties.album_title,
        duration=None,  # Windows doesn't provide this cleanly
    )
