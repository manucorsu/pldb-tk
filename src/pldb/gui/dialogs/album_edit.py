lazy import tkinter as tk
lazy from collections.abc import Callable
lazy from tkinter import filedialog, messagebox, ttk

lazy import platformdirs
lazy from PIL import Image, ImageTk
lazy from sqlalchemy.orm import Session

lazy from ...database.engine import engine
lazy from ...database.models import Album, Artist
lazy from ...database.repositories.albums import (
    create_album,
    delete_album,
    update_album,
)
lazy from ...database.repositories.artists import get_all_artists
lazy from ...lang import Language
lazy from ...utils.fmt import none_if_empty


class AlbumEditDialog(tk.Toplevel):
    _language: Language
    _on_saved: Callable[[], None]
    _album: Album | None
    _title: tk.StringVar
    _artist_name: tk.StringVar
    _year: tk.StringVar
    _note: tk.StringVar
    _uploaded_manually: tk.BooleanVar
    _picture_path: tk.StringVar
    _picture_preview: ImageTk.PhotoImage | None
    _picture_preview_label: ttk.Label
    _url: tk.StringVar
    _artist_names: tuple[str, ...]

    def __init__(
        self,
        parent: tk.Tk,
        language: Language,
        on_saved: Callable[[], None],
        album: Album | None = None,
    ) -> None:
        super().__init__(parent)
        self._language = language
        self._on_saved = on_saved
        self._album = album
        self._artists: list[Artist] = []
        self._artist_by_name: dict[str, Artist] = {}
        self.title(
            language.get_phrase("album_update_title" if album else "album_add_title")
        )
        self.resizable(False, False)
        self.transient(parent)
        self._title = tk.StringVar(value=album.title if album else "")
        self._artist_name = tk.StringVar(value=str(album.main_artist) if album else "")
        self._year = tk.StringVar(value=str(album.year) if album and album.year else "")
        self._note = tk.StringVar(value=album.note if album and album.note else "")
        self._uploaded_manually = tk.BooleanVar(
            value=album.uploaded_manually if album else False
        )
        self._picture_path = tk.StringVar(
            value=album.path_to_picture if album and album.path_to_picture else ""
        )
        self._picture_preview = None
        self._build()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.wait_visibility()
        self.grab_set()

    def _build(self) -> None:
        with Session(engine) as session:
            self._artists = get_all_artists(session)
        self._artist_by_name = {artist.name: artist for artist in self._artists}
        self._artist_names = tuple(self._artist_by_name)
        fields = (
            ("name", self._title),
            ("album_year", self._year),
        )
        for row, (key, variable) in enumerate(fields):
            ttk.Label(self, text=self._language.get_phrase(key)).grid(
                row=row, column=0, padx=(12, 6), pady=6, sticky="w"
            )
            ttk.Entry(self, textvariable=variable, width=32).grid(
                row=row, column=1, padx=(6, 12), pady=6, sticky="ew"
            )
        ttk.Label(self, text=self._language.get_phrase("album_artist")).grid(
            row=3, column=0, padx=(12, 6), pady=6, sticky="w"
        )
        artist_combo = ttk.Combobox(
            self,
            textvariable=self._artist_name,
            values=self._artist_names,
            width=29,
        )
        artist_combo.grid(row=3, column=1, padx=(6, 12), pady=6, sticky="ew")
        artist_combo.bind("<KeyRelease>", self._filter_artists)
        ttk.Label(self, text=self._language.get_phrase("note_optional")).grid(
            row=4, column=0, padx=(12, 6), pady=6, sticky="w"
        )
        ttk.Entry(self, textvariable=self._note, width=32).grid(
            row=4, column=1, padx=(6, 12), pady=6, sticky="ew"
        )
        ttk.Checkbutton(
            self,
            text=self._language.get_phrase("album_uploaded_manually"),
            variable=self._uploaded_manually,
        ).grid(row=5, column=1, padx=(6, 12), pady=6, sticky="w")
        ttk.Label(self, text=self._language.get_phrase("url_optional")).grid(
            row=6, column=0, padx=(12, 6), pady=6, sticky="w"
        )
        self._url = tk.StringVar(
            value=self._album.url if self._album and self._album.url else ""
        )
        ttk.Entry(self, textvariable=self._url, width=32).grid(
            row=6, column=1, padx=(6, 12), pady=6, sticky="ew"
        )
        ttk.Label(self, text=self._language.get_phrase("album_cover")).grid(
            row=7, column=0, padx=(12, 6), pady=6, sticky="nw"
        )
        cover_frame = ttk.Frame(self)
        cover_frame.grid(row=7, column=1, padx=(6, 12), pady=6, sticky="ew")
        ttk.Button(
            cover_frame,
            text=self._language.get_phrase("album_choose_cover"),
            command=self._choose_picture,
        ).pack(side=tk.LEFT)
        ttk.Button(
            cover_frame,
            text=self._language.get_phrase("album_clear_cover"),
            command=lambda: self._picture_path.set(""),
        ).pack(side=tk.LEFT, padx=6)
        self._picture_preview_label = ttk.Label(cover_frame)
        self._picture_preview_label.pack(pady=(6, 0))
        if self._picture_path.get():
            self._set_picture_preview(self._picture_path.get())
        buttons = ttk.Frame(self)
        buttons.grid(row=8, column=0, columnspan=2, pady=(6, 12))
        ttk.Button(
            buttons, text=self._language.get_phrase("menu_back"), command=self.destroy
        ).pack(side=tk.LEFT, padx=6)
        if self._album is not None:
            ttk.Button(
                buttons,
                text=self._language.get_phrase("album_delete"),
                command=self._delete,
            ).pack(side=tk.LEFT, padx=6)
        ttk.Button(
            buttons,
            text=self._language.get_phrase(
                "album_update" if self._album else "album_add"
            ),
            command=self._save,
        ).pack(side=tk.LEFT, padx=6)

    def _choose_picture(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            filetypes=(
                (
                    self._language.get_phrase("artist_picture_files"),
                    "*.png *.jpg *.jpeg *.gif *.webp",
                ),
                (self._language.get_phrase("artist_all_files"), "*.*"),
            ),
            initialdir=platformdirs.user_pictures_path(),
        )
        if path:
            self._set_picture_preview(path)

    def _set_picture_preview(self, path: str) -> None:
        try:
            with Image.open(path) as image:
                preview = image.copy()
            preview.thumbnail((180, 180))
            self._picture_preview = ImageTk.PhotoImage(preview)
        except OSError, ValueError:
            messagebox.showwarning(
                self._language.get_phrase("album_cover"),
                self._language.get_phrase("artist_invalid_picture"),
                parent=self,
            )
            return
        self._picture_path.set(path)
        self._picture_preview_label.configure(image=self._picture_preview)

    def _filter_artists(self, _: tk.Event) -> None:
        query = self._artist_name.get().casefold()
        matches = tuple(name for name in self._artist_names if query in name.casefold())
        combo = self.focus_get()
        if isinstance(combo, ttk.Combobox):
            combo.configure(values=matches)

    def _save(self) -> None:
        title = self._title.get().strip()
        artist = self._artist_by_name.get(self._artist_name.get())
        try:
            year = int(self._year.get()) if self._year.get().strip() else None
        except ValueError:
            year = -1
        if not title or artist is None or (year is not None and year < 0):
            messagebox.showwarning(
                self._language.get_phrase("album_update_title"),
                self._language.get_phrase("album_invalid_values"),
                parent=self,
            )
            return
        values = (
            title,
            artist.id,
            year,
            none_if_empty(self._note.get().strip()),
            self._uploaded_manually.get(),
            self._picture_path.get().strip() or None,
            none_if_empty(self._url.get().strip()),
        )
        with Session(engine) as session:
            if self._album is None:
                create_album(session, *values)
            else:
                update_album(session, self._album.id, *values)
        self._on_saved()
        self.destroy()

    def _delete(self) -> None:
        if self._album is None or not messagebox.askyesno(
            self._language.get_phrase("album_delete_title"),
            self._language.get_phrase("album_delete_warning"),
            parent=self,
        ):
            return
        with Session(engine) as session:
            delete_album(session, self._album.id)
        self._on_saved()
        self.destroy()
