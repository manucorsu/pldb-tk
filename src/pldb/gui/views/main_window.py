import tkinter as tk
from tkinter import ttk

from sqlalchemy.orm import Session

from pldb.lang import Language

from ...database.engine import engine
from ...database.repositories.config import get_config_or_create
from ..dialogs.language_select import LanguageSelectDialog


class MainWindow(tk.Tk):
    _finished_init: bool

    def __init__(self, app_name: str = "pldb", version: str = "0.1.0") -> None:
        super().__init__()
        self._finished_init = False
        self.app_name: str = app_name
        self.version: str = version
        self.title(f"{self.app_name} {self.version}")

        lang_code = None
        with Session(engine) as session:
            config, created_now = get_config_or_create(session)
            lang_code = config.lang_code
        self._language: Language = Language(code=lang_code)
        if created_now:
            dialog = LanguageSelectDialog(self, current_language=self._language)
            self.wait_window(dialog)
            self.set_language(dialog.result)
        self._language_is_test_label: ttk.Label = ttk.Label(self)
        self._language_is_test_label.pack()
        self._setup()

        self._finished_init = True
        self.mainloop()

    def _setup(self):
        self._language_is_test_label.config(
            text=f"{self._language.get_phrase('language')}: {self._language}"
        )

    @property
    def language(self) -> Language:
        return self._language

    def set_language(self, lang_code: str) -> None:
        self._language = Language(code=lang_code)
        with Session(engine) as session:
            config, _ = get_config_or_create(session)
            config.lang_code = lang_code
            session.commit()
        if self._finished_init:
            self._setup()
