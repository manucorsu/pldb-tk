lazy import logging
lazy import shutil
lazy import tempfile
lazy import time
lazy from pathlib import Path

lazy from ...constants import APP_NAME

_GRAPH_SESSION_PREFIX = "graph-session-"
_GRAPH_SESSION_RETENTION_SECONDS = 7 * 24 * 60 * 60
_graph_session_directory: Path | None = None


def initialize_graph_html_storage() -> None:
    global _graph_session_directory

    if _graph_session_directory is not None:
        return

    storage_directory = Path(tempfile.gettempdir()) / APP_NAME / "graphs"
    storage_directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if storage_directory.is_symlink() or not storage_directory.is_dir():
        raise RuntimeError(f"Unsafe graph temp directory: {storage_directory}")

    stale_before = time.time() - _GRAPH_SESSION_RETENTION_SECONDS
    for entry in storage_directory.iterdir():
        if (
            entry.name.startswith(_GRAPH_SESSION_PREFIX)
            and not entry.is_symlink()
            and entry.is_dir()
            and entry.stat().st_mtime < stale_before
        ):
            shutil.rmtree(entry)

    _graph_session_directory = Path(
        tempfile.mkdtemp(prefix=_GRAPH_SESSION_PREFIX, dir=storage_directory)
    )


def create_graph_html_file(html_bytes: bytes) -> Path:
    if _graph_session_directory is None:
        initialize_graph_html_storage()

    assert _graph_session_directory is not None
    with tempfile.NamedTemporaryFile(
        mode="wb",
        suffix=".html",
        prefix="graph-",
        dir=_graph_session_directory,
        delete=False,
    ) as file:
        file.write(html_bytes)
        path = Path(file.name)
        logger = logging.getLogger(__name__)
        logger.info(f"Wrote graph HTML to {path}")
        return path
