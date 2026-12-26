from .database.migrations import migrate_database
from .gui.views import MainWindow


def _set_windows_app_user_model_id() -> None:
    """Give Windows a stable identity for taskbar grouping and icon lookup."""
    import sys

    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("manucorsu.pldb")


def main() -> None:
    """
    App entrypoint.
    """
    _set_windows_app_user_model_id()
    migrate_database()
    root = MainWindow()
    root.mainloop()
