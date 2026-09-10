import tkinter as tk
from tkinter import ttk

import pygal
from sqlalchemy.orm import Session

from ...database.engine import engine
from ...database.repositories.config import get_config_or_create
from ...lang import Language
from ..dialogs.language_select import LanguageSelectDialog
from ..widgets import GraphWidget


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

        self._test_graph_widget: GraphWidget

        self._test_change_lang_btn: ttk.Button = ttk.Button(
            self,
            text=self._language.get_phrase("language"),
            command=self._open_chlang,
        )
        self._test_change_lang_btn.pack()

        self._setup()

        self._finished_init = True
        self.mainloop()

    def _setup(self):
        self._language_is_test_label.config(
            text=f"{self._language.get_phrase('language')}: {self.language}"
        )
        if self._finished_init:
            self._test_graph_widget.destroy()
        self._test_pie: pygal.Pie = pygal.Pie()
        self._test_pie.add(self._language.get_phrase("artist"), 50)
        self._test_pie.add(self._language.get_phrase("language"), 50)
        self._test_graph_widget = GraphWidget(self, self._test_pie, self._language)
        self._test_graph_widget.pack()

    @property
    def language(self) -> Language:
        return self._language

    def set_language(self, lang_code: str) -> None:
        """
        Set the language of the application.
        This will force a call to _setup(), which will
        effectively re-render everything with the new
        language.

        Args:
            lang_code (str): The code of the language to set.
        """
        self._language = Language(code=lang_code)
        with Session(engine) as session:
            config, _ = get_config_or_create(session)
            config.lang_code = lang_code
            session.commit()
        if self._finished_init:
            self._setup()

    def _open_chlang(self) -> None:
        dialog = LanguageSelectDialog(self, current_language=self._language)
        self.wait_window(dialog)
        self.set_language(dialog.result)
