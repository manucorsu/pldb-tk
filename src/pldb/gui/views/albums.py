lazy import tkinter as tk
lazy from collections.abc import Callable
lazy from tkinter import ttk
lazy from typing import cast

lazy from PIL import Image, ImageTk
lazy from sqlalchemy.orm import Session

lazy from pldb.utils.fonts import get_system_font

lazy from ...database.engine import engine
lazy from ...database.models import Song
lazy from ...database.repositories.albums import get_album, get_all_albums
lazy from ...lang import Language
lazy from ..dialogs.album_edit import AlbumEditDialog
lazy from ..dialogs.song_edit import SongEditDialog
lazy from ..widgets.country_flag import CountryFlag


class AlbumsView(ttk.Frame):
    _language: Language
    _album_list: ttk.Treeview
    _song_list: ttk.Treeview
    _selected_album_id: int | None
    _cover_image: ImageTk.PhotoImage | None
    _cover_label: ttk.Label
    _album_title: ttk.Label
    _artist_row: ttk.Frame
    _main_artist_label: ttk.Label
    _country_flag: CountryFlag | None
    _metadata: ttk.Label
    _album_sort_directions: dict[str, bool]
    _song_sort_column: str | None
    _song_sort_directions: dict[str, bool]

    def __init__(
        self, parent: tk.Misc, language: Language, on_back: Callable[[], None]
    ) -> None:
        super().__init__(parent, padding=20)
        self._language = language
        self._selected_album_id = None
        self._cover_image = None
        self._album_sort_directions = {"title": False, "artist": False, "year": False}
        self._song_sort_column = None
        self._song_sort_directions = {
            "track": False,
            "title": False,
            "artists": False,
            "duration": False,
        }
        self._build(on_back)

    def _build(self, on_back: Callable[[], None]) -> None:
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=3)
        self.rowconfigure(1, weight=1)
        header = ttk.Frame(self)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        header.columnconfigure(1, weight=1)
        ttk.Button(
            header, text=self._language.get_phrase("menu_back"), command=on_back
        ).grid(row=0, column=0, padx=(0, 12))
        ttk.Label(
            header,
            text=self._language.get_phrase("albums_title"),
            font=(get_system_font(), 16, "bold"),
        ).grid(row=0, column=1)
        ttk.Button(
            header, text=self._language.get_phrase("album_add"), command=self._add_album
        ).grid(row=0, column=2, padx=(12, 0))

        album_frame = ttk.LabelFrame(
            self, text=self._language.get_phrase("albums_title")
        )
        album_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        album_frame.rowconfigure(0, weight=1)
        album_frame.columnconfigure(0, weight=1)
        self._album_list = ttk.Treeview(
            album_frame,
            columns=("title", "artist", "year"),
            show="headings",
            selectmode="browse",
        )
        self._album_list.heading(
            "title",
            text=self._language.get_phrase("name"),
            command=lambda: self._sort_albums("title"),
        )
        self._album_list.heading(
            "artist",
            text=self._language.get_phrase("album_artist"),
            command=lambda: self._sort_albums("artist"),
        )
        self._album_list.heading(
            "year",
            text=self._language.get_phrase("album_year"),
            command=lambda: self._sort_albums("year"),
        )
        self._album_list.column("title", minwidth=150, stretch=True)
        self._album_list.column("artist", minwidth=130, stretch=True)
        self._album_list.column("year", width=70, stretch=False, anchor="center")
        self._album_list.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(
            album_frame,
            orient=tk.VERTICAL,
            command=cast(
                Callable[..., tuple[float, float] | None], self._album_list.yview
            ),
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self._album_list.configure(yscrollcommand=scrollbar.set)
        self._album_list.bind("<<TreeviewSelect>>", self._select_album)
        ttk.Button(
            album_frame,
            text=self._language.get_phrase("album_edit"),
            command=self._edit_album,
        ).grid(row=1, column=0, pady=8)

        detail = ttk.Frame(self)
        detail.grid(row=1, column=1, sticky="nsew")
        detail.columnconfigure(1, weight=1)
        detail.rowconfigure(2, weight=1)
        self._cover_label = ttk.Label(detail, anchor="center")
        self._cover_label.grid(row=0, column=0, rowspan=2, padx=(0, 12), sticky="nw")
        album_info = ttk.Frame(detail)
        album_info.grid(row=0, column=1, sticky="new")
        self._album_title = ttk.Label(album_info, anchor="nw")
        self._album_title.grid(row=0, column=0, sticky="nw")
        self._artist_row = ttk.Frame(album_info)
        self._artist_row.grid(row=1, column=0, sticky="nw")
        self._main_artist_label = ttk.Label(self._artist_row, anchor="nw")
        self._main_artist_label.pack(side=tk.LEFT)
        self._country_flag = None
        self._metadata = ttk.Label(album_info, justify=tk.LEFT, anchor="nw")
        self._metadata.grid(row=2, column=0, sticky="nw")
        ttk.Button(
            detail,
            text=self._language.get_phrase("album_edit"),
            command=self._edit_album,
        ).grid(row=1, column=1, sticky="w", pady=(8, 12))
        songs_frame = ttk.LabelFrame(
            detail, text=self._language.get_phrase("album_songs")
        )
        songs_frame.grid(row=2, column=0, columnspan=2, sticky="nsew")
        songs_frame.rowconfigure(0, weight=1)
        songs_frame.columnconfigure(0, weight=1)
        self._song_list = ttk.Treeview(
            songs_frame,
            columns=("track", "title", "artists", "duration"),
            show="headings",
            selectmode="browse",
        )
        for column, key in (
            ("track", "song_track_number"),
            ("title", "song_title_label"),
            ("artists", "song_artists"),
            ("duration", "duration"),
        ):
            self._song_list.heading(
                column,
                text=self._language.get_phrase(key),
                command=lambda column=column: self._sort_songs(column),
            )
        self._song_list.column("track", width=55, stretch=False, anchor="center")
        self._song_list.column("title", minwidth=180, stretch=True)
        self._song_list.column("artists", minwidth=200, stretch=True)
        self._song_list.column("duration", width=65, stretch=False, anchor="center")
        self._song_list.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(
            songs_frame,
            orient=tk.VERTICAL,
            command=cast(
                Callable[..., tuple[float, float] | None], self._song_list.yview
            ),
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self._song_list.configure(yscrollcommand=scrollbar.set)
        self._song_list.bind("<Double-1>", self._edit_song)
        ttk.Button(
            songs_frame,
            text=self._language.get_phrase("song_add"),
            command=self._add_song,
        ).grid(row=1, column=0, pady=8)
        self._refresh_albums()

    def _refresh_albums(self) -> None:
        selected = self._selected_album_id
        for item in self._album_list.get_children():
            self._album_list.delete(item)
        with Session(engine) as session:
            albums = get_all_albums(session)
        for album in albums:
            self._album_list.insert(
                "",
                tk.END,
                iid=str(album.id),
                values=(album.title, album.main_artist.name, album.year or ""),
            )
        if selected is not None and self._album_list.exists(str(selected)):
            self._album_list.selection_set(str(selected))
        elif albums:
            self._album_list.selection_set(str(albums[0].id))
        else:
            self._selected_album_id = None
            self._refresh_details()

    def _sort_albums(self, column: str) -> None:
        descending = self._album_sort_directions[column]
        items = list(self._album_list.get_children(""))
        if column == "year":
            items.sort(
                key=lambda item: (
                    cast(str, self._album_list.set(item, column)) == "",
                    cast(str, self._album_list.set(item, column)),
                ),
                reverse=descending,
            )
        else:
            items.sort(
                key=lambda item: cast(
                    str, self._album_list.set(item, column)
                ).casefold(),
                reverse=descending,
            )
        for index, item in enumerate(items):
            self._album_list.move(item, "", index)
        self._album_sort_directions[column] = not descending

    def _select_album(self, _: tk.Event) -> None:
        selection = self._album_list.selection()
        album_id = int(selection[0]) if selection else None
        if album_id != self._selected_album_id:
            self._song_sort_column = None
            self._song_sort_directions = {
                "track": False,
                "title": False,
                "artists": False,
                "duration": False,
            }
        self._selected_album_id = album_id
        self._refresh_details()

    def _refresh_details(self) -> None:
        for item in self._song_list.get_children():
            self._song_list.delete(item)
        if self._selected_album_id is None:
            self._album_title.configure(text="")
            self._set_main_artist("", None)
            self._metadata.configure(text="")
            self._cover_label.configure(image="")
            return
        with Session(engine) as session:
            album = get_album(session, self._selected_album_id)
        if album is None:
            return
        year = (
            str(album.year)
            if album.year is not None
            else self._language.get_phrase("unknown")
        )
        self._album_title.configure(text=album.title)
        self._set_main_artist(album.main_artist.name, album.main_artist.country_code)
        self._metadata.configure(
            text=f"{year}\n{album.get_formatted_duration(self._language)}"
        )
        self._cover_image = None
        if album.path_to_picture:
            try:
                with Image.open(album.path_to_picture) as image:
                    cover = image.copy()
                cover.thumbnail((180, 180))
                self._cover_image = ImageTk.PhotoImage(cover)
            except OSError, ValueError:
                pass
        self._cover_label.configure(image=self._cover_image or "")
        songs = sorted(
            album.songs, key=lambda song: (song.disc_number, song.track_number)
        )
        track_widths: dict[int, int] = {}
        for song in songs:
            track_widths[song.disc_number] = max(
                track_widths.get(song.disc_number, 0), len(str(song.track_number))
            )
        for song in songs:
            artist_links = sorted(song.artist_links, key=lambda link: link.position)
            self._song_list.insert(
                "",
                tk.END,
                iid=str(song.id),
                values=(
                    f"{song.disc_number}.{song.track_number:0{track_widths[song.disc_number]}d}",
                    song.title,
                    ", ".join(link.artist.name for link in artist_links),
                    song.get_formatted_duration(),
                ),
            )
        if self._song_sort_column is not None:
            column = self._song_sort_column
            self._apply_song_sort(column, not self._song_sort_directions[column])

    def _apply_song_sort(self, column: str, descending: bool) -> None:
        items = list(self._song_list.get_children(""))
        if column == "track":
            items.sort(
                key=lambda item: tuple(
                    int(part)
                    for part in cast(str, self._song_list.set(item, column)).split(".")
                ),
                reverse=descending,
            )
        else:
            items.sort(
                key=lambda item: cast(
                    str, self._song_list.set(item, column)
                ).casefold(),
                reverse=descending,
            )
        for index, item in enumerate(items):
            self._song_list.move(item, "", index)

    def _sort_songs(self, column: str) -> None:
        descending = self._song_sort_directions[column]
        self._apply_song_sort(column, descending)
        self._song_sort_directions[column] = not descending
        self._song_sort_column = column

    def _set_main_artist(self, name: str, country_code: str | None) -> None:
        if self._country_flag is not None:
            self._country_flag.destroy()
            self._country_flag = None
        self._main_artist_label.configure(text=name)
        if country_code:
            self._country_flag = CountryFlag(self._artist_row, country_code)
            self._country_flag.pack(
                side=tk.LEFT, padx=(0, 5), before=self._main_artist_label
            )

    def _add_album(self) -> None:
        AlbumEditDialog(
            cast(tk.Tk, self.winfo_toplevel()), self._language, self._refresh_albums
        )

    def _edit_album(self) -> None:
        if self._selected_album_id is None:
            return
        with Session(engine) as session:
            album = get_album(session, self._selected_album_id)
        if album is not None:
            AlbumEditDialog(
                cast(tk.Tk, self.winfo_toplevel()),
                self._language,
                self._refresh_albums,
                album,
            )

    def _add_song(self) -> None:
        if self._selected_album_id is not None:
            SongEditDialog(
                cast(tk.Tk, self.winfo_toplevel()),
                self._language,
                self._selected_album_id,
                self._refresh_details,
            )

    def _edit_song(self, _: tk.Event) -> None:
        selection = self._song_list.selection()
        if not selection or self._selected_album_id is None:
            return
        with Session(engine) as session:
            song = session.get(Song, int(selection[0]))
        if song is not None:
            SongEditDialog(
                cast(tk.Tk, self.winfo_toplevel()),
                self._language,
                self._selected_album_id,
                self._refresh_details,
                song,
            )
