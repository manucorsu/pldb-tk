lazy import tkinter as tk
lazy from collections.abc import Callable
lazy from tkinter import messagebox, ttk
lazy from typing import cast

lazy from sqlalchemy.orm import Session

lazy from ...database.engine import engine
lazy from ...database.models import Playlist, PlaylistSong, Song
lazy from ...database.repositories.albums import get_all_albums
lazy from ...database.repositories.playlists import (
    add_song,
    get_all_playlists,
    get_playlist,
    move_song,
    remove_song,
)
lazy from ...lang import Language
lazy from ...utils.fonts import get_system_font
lazy from ..dialogs.playlist_edit import PlaylistEditDialog
lazy from ..dialogs.song_edit import SongEditDialog


class PlaylistsView(ttk.Frame):
    _language: Language
    _playlist_list: ttk.Treeview
    _song_list: ttk.Treeview
    _selected_playlist_id: int | None
    _playlist_sort_column: str | None
    _playlist_sort_directions: dict[str, bool]
    _song_sort_column: str | None
    _song_sort_directions: dict[str, bool]

    def __init__(
        self, parent: tk.Misc, language: Language, on_back: Callable[[], None]
    ) -> None:
        super().__init__(parent, padding=20)
        self._language = language
        self._selected_playlist_id = None
        self._playlist_sort_column = None
        self._playlist_sort_directions = {"name": False}
        self._song_sort_column = None
        self._song_sort_directions = {
            "position": False,
            "title": False,
            "artists": False,
            "album": False,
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
            text=self._language.get_phrase("playlists_title"),
            font=(get_system_font(), 16, "bold"),
        ).grid(row=0, column=1)
        ttk.Button(
            header,
            text=self._language.get_phrase("playlist_add"),
            command=self._add_playlist,
        ).grid(row=0, column=2, padx=(12, 0))

        playlist_frame = ttk.LabelFrame(
            self, text=self._language.get_phrase("playlists_title")
        )
        playlist_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        playlist_frame.rowconfigure(0, weight=1)
        playlist_frame.columnconfigure(0, weight=1)
        self._playlist_list = ttk.Treeview(
            playlist_frame, columns=("name",), show="headings", selectmode="browse"
        )
        self._playlist_list.heading(
            "name",
            text=self._language.get_phrase("name"),
            command=lambda: self._sort_playlists("name"),
        )
        self._playlist_list.column("name", minwidth=150, stretch=True)
        self._playlist_list.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(
            playlist_frame,
            orient=tk.VERTICAL,
            command=cast(
                Callable[..., tuple[float, float] | None], self._playlist_list.yview
            ),
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self._playlist_list.configure(yscrollcommand=scrollbar.set)
        self._playlist_list.bind("<<TreeviewSelect>>", self._select_playlist)
        ttk.Button(
            playlist_frame,
            text=self._language.get_phrase("playlist_edit"),
            command=self._edit_playlist,
        ).grid(row=1, column=0, pady=8)

        songs_frame = ttk.LabelFrame(self, text=self._language.get_phrase("songs"))
        songs_frame.grid(row=1, column=1, sticky="nsew")
        songs_frame.rowconfigure(0, weight=1)
        songs_frame.columnconfigure(0, weight=1)
        self._song_list = ttk.Treeview(
            songs_frame,
            columns=("position", "title", "artists", "album"),
            show="headings",
            selectmode="browse",
        )
        for column, key in (
            ("position", "playlist_position"),
            ("title", "song_title"),
            ("artists", "song_artists"),
            ("album", "album_title"),
        ):
            self._song_list.heading(
                column,
                text=self._language.get_phrase(key),
                command=lambda column=column: self._sort_songs(column),
            )
        self._song_list.column("position", width=55, stretch=False, anchor="center")
        self._song_list.column("title", minwidth=180, stretch=True)
        self._song_list.column("artists", minwidth=150, stretch=True)
        self._song_list.column("album", minwidth=150, stretch=True)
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
        buttons = ttk.Frame(songs_frame)
        buttons.grid(row=1, column=0, pady=8)
        for key, command in (
            ("playlist_add_song", self._add_song),
            ("playlist_remove_song", self._remove_song),
            ("playlist_move_up", lambda: self._move_song(-1)),
            ("playlist_move_down", lambda: self._move_song(1)),
        ):
            ttk.Button(
                buttons,
                text=self._language.get_phrase(key),
                command=command,
            ).pack(side=tk.LEFT, padx=3)
        self._refresh_playlists()

    def _refresh_playlists(self) -> None:
        selected = self._selected_playlist_id
        for item in self._playlist_list.get_children():
            self._playlist_list.delete(item)
        with Session(engine) as session:
            playlists = get_all_playlists(session)
        for playlist in playlists:
            self._playlist_list.insert(
                "", tk.END, iid=str(playlist.id), values=(playlist.title,)
            )
        if self._playlist_sort_column is not None:
            column = self._playlist_sort_column
            self._apply_sort(
                self._playlist_list,
                column,
                not self._playlist_sort_directions[column],
            )
        if selected is not None and self._playlist_list.exists(str(selected)):
            self._playlist_list.selection_set(str(selected))
        elif playlists:
            self._playlist_list.selection_set(str(playlists[0].id))
        else:
            self._selected_playlist_id = None
            self._refresh_songs()

    def _select_playlist(self, _: tk.Event) -> None:
        selection = self._playlist_list.selection()
        playlist_id = int(selection[0]) if selection else None
        if playlist_id != self._selected_playlist_id:
            self._song_sort_column = None
            self._song_sort_directions = {
                "position": False,
                "title": False,
                "artists": False,
                "album": False,
            }
        self._selected_playlist_id = playlist_id
        self._refresh_songs()

    def _refresh_songs(self) -> None:
        for item in self._song_list.get_children():
            self._song_list.delete(item)
        if self._selected_playlist_id is None:
            return
        playlist_id = self._selected_playlist_id
        with Session(engine) as session:
            playlist = get_playlist(session, playlist_id)
            if playlist is None:
                return
            for link in playlist.song_links:
                artist_links = sorted(
                    link.song.artist_links, key=lambda artist_link: artist_link.position
                )
                self._song_list.insert(
                    "",
                    tk.END,
                    iid=str(link.id),
                    values=(
                        link.position,
                        link.song.title,
                        ", ".join(
                            artist_link.artist.name for artist_link in artist_links
                        ),
                        link.song.album.title,
                    ),
                )
        if self._song_sort_column is not None:
            column = self._song_sort_column
            self._apply_sort(
                self._song_list, column, not self._song_sort_directions[column]
            )

    def _apply_sort(self, tree: ttk.Treeview, column: str, descending: bool) -> None:
        items = list(tree.get_children(""))
        if column == "position":
            items.sort(
                key=lambda item: int(cast(str, tree.set(item, column))),
                reverse=descending,
            )
        else:
            items.sort(
                key=lambda item: cast(str, tree.set(item, column)).casefold(),
                reverse=descending,
            )
        for index, item in enumerate(items):
            tree.move(item, "", index)

    def _sort_playlists(self, column: str) -> None:
        descending = self._playlist_sort_directions[column]
        self._apply_sort(self._playlist_list, column, descending)
        self._playlist_sort_directions[column] = not descending
        self._playlist_sort_column = column

    def _sort_songs(self, column: str) -> None:
        descending = self._song_sort_directions[column]
        self._apply_sort(self._song_list, column, descending)
        self._song_sort_directions[column] = not descending
        self._song_sort_column = column

    def _add_playlist(self) -> None:
        PlaylistEditDialog(
            cast(tk.Tk, self.winfo_toplevel()),
            self._language,
            self._refresh_playlists,
        )

    def _edit_playlist(self) -> None:
        if self._selected_playlist_id is None:
            return
        with Session(engine) as session:
            playlist = session.get(Playlist, self._selected_playlist_id)
        if playlist is not None:
            PlaylistEditDialog(
                cast(tk.Tk, self.winfo_toplevel()),
                self._language,
                self._refresh_playlists,
                playlist,
            )

    def _add_song(self) -> None:
        if self._selected_playlist_id is None:
            return
        playlist_id = self._selected_playlist_id
        with Session(engine) as session:
            playlist = get_playlist(session, playlist_id)
            albums = get_all_albums(session)
            songs = [song for album in albums for song in album.songs]
        existing: set[int] = (
            {link.song_id for link in playlist.song_links} if playlist else set()
        )
        songs_by_album: dict[int, list[Song]] = {}
        for song in songs:
            songs_by_album.setdefault(song.album_id, []).append(song)
        album_choices = [
            (
                album,
                sorted(
                    songs_by_album.get(album.id, []),
                    key=lambda song: (
                        song.disc_number,
                        song.track_number,
                        song.title,
                    ),
                ),
            )
            for album in albums
            if songs_by_album.get(album.id)
        ]
        dialog = tk.Toplevel(self)
        dialog.title(self._language.get_phrase("playlist_add_song"))
        dialog.transient(self.winfo_toplevel())
        album_frame = ttk.Frame(dialog)
        album_frame.pack(fill="x", padx=12, pady=(12, 6))
        ttk.Label(album_frame, text=self._language.get_phrase("album_title")).pack(
            anchor="w"
        )
        album_combo = ttk.Combobox(
            album_frame,
            state="readonly",
            values=[str(album) for album, _ in album_choices],
            width=52,
        )
        album_combo.pack(fill="x", pady=(4, 0))

        song_frame = ttk.Frame(dialog)
        song_frame.pack(fill="both", expand=True, padx=12, pady=6)
        ttk.Label(song_frame, text=self._language.get_phrase("song_title")).pack(
            anchor="w"
        )
        listbox = tk.Listbox(song_frame, width=55, height=15, exportselection=False)
        listbox.pack(fill="both", expand=True, pady=(4, 0))

        def update_songs(_: tk.Event | None = None) -> None:
            listbox.delete(0, tk.END)
            album_index = album_combo.current()
            if album_index < 0:
                return
            for song in album_choices[album_index][1]:
                title = song.title
                if song.id in existing:
                    title += (
                        f" {self._language.get_phrase('playlist_song_already_added')}"
                    )
                listbox.insert(tk.END, title)

        album_combo.bind("<<ComboboxSelected>>", update_songs)
        if album_choices:
            album_combo.current(0)
            update_songs()

        def save() -> None:
            selection = cast(
                tuple[int, ...],
                listbox.curselection(),  # pyright: ignore[reportUnknownMemberType]
            )
            if selection:
                album_index = album_combo.current()
                if album_index < 0:
                    return
                song = album_choices[album_index][1][selection[0]]
                if song.id in existing and not messagebox.askyesno(
                    self._language.get_phrase("playlist_duplicate_song_title"),
                    self._language.get_phrase("playlist_duplicate_song_warning"),
                    parent=dialog,
                ):
                    return
                with Session(engine) as session:
                    add_song(session, playlist_id, song.id)
                dialog.destroy()
                self._refresh_songs()

        ttk.Button(
            dialog,
            text=self._language.get_phrase("playlist_add_song"),
            command=save,
        ).pack(pady=(0, 12))
        dialog.grab_set()

    def _remove_song(self) -> None:
        selection = self._song_list.selection()
        if not selection:
            return
        with Session(engine) as session:
            remove_song(session, int(selection[0]))
        self._refresh_songs()

    def _edit_song(self, _: tk.Event) -> None:
        selection = self._song_list.selection()
        if not selection:
            return
        with Session(engine) as session:
            playlist_song = session.get(PlaylistSong, int(selection[0]))
            song = playlist_song.song if playlist_song is not None else None
        if song is not None:
            dialog = SongEditDialog(
                cast(tk.Tk, self.winfo_toplevel()),
                self._language,
                song.album_id,
                self._refresh_songs,
                song,
            )
            self.wait_window(dialog)
            self._refresh_songs()

    def _move_song(self, offset: int) -> None:
        selection = self._song_list.selection()
        if not selection or self._selected_playlist_id is None:
            return
        with Session(engine) as session:
            move_song(session, self._selected_playlist_id, int(selection[0]), offset)
        self._refresh_songs()
        self._song_list.selection_set(selection[0])
