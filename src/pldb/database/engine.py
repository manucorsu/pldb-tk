from pathlib import Path

from platformdirs import user_data_dir
from sqlalchemy import create_engine

from ..constants import APP_AUTHOR, APP_NAME


def get_database_path() -> Path:
    """
    Returns the path to the database file.
    Creates the database file if it doesn't exist.
    """
    data_dir = Path(user_data_dir(appname=APP_NAME, appauthor=APP_AUTHOR["abbr"]))
    data_dir.mkdir(parents=True, exist_ok=True)

    return data_dir / "pl.db"


database_url = f"sqlite:///{get_database_path()}"
engine = create_engine(database_url, echo=True)
