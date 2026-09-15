import tkinter as tk
from collections.abc import Callable
from tkinter import filedialog, messagebox, ttk

import platformdirs
from PIL import Image, ImageTk
from sqlalchemy.orm import Session

from ...database.engine import engine
from ...database.models import Artist
from ...database.repositories.artists import (
    artist_name_exists,
    create_artist,
    delete_artist,
    update_artist,
)
from ...lang import Language
from ...utils.fmt import none_if_empty


class ArtistAddDialog(tk.Toplevel):
    _language: Language
    _on_saved: Callable[[], None]
    _artist: Artist | None
    _artist_name: tk.StringVar
    _country_name: tk.StringVar
    _picture_path: tk.StringVar
    _picture_preview: ImageTk.PhotoImage | None
    _picture_preview_label: ttk.Label

    def __init__(
        self,
        parent: tk.Tk | tk.Toplevel,
        language: Language,
        on_saved: Callable[[], None],
        artist: Artist | None = None,
    ) -> None:
        super().__init__(parent)
        self._language = language
        self._on_saved = on_saved
        self._artist = artist
        self._country_codes: dict[str, str] = {}
        self._all_countries: tuple[str, ...] = ()

        title_key = "artist_update_title" if artist else "artist_add_title"
        self.title(self._language.get_phrase(title_key))
        self.resizable(False, False)
        self.transient(parent)

        self._artist_name = tk.StringVar()
        self._country_name = tk.StringVar()
        self._picture_path = tk.StringVar()
        self._picture_preview = None
        if artist is not None:
            self._artist_name.set(artist.name)
            if artist.path_to_picture:
                self._picture_path.set(artist.path_to_picture)
        self._build()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.wait_visibility()
        self.grab_set()

    def _build(self) -> None:
        self.columnconfigure(1, weight=1)

        ttk.Label(
            self,
            text=self._language.get_phrase("name"),
        ).grid(row=0, column=0, padx=(12, 6), pady=(12, 6), sticky="w")
        name_entry = ttk.Entry(self, textvariable=self._artist_name, width=32)
        name_entry.grid(row=0, column=1, padx=(6, 12), pady=(12, 6), sticky="ew")

        ttk.Label(
            self,
            text=self._language.get_phrase("artist_country"),
        ).grid(row=1, column=0, padx=(12, 6), pady=6, sticky="w")

        self._country_codes = {
            value: key.removeprefix("isocountry_")
            for key, value in self._language.get_ldict_copy().items()
            if key.startswith("isocountry_")
        }
        self._all_countries = tuple(sorted(self._country_codes))
        if self._artist is not None and self._artist.country_code:
            self._country_name.set(
                self._language.get_isocountry_name(self._artist.country_code)
            )
        country_combo = ttk.Combobox(
            self,
            textvariable=self._country_name,
            values=self._all_countries,
            width=29,
        )
        country_combo.grid(
            row=1,
            column=1,
            padx=(6, 12),
            pady=6,
            sticky="ew",
        )
        country_combo.bind("<KeyRelease>", self._filter_countries)

        ttk.Label(self, text=self._language.get_phrase("url_optional")).grid(
            row=2, column=0, padx=(6, 12), pady=6, sticky="ew"
        )

        self._url: tk.StringVar = tk.StringVar()
        if self._artist is not None:
            self._url.set(self._artist.url or "")
        url_entry = ttk.Entry(self, textvariable=self._url, width=32)
        url_entry.grid(row=2, column=1, padx=(6, 12), pady=6, sticky="ew")

        ttk.Label(
            self,
            text=self._language.get_phrase("artist_picture"),
        ).grid(row=3, column=0, padx=(12, 6), pady=6, sticky="nw")
        picture_frame = ttk.Frame(self)
        picture_frame.grid(
            row=3,
            column=1,
            padx=(6, 12),
            pady=6,
            sticky="ew",
        )
        picture_frame.columnconfigure(0, weight=1)
        ttk.Button(
            picture_frame,
            text=self._language.get_phrase("artist_choose_picture"),
            command=self._choose_picture,
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            picture_frame,
            textvariable=self._picture_path,
        ).grid(row=1, column=0, pady=(4, 0), sticky="w")
        self._picture_preview_label = ttk.Label(picture_frame)
        self._picture_preview_label.grid(row=2, column=0, pady=(6, 0), sticky="w")
        if self._picture_path.get():
            self._set_picture_preview(self._picture_path.get())

        buttons = ttk.Frame(self)
        buttons.grid(row=4, column=0, columnspan=2, pady=(6, 12))
        ttk.Button(
            buttons,
            text=self._language.get_phrase("menu_back"),
            command=self.destroy,
        ).pack(side=tk.LEFT, padx=6)
        if self._artist is not None:
            ttk.Button(
                buttons,
                text=self._language.get_phrase("artist_delete"),
                command=self._delete_artist,
            ).pack(side=tk.LEFT, padx=6)
        ttk.Button(
            buttons,
            text=self._language.get_phrase(
                "artist_update" if self._artist else "artist_add"
            ),
            command=self._save_artist,
        ).pack(side=tk.LEFT, padx=6)

        name_entry.focus_set()

    def _delete_artist(self) -> None:
        if self._artist is None:
            return
        if not messagebox.askyesno(
            self._language.get_phrase("artist_delete_title"),
            self._language.get_phrase("artist_delete_warning"),
            parent=self,
        ):
            return

        with Session(engine) as session:
            delete_artist(session, self._artist.id)
        self._on_saved()
        self.destroy()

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
                self._language.get_phrase("artist_picture"),
                self._language.get_phrase("artist_invalid_picture"),
                parent=self,
            )
            return
        self._picture_path.set(path)
        self._picture_preview_label.configure(image=self._picture_preview)

    def _filter_countries(self, _: tk.Event) -> None:
        query = self._country_name.get().casefold()
        matches = tuple(
            country for country in self._all_countries if query in country.casefold()
        )
        combo = self.focus_get()
        if isinstance(combo, ttk.Combobox):
            combo.configure(values=matches)

    def _save_artist(self) -> None:
        name = self._artist_name.get().strip()
        country_name = self._country_name.get().strip()
        country_code = self._country_codes.get(country_name)
        picture_path = self._picture_path.get().strip() or None
        url = none_if_empty(self._url.get().strip())

        if not name:
            messagebox.showwarning(
                self._language.get_phrase("artist_add_title"),
                self._language.get_phrase("name"),
                parent=self,
            )
            return
        if country_name and not country_code:
            messagebox.showwarning(
                self._language.get_phrase("artist_add_title"),
                self._language.get_phrase("artist_invalid_country"),
                parent=self,
            )
            return

        with Session(engine) as session:
            duplicate = artist_name_exists(
                session,
                name,
                self._artist.id if self._artist else None,
            )
            if duplicate and not messagebox.askyesno(
                self._language.get_phrase(
                    "artist_update_duplicate_title"
                    if self._artist
                    else "artist_duplicate_title"
                ),
                self._language.get_phrase(
                    "artist_update_duplicate_warning"
                    if self._artist
                    else "artist_duplicate_warning"
                ),
                parent=self,
            ):
                return
            if self._artist:
                update_artist(
                    session,
                    self._artist.id,
                    name,
                    country_code,
                    picture_path,
                    url,
                )
            else:
                create_artist(session, name, country_code, picture_path, url)

        self._on_saved()
        self.destroy()
