from alembic.config import Config as AlembicConfig
from sqlalchemy import delete
from sqlalchemy.orm import Session

from alembic import command

from ..lang import Language

# as a personal convention "Config" is reserved for this app's Config SQLA model
from .engine import database_url, engine
from .models.tags import Tag, song_tags


def _setup_db() -> None:
    """
    Does the initial database setup (that isn't done by alembic in
    the migrations module).

    At the time of writing that is only INSERTing the builtin tags
    in the tags table.
    """
    builtin_tags = set(Language.get_all_builtin_tags())
    with Session(engine) as session:
        existing_builtin_tags: set[str] = {
            t.name for t in session.query(Tag).filter(Tag.builtin == True).all()
        }
        stale_builtin_tags = existing_builtin_tags - builtin_tags
        if stale_builtin_tags:
            stale_tag_ids = session.query(Tag.id).filter(
                Tag.builtin == True, Tag.name.in_(stale_builtin_tags)
            )
            session.execute(
                delete(song_tags).where(song_tags.c.tag_id.in_(stale_tag_ids))
            )
            session.query(Tag).filter(
                Tag.builtin == True, Tag.name.in_(stale_builtin_tags)
            ).delete(synchronize_session=False)
        new_tags: list[Tag] = []
        for builtin_tag in builtin_tags:
            if builtin_tag not in existing_builtin_tags:
                new_tags.append(
                    Tag(
                        name=builtin_tag,
                        builtin=True,
                    )
                )
        session.add_all(new_tags)
        session.commit()


def migrate_database() -> None:
    """
    Upgrades the database schema to the latest version (or initializes it if it doesn't exist).

    Then runs `_setup_db()` to ensure the database is in the correct state (e.g. with all builtin tags present).
    """
    config = AlembicConfig("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")

    _setup_db()
