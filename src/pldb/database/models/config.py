from typing import Literal

from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from ..base import Base


class Config(Base):
    __tablename__: Literal["config"] = "config"
    __table_args__: tuple[CheckConstraint, ...] = (
        CheckConstraint("id = 1", name="single_row"),
        CheckConstraint(
            "length(lang_code) = 2",
            name="lang_code_length",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, default=1, server_default="1")
    # the app is local only => there is only one user => there is only one config

    lang_code: Mapped[str] = mapped_column(String(2), nullable=False)  # e.g. "en", "es"
