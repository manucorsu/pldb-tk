from .database.migrations import migrate_database
from .gui.views import MainWindow


def main() -> None:
    """
    App entrypoint.
    """
    migrate_database()
    root = MainWindow()
    root.mainloop()
