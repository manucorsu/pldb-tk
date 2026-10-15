lazy import tkinter as tk
lazy from collections.abc import Callable
lazy from tkinter import ttk
lazy from typing import cast

lazy from sqlalchemy.orm import Session

lazy from ...database.engine import engine
lazy from ...database.models import Artist
lazy from ...database.repositories.artists import get_all_artists
lazy from ...lang import Language
lazy from ...utils.fonts import get_system_font
lazy from ..dialogs.artist_add import ArtistAddDialog


class ArtistsView(ttk.Frame):
    _language: Language
    _sort_directions: dict[str, bool]

    def __init__(
        self,
        parent: tk.Misc,
        language: Language,
        on_back: Callable[[], None],
    ) -> None:
        super().__init__(parent, padding=20)
        self._language = language
        self._table: ttk.Treeview
        self._sort_directions = {"name": False, "country": False}
        self._build(on_back)

    def _build(self, on_back: Callable[[], None]) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.columnconfigure(1, weight=1)

        ttk.Button(
            header,
            text=self._language.get_phrase("menu_back"),
            command=on_back,
        ).grid(row=0, column=0, padx=(0, 12))
        ttk.Label(
            header,
            text=self._language.get_phrase("artists_title"),
            font=(get_system_font(), 16, "bold"),
            anchor="center",
        ).grid(row=0, column=1, sticky="ew")
        ttk.Label(
            header,
            text=self._language.get_phrase("artists_edit_hint"),
            font=(get_system_font(), 9, "italic"),
            anchor="center",
        ).grid(row=1, column=1, sticky="ew", pady=(2, 0))
        ttk.Button(
            header,
            text=self._language.get_phrase("artist_add"),
            command=self._open_add_dialog,
        ).grid(row=0, column=2, padx=(12, 0))

        table_frame = ttk.Frame(self)
        table_frame.grid(row=1, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        self._table = ttk.Treeview(
            table_frame,
            columns=("name", "country"),
            show="headings",
            selectmode="browse",
        )
        self._table.heading(
            "name",
            text=self._language.get_phrase("name"),
            command=lambda: self._sort_table("name"),
        )
        self._table.heading(
            "country",
            text=self._language.get_phrase("country"),
            command=lambda: self._sort_table("country"),
        )
        self._table.column("name", minwidth=160, stretch=True)
        self._table.column("country", minwidth=160, stretch=True)
        self._table.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient=tk.VERTICAL,
            command=cast(Callable[..., tuple[float, float] | None], self._table.yview),
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self._table.configure(yscrollcommand=scrollbar.set)
        self._table.bind("<Double-1>", self._on_artist_double_click)

        self._refresh_table()

    def _refresh_table(self) -> None:
        for item in self._table.get_children():
            self._table.delete(item)

        with Session(engine) as session:
            artists = get_all_artists(session)

        for artist in artists:
            country = (
                self._language.get_isocountry_name(artist.country_code)
                if artist.country_code
                else self._language.get_phrase("unknown")
            )
            self._table.insert(
                "",
                tk.END,
                iid=str(artist.id),
                values=(artist.name, country),
            )

    def _sort_table(self, column: str) -> None:
        descending = self._sort_directions[column]
        items = list(self._table.get_children(""))
        items.sort(
            key=lambda item: cast(str, self._table.set(item, column)).casefold(),
            reverse=descending,
        )
        for index, item in enumerate(items):
            self._table.move(item, "", index)
        self._sort_directions[column] = not descending

    def _open_add_dialog(self) -> None:
        ArtistAddDialog(
            cast(tk.Tk, self.winfo_toplevel()),
            self._language,
            self._refresh_table,
        )

    def _on_artist_double_click(self, event: tk.Event) -> None:
        if self._table.identify_region(event.x, event.y) == "heading":
            return
        selection = self._table.selection()
        if not selection:
            return
        artist_id = int(selection[0])
        with Session(engine) as session:
            artist = session.get(Artist, artist_id)
        if artist is not None:
            ArtistAddDialog(
                cast(tk.Tk, self.winfo_toplevel()),
                self._language,
                self._refresh_table,
                artist,
            )
