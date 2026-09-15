from pathlib import Path

from platformdirs import user_data_dir
from sqlalchemy import Engine, create_engine, delete
from sqlalchemy.orm import Session

from pldb.database.models import Tag
from pldb.database.models.tags import song_tags
from pldb.lang import Language


def get_database_path() -> Path:
    """
    Returns the path to the database file.
    Creates the database file if it doesn't exist.
    """
    data_dir = Path(user_data_dir("pldb"))
    data_dir.mkdir(parents=True, exist_ok=True)

    return data_dir / "pl.db"


database_url = f"sqlite:///{get_database_path()}"
_engine = create_engine(database_url, echo=True)
_did_setup = False


def _setup_db() -> None:
    """
    Does the initial database setup (that isn't done by alembic in
    the migrations module).

    At the time of writing that is only INSERTing the builtin tags
    in the tags table.
    """
    builtin_tags = set(Language.get_all_builtin_tags())
    with (
        Session(_engine) as session
    ):  # can't use make_session or get_engine here, would make them infinitely recursive!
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
        _did_setup = True


def get_engine() -> Engine:
    if not _did_setup:
        _setup_db()
    return _engine


def make_session() -> Session:
    return Session(get_engine())
