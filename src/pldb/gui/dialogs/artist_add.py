import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, ttk

from ...database.engine import make_session
from ...database.repositories.artists import artist_name_exists, create_artist
from ...lang import Language


class ArtistAddDialog(tk.Toplevel):
    _language: Language
    _on_added: Callable[[], None]
    _artist_name: tk.StringVar
    _country_name: tk.StringVar

    def __init__(
        self,
        parent: tk.Tk | tk.Toplevel,
        language: Language,
        on_added: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        self._language = language
        self._on_added = on_added
        self._country_codes: dict[str, str] = {}
        self._all_countries: tuple[str, ...] = ()

        self.title(self._language.get_phrase("artist_add_title"))
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._artist_name = tk.StringVar()
        self._country_name = tk.StringVar()
        self._build()
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    def _build(self) -> None:
        self.columnconfigure(1, weight=1)

        ttk.Label(
            self,
            text=self._language.get_phrase("artist_name"),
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

        buttons = ttk.Frame(self)
        buttons.grid(row=2, column=0, columnspan=2, pady=(6, 12))
        ttk.Button(
            buttons,
            text=self._language.get_phrase("menu_back"),
            command=self.destroy,
        ).pack(side=tk.LEFT, padx=6)
        ttk.Button(
            buttons,
            text=self._language.get_phrase("artist_add"),
            command=self._add_artist,
        ).pack(side=tk.LEFT, padx=6)

        name_entry.focus_set()

    def _filter_countries(self, _: tk.Event) -> None:
        query = self._country_name.get().casefold()
        matches = tuple(
            country for country in self._all_countries if query in country.casefold()
        )
        combo = self.focus_get()
        if isinstance(combo, ttk.Combobox):
            combo.configure(values=matches)

    def _add_artist(self) -> None:
        name = self._artist_name.get().strip()
        country_name = self._country_name.get().strip()
        country_code = self._country_codes.get(country_name)

        if not name:
            messagebox.showwarning(
                self._language.get_phrase("artist_add_title"),
                self._language.get_phrase("artist_invalid_name"),
                parent=self,
            )
            return
        if not country_code:
            messagebox.showwarning(
                self._language.get_phrase("artist_add_title"),
                self._language.get_phrase("artist_invalid_country"),
                parent=self,
            )
            return

        with make_session() as session:
            duplicate = artist_name_exists(session, name)
            if duplicate and not messagebox.askyesno(
                self._language.get_phrase("artist_duplicate_title"),
                self._language.get_phrase("artist_duplicate_warning"),
                parent=self,
            ):
                return
            create_artist(session, name, country_code)

        self._on_added()
        self.destroy()
