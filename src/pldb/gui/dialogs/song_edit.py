import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, ttk
from typing import cast

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ...database.engine import engine
from ...database.models import Album, Artist, Playlist, Song, SongArtist, Tag
from ...database.repositories.artists import get_all_artists
from ...database.repositories.playlists import add_song, get_all_playlists
from ...database.repositories.songs import (
    create_song,
    delete_song,
    update_song,
    update_song_artists_and_tags,
)
from ...lang import Language


class SongEditDialog(tk.Toplevel):
    _language: Language
    _on_saved: Callable[[], None]
    _song: Song | None
    _album_id: int
    _title: tk.StringVar
    _note: tk.StringVar
    _song_language: ttk.Combobox
    _song_language_codes: tuple[str | None, ...]
    _minutes: tk.StringVar
    _seconds: tk.StringVar
    _disc_number: tk.StringVar
    _track_number: tk.StringVar
    _artist_list: tk.Listbox
    _tag_list: tk.Listbox
    _visible_artist_ids: list[int]
    _visible_tag_ids: list[int]
    _artists: list[Artist]
    _tags: list[Tag]
    _artist_selection_order: list[int]
    _tag_selection_order: list[int]
    _playlist_variables: dict[int, tk.BooleanVar]
    _playlists: list[Playlist]

    def __init__(
        self,
        parent: tk.Tk,
        language: Language,
        album_id: int,
        on_saved: Callable[[], None],
        song: Song | None = None,
    ) -> None:
        super().__init__(parent)
        self._language = language
        self._album_id = album_id
        self._on_saved = on_saved
        self._song = song
        self._playlists = []
        self._playlist_variables = {}
        self._visible_artist_ids = []
        self._visible_tag_ids = []
        self._artist_selection_order = []
        self._tag_selection_order = []
        self.title(
            language.get_phrase("song_update_title" if song else "song_add_title")
        )
        self.resizable(False, False)
        self.transient(parent)
        self._title = tk.StringVar(value=song.title if song else "")
        self._note = tk.StringVar(value=song.note if song and song.note else "")
        self._song_language_codes = (
            None,
            *(
                key.removeprefix("lang_")
                for key, _ in sorted(
                    (
                        (key, value)
                        for key, value in language.get_ldict_copy().items()
                        if key.startswith("lang_")
                    ),
                    key=lambda item: item[1].casefold(),
                )
            ),
        )
        duration = song.duration if song else 0
        self._minutes = tk.StringVar(value=str(duration // 60))
        self._seconds = tk.StringVar(value=str(duration % 60))
        self._disc_number = tk.StringVar(value=str(song.disc_number) if song else "1")
        self._track_number = tk.StringVar(value=str(song.track_number) if song else "1")
        self._build()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.wait_visibility()
        self.grab_set()

    def _build(self) -> None:
        fields = (
            ("song_title_label", self._title),
            ("song_disc_number", self._disc_number),
            ("song_track_number", self._track_number),
        )
        for row, (key, variable) in enumerate(fields):
            ttk.Label(self, text=self._language.get_phrase(key)).grid(
                row=row, column=0, padx=(12, 6), pady=6, sticky="w"
            )
            ttk.Entry(self, textvariable=variable, width=28).grid(
                row=row, column=1, padx=(6, 12), pady=6, sticky="ew"
            )
        duration_row = len(fields)
        ttk.Label(self, text=self._language.get_phrase("duration")).grid(
            row=duration_row, column=0, padx=(12, 6), pady=6, sticky="w"
        )
        duration_frame = ttk.Frame(self)
        duration_frame.grid(
            row=duration_row, column=1, padx=(6, 12), pady=6, sticky="ew"
        )
        ttk.Entry(duration_frame, textvariable=self._minutes, width=8).pack(
            side=tk.LEFT
        )
        ttk.Label(duration_frame, text=self._language.get_phrase("min")).pack(
            side=tk.LEFT, padx=(4, 8)
        )
        ttk.Label(duration_frame, text=":").pack(side=tk.LEFT, padx=4)
        ttk.Entry(duration_frame, textvariable=self._seconds, width=8).pack(
            side=tk.LEFT
        )
        ttk.Label(duration_frame, text=self._language.get_phrase("s")).pack(
            side=tk.LEFT, padx=(4, 0)
        )

        next_row = duration_row + 1
        ttk.Label(self, text=self._language.get_phrase("note_optional")).grid(
            row=next_row, column=0, padx=(12, 6), pady=6, sticky="w"
        )
        ttk.Entry(self, textvariable=self._note, width=28).grid(
            row=next_row, column=1, padx=(6, 12), pady=6, sticky="ew"
        )
        next_row += 1
        language_labels = (
            self._language.get_phrase("instrumental"),
            *(
                self._language.get_phrase(f"lang_{code}")
                for code in self._song_language_codes[1:]
            ),
        )
        ttk.Label(self, text=self._language.get_phrase("language").capitalize()).grid(
            row=next_row, column=0, padx=(12, 6), pady=6, sticky="w"
        )
        self._song_language = ttk.Combobox(
            self,
            state="readonly",
            values=language_labels,
            width=32,
        )
        self._song_language.grid(
            row=next_row, column=1, padx=(6, 12), pady=6, sticky="ew"
        )
        selected_language = self._song.language if self._song else None
        try:
            selected_index = self._song_language_codes.index(selected_language)
        except ValueError:
            selected_index = 0
        self._song_language.current(selected_index)
        next_row += 1
        with Session(engine) as session:
            artists = get_all_artists(session)
            tags = list(session.scalars(select(Tag)))
            selected_artist_ids: set[int]
            if self._song is None:
                album = session.get(Album, self._album_id)
                selected_artist_ids = {album.main_artist_id} if album else set()
                self._artist_selection_order = [album.main_artist_id] if album else []
                selected_tag_ids: set[int] = set()
            else:
                selected_artist_links = session.scalars(
                    select(SongArtist)
                    .where(SongArtist.song_id == self._song.id)
                    .order_by(SongArtist.position)
                ).all()
                selected_artist_ids = {link.artist_id for link in selected_artist_links}
                self._artist_selection_order = [
                    link.artist_id for link in selected_artist_links
                ]
                song = session.get(Song, self._song.id)
                selected_tag_ids = {tag.id for tag in song.tags} if song else set()
        self._artists = artists
        builtin_names = self._language.get_all_builtin_tags()
        translated_builtin_names = dict(
            zip(builtin_names, self._language.get_all_builtin_tags_translated())
        )
        self._tags = [
            tag for tag in tags if not tag.builtin or tag.name in builtin_names
        ]
        self._tags.sort(
            key=lambda tag: (
                translated_builtin_names[tag.name] if tag.builtin else tag.name
            ).casefold()
        )
        self._artist_list = self._build_selector(
            next_row,
            "song_artists",
            [artist.name for artist in artists],
            selected_artist_ids,
            self._visible_artist_ids,
            self._artist_selection_order,
        )
        self._tag_list = self._build_selector(
            next_row + 1,
            "song_tags",
            [
                self._language.get_phrase(tag.name) if tag.builtin else tag.name
                for tag in self._tags
            ],
            selected_tag_ids,
            self._visible_tag_ids,
            self._tag_selection_order,
        )
        next_row += 2
        if self._song is None:
            with Session(engine) as session:
                self._playlists = get_all_playlists(session)
            if self._playlists:
                playlist_frame = ttk.LabelFrame(
                    self, text=self._language.get_phrase("song_playlists")
                )
                playlist_frame.grid(
                    row=next_row,
                    column=0,
                    columnspan=2,
                    padx=12,
                    pady=6,
                    sticky="ew",
                )
                for playlist in self._playlists:
                    variable = tk.BooleanVar(value=False)
                    self._playlist_variables[playlist.id] = variable
                    ttk.Checkbutton(
                        playlist_frame,
                        text=playlist.title,
                        variable=variable,
                    ).pack(anchor="w")
                next_row += 1

        buttons = ttk.Frame(self)
        buttons.grid(row=next_row, column=0, columnspan=2, pady=(6, 12))
        ttk.Button(
            buttons, text=self._language.get_phrase("menu_back"), command=self.destroy
        ).pack(side=tk.LEFT, padx=6)
        if self._song is not None:
            ttk.Button(
                buttons,
                text=self._language.get_phrase("song_delete"),
                command=self._delete,
            ).pack(side=tk.LEFT, padx=6)
        ttk.Button(
            buttons,
            text=self._language.get_phrase("song_update" if self._song else "song_add"),
            command=self._save,
        ).pack(side=tk.LEFT, padx=6)

    def _build_selector(
        self,
        row: int,
        label_key: str,
        values: list[str],
        selected_ids: set[int],
        visible_ids: list[int],
        selection_order: list[int],
    ) -> tk.Listbox:
        ttk.Label(self, text=self._language.get_phrase(label_key)).grid(
            row=row, column=0, padx=(12, 6), pady=6, sticky="nw"
        )
        frame = ttk.Frame(self)
        frame.grid(row=row, column=1, padx=(6, 12), pady=6, sticky="ew")
        search = tk.StringVar()
        ttk.Entry(frame, textvariable=search, width=28).pack(fill="x")
        item_ids = (
            [artist.id for artist in self._artists]
            if label_key == "song_artists"
            else [tag.id for tag in self._tags]
        )
        order_label = (
            ttk.Label(
                frame,
                anchor="w",
                justify="left",
                wraplength=280,
            )
            if label_key == "song_artists"
            else None
        )
        if order_label is not None:
            order_label.pack(fill="x", pady=(4, 0))
        listbox = tk.Listbox(
            frame, selectmode=tk.MULTIPLE, height=5, exportselection=False
        )
        listbox.pack(side=tk.LEFT, fill="both", expand=True, pady=(4, 0))
        scrollbar = ttk.Scrollbar(
            frame,
            orient="vertical",
            command=cast(Callable[..., tuple[float, float] | None], listbox.yview),
        )
        scrollbar.pack(side=tk.RIGHT, fill="y", pady=(4, 0))
        listbox.configure(yscrollcommand=scrollbar.set)
        refreshing = False

        def update_order_label() -> None:
            if order_label is not None:
                names = [values[item_ids.index(item_id)] for item_id in selection_order]
                ordered_names = ", ".join(
                    f"{index}. {name}" for index, name in enumerate(names, 1)
                )
                order_label.configure(
                    text=(
                        f"{self._language.get_phrase('song_artist_order')}: "
                        f"{ordered_names or '-'}"
                    )
                )

        def remember_selection_order(event: tk.Event) -> None:
            if refreshing:
                return
            nearest = cast(Callable[[int], int], listbox.nearest)
            selection_includes = cast(Callable[[int], bool], listbox.selection_includes)
            clicked_index = nearest(event.y)

            def record_selection() -> None:
                if refreshing or clicked_index < 0 or clicked_index >= len(visible_ids):
                    return
                clicked_id = visible_ids[clicked_index]
                if selection_includes(clicked_index):
                    selected_ids.add(clicked_id)
                    if clicked_id not in selection_order:
                        selection_order.append(clicked_id)
                else:
                    selected_ids.discard(clicked_id)
                    selection_order[:] = [
                        item_id for item_id in selection_order if item_id != clicked_id
                    ]
                update_order_label()

            listbox.after_idle(record_selection)

        listbox.bind("<ButtonRelease-1>", remember_selection_order)

        def refresh(*_: object) -> None:
            nonlocal refreshing
            query = search.get().casefold()
            refreshing = True
            try:
                listbox.delete(0, tk.END)
                visible_ids.clear()
                for item_id, value in zip(item_ids, values):
                    if query in value.casefold():
                        visible_ids.append(item_id)
                        listbox.insert(tk.END, value)
                        if item_id in selected_ids:
                            listbox.selection_set(tk.END)
            finally:
                refreshing = False
                update_order_label()

        search.trace_add("write", refresh)
        refresh()
        return listbox

    def _selected_ids(self, listbox: tk.Listbox, visible_ids: list[int]) -> list[int]:
        selection_order = (
            self._artist_selection_order
            if listbox is self._artist_list
            else self._tag_selection_order
        )
        if listbox is self._artist_list:
            return selection_order.copy()
        selected = {
            visible_ids[index]
            for index in cast(
                tuple[int, ...],
                listbox.curselection(),  # pyright: ignore[reportUnknownMemberType]
            )
        }
        ordered = [item_id for item_id in selection_order if item_id in selected]
        for item_id in selected:
            if item_id not in ordered:
                ordered.append(item_id)
        return ordered

    def _save(self) -> None:
        title = self._title.get().strip()
        try:
            minutes = int(self._minutes.get())
            seconds = int(self._seconds.get())
            disc_number = int(self._disc_number.get())
            track_number = int(self._track_number.get())
        except ValueError:
            minutes = seconds = disc_number = track_number = 0
        duration = minutes * 60 + seconds
        if (
            not title
            or minutes < 0
            or seconds < 0
            or seconds > 59
            or duration <= 0
            or disc_number < 1
            or track_number < 1
        ):
            messagebox.showwarning(
                self._language.get_phrase("song_invalid_title"),
                self._language.get_phrase("song_invalid_values"),
                parent=self,
            )
            return
        artist_ids = self._selected_ids(self._artist_list, self._visible_artist_ids)
        if not artist_ids:
            messagebox.showwarning(
                self._language.get_phrase("song_invalid_title"),
                self._language.get_phrase("song_invalid_values"),
                parent=self,
            )
            return
        try:
            with Session(engine) as session:
                song_id: int
                if self._song is None:
                    song = create_song(
                        session,
                        self._album_id,
                        title,
                        duration,
                        self._note.get().strip() or None,
                        disc_number,
                        track_number,
                        self._song_language_codes[self._song_language.current()],
                    )
                    song_id = song.id
                    for playlist_id, variable in self._playlist_variables.items():
                        if variable.get():
                            add_song(session, playlist_id, song.id)
                else:
                    song_id = self._song.id
                    update_song(
                        session,
                        self._song.id,
                        title,
                        duration,
                        self._note.get().strip() or None,
                        disc_number,
                        track_number,
                        self._song_language_codes[self._song_language.current()],
                    )
                update_song_artists_and_tags(
                    session,
                    song_id,
                    artist_ids,
                    self._selected_ids(self._tag_list, self._visible_tag_ids),
                )
        except IntegrityError:
            messagebox.showerror(
                self._language.get_phrase("song_duplicate_position_title"),
                self._language.get_phrase("song_duplicate_position"),
                parent=self,
            )
            return
        self._on_saved()
        self.destroy()

    def _delete(self) -> None:
        if self._song is None or not messagebox.askyesno(
            self._language.get_phrase("song_delete_title"),
            self._language.get_phrase("song_delete_warning"),
            parent=self,
        ):
            return
        with Session(engine) as session:
            delete_song(session, self._song.id)
        self._on_saved()
        self.destroy()
