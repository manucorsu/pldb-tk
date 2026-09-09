from sqlalchemy.orm import Session

from ...lang import DEFAULT_LANGUAGE_CODE
from ..models import Config


def get_config_or_create(session: Session) -> tuple[Config, bool]:
    """
    Gets the config from the database.
    If the config does not exist, it will be created with the default language code.

    Args:
        session (Session): SQLAlchemy ORM session
    Returns:
        tuple[Config, bool]: The config object and a boolean indicating whether it was created by this call (True) or if it already existed (False).
    """
    config = session.get(Config, 1)
    created_now = False
    if config is None:
        config = Config(lang_code=DEFAULT_LANGUAGE_CODE)
        session.add(config)
        session.commit()
        created_now = True

    return config, created_now
