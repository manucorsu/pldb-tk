lazy import tkinter as tk
lazy from collections.abc import Callable
lazy from tkinter import messagebox, ttk

lazy from sqlalchemy.orm import Session

lazy from ...database.engine import engine
lazy from ...database.models import Playlist
lazy from ...database.repositories.playlists import (
    create_playlist,
    delete_playlist,
    update_playlist,
)
lazy from ...lang import Language


class PlaylistEditDialog(tk.Toplevel):
    _language: Language
    _on_saved: Callable[[], None]
    _playlist: Playlist | None
    _title: tk.StringVar
    _description: tk.StringVar

    def __init__(
        self,
        parent: tk.Tk,
        language: Language,
        on_saved: Callable[[], None],
        playlist: Playlist | None = None,
    ) -> None:
        super().__init__(parent)
        self._language = language
        self._on_saved = on_saved
        self._playlist = playlist
        self.title(
            language.get_phrase(
                "playlist_update_title" if playlist else "playlist_add_title"
            )
        )
        self.resizable(False, False)
        self.transient(parent)
        self._title = tk.StringVar(value=playlist.title if playlist else "")
        self._description = tk.StringVar(value=playlist.description if playlist else "")
        self._build()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.wait_visibility()
        self.grab_set()

    def _build(self) -> None:
        self.columnconfigure(1, weight=1)
        ttk.Label(self, text=self._language.get_phrase("name")).grid(
            row=0, column=0, padx=(12, 6), pady=(12, 6), sticky="w"
        )
        title_entry = ttk.Entry(self, textvariable=self._title, width=36)
        title_entry.grid(row=0, column=1, padx=(6, 12), pady=(12, 6), sticky="ew")
        ttk.Label(self, text=self._language.get_phrase("playlist_description")).grid(
            row=1, column=0, padx=(12, 6), pady=6, sticky="w"
        )
        ttk.Entry(self, textvariable=self._description, width=36).grid(
            row=1, column=1, padx=(6, 12), pady=6, sticky="ew"
        )
        buttons = ttk.Frame(self)
        buttons.grid(row=2, column=0, columnspan=2, pady=(6, 12))
        ttk.Button(
            buttons,
            text=self._language.get_phrase("menu_back"),
            command=self.destroy,
        ).pack(side=tk.LEFT, padx=6)
        if self._playlist is not None:
            ttk.Button(
                buttons,
                text=self._language.get_phrase("playlist_delete"),
                command=self._delete,
            ).pack(side=tk.LEFT, padx=6)
        ttk.Button(
            buttons,
            text=self._language.get_phrase(
                "playlist_update" if self._playlist else "playlist_add"
            ),
            command=self._save,
        ).pack(side=tk.LEFT, padx=6)
        title_entry.focus_set()

    def _save(self) -> None:
        title = self._title.get().strip()
        if not title:
            invalid_name_text = self._language.get_phrase("invalid_name")
            messagebox.showwarning(
                invalid_name_text,
                invalid_name_text,
                parent=self,
            )
            return
        with Session(engine) as session:
            if self._playlist is None:
                create_playlist(session, title, self._description.get().strip())
            else:
                update_playlist(
                    session,
                    self._playlist.id,
                    title,
                    self._description.get().strip(),
                )
        self._on_saved()
        self.destroy()

    def _delete(self) -> None:
        if self._playlist is None or not messagebox.askyesno(
            self._language.get_phrase("playlist_delete_title"),
            self._language.get_phrase("playlist_delete_warning"),
            parent=self,
        ):
            return
        with Session(engine) as session:
            delete_playlist(session, self._playlist.id)
        self._on_saved()
        self.destroy()
