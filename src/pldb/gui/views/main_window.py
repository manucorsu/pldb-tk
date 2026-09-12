import tkinter as tk
from tkinter import messagebox, ttk

from ...database.engine import make_session
from ...database.repositories.config import get_config_or_create
from ...lang import Language
from ...lang.lang import ExceptionWithLang
from ...utils.audio_metadata import get_currently_playing_metadata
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
        with make_session() as session:
            config, created_now = get_config_or_create(session)
            lang_code = config.lang_code
        self._language: Language = Language(code=lang_code)
        if created_now:
            dialog = LanguageSelectDialog(self, current_language=self._language)
            self.wait_window(dialog)
            self.set_language(dialog.result)

        self._setup()

        self._finished_init = True

    def _setup(self):
        """
        Set up the main window.
        Should be called when the language is set.
        """
        for child in self.winfo_children():
            child.destroy()

        ttk.Button(
            self,
            text=self.language.get_phrase("show_current_song_metadata"),
            command=self._show_current_song_metadata,
        ).pack(padx=10, pady=10)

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
        with make_session() as session:
            config, _ = get_config_or_create(session)
            config.lang_code = lang_code
            session.commit()
        if self._finished_init:
            self._setup()

    def _open_chlang(self) -> None:
        dialog = LanguageSelectDialog(self, current_language=self._language)
        self.wait_window(dialog)
        self.set_language(dialog.result)

    def _show_current_song_metadata(self) -> None:
        try:
            metadata = get_currently_playing_metadata()
        except ExceptionWithLang as error:
            messagebox.showerror(
                self.language.get_phrase("metadata"),
                error.get_translated_message(self.language),
                parent=self,
            )
            return
        except RuntimeError as error:
            messagebox.showerror(
                self.language.get_phrase("metadata"), str(error), parent=self
            )
            return

        duration = (
            self.language.get_phrase("unknown")
            if metadata.duration is None
            else f"{metadata.duration // 60}:{metadata.duration % 60:02d}"
        )
        messagebox.showinfo(
            self.language.get_phrase("metadata"),
            "\n".join(
                [
                    f"{self.language.get_phrase('title')}: {metadata.title}",
                    f"{self.language.get_phrase('artist')}: {', '.join(metadata.artists)}",
                    f"{self.language.get_phrase('album')}: {metadata.album}",
                    f"{self.language.get_phrase('duration')}: {duration}",
                ]
            ),
            parent=self,
        )
