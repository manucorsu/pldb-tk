from alembic.config import Config as AlembicConfig

from alembic import command

# as a personal convention "Config" is reserved for this app's Config SQLA model
from .engine import database_url


def migrate_database() -> None:
    """
    Upgrades the database schema to the latest version (or initializes it if it doesn't exist).
    """
    config = AlembicConfig("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
