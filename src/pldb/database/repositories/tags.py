from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..models import Tag
from ..models.tags import song_tags


def get_all_tags(session: Session) -> list[Tag]:
    """Return all tags sorted by name."""
    return list(session.scalars(select(Tag).order_by(Tag.name)).all())


def tag_name_exists(
    session: Session,
    name: str,
    exclude_tag_id: int | None = None,
) -> bool:
    """Return whether a tag with the given name already exists."""
    tags = session.scalars(select(Tag)).all()
    folded_name = name.casefold()
    return any(
        tag.id != exclude_tag_id and tag.name.casefold() == folded_name for tag in tags
    )


def create_tag(session: Session, name: str) -> Tag:
    """Insert and return a custom tag."""
    tag = Tag(name=name)
    session.add(tag)
    session.commit()
    return tag


def update_tag(session: Session, tag_id: int, name: str) -> Tag:
    """Update and return a custom tag."""
    tag = session.get(Tag, tag_id)
    if tag is None:
        raise ValueError(f"Tag with id {tag_id} does not exist")
    if tag.builtin:
        raise ValueError("Builtin tags cannot be updated")
    tag.name = name
    session.commit()
    return tag


def delete_tag(session: Session, tag_id: int) -> None:
    """Delete a custom tag and its song associations."""
    tag = session.get(Tag, tag_id)
    if tag is None:
        raise ValueError(f"Tag with id {tag_id} does not exist")
    if tag.builtin:
        raise ValueError("Builtin tags cannot be deleted")
    session.execute(delete(song_tags).where(song_tags.c.tag_id == tag_id))
    session.delete(tag)
    session.commit()
