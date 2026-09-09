import tkinter as tk
from tkinter import ttk

from sqlalchemy.orm import Session

from pldb.lang import Language

from ...database.engine import engine
from ...database.repositories.config import get_config_or_create


class MainWindow(tk.Tk):
    def __init__(self, app_name: str = "pldb", version: str = "0.1.0") -> None:
        super().__init__()
        self.app_name: str = app_name
        self.version: str = version
        self.title(f"{self.app_name} {self.version}")

        lang_code = None
        with Session(engine) as session:
            config, _ = get_config_or_create(session)
            lang_code = config.lang_code
        self.language: Language = Language(code=lang_code)
        ttk.Label(self, text=f"Language is {self.language}").pack()
        ttk.Label(self, text=self.language.get_phrase("playlist")).pack()
        self.mainloop()
