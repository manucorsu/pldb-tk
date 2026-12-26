lazy import tkinter as tk
lazy from collections.abc import Callable
lazy from tkinter import ttk
lazy from typing import ClassVar, cast

lazy import pygal
lazy from PIL import ImageTk
lazy from sqlalchemy.orm import Session

lazy from ...database.engine import engine
lazy from ...database.models import Song
lazy from ...database.repositories.albums import get_album, get_all_albums
lazy from ...database.repositories.playlists import get_all_playlists, get_playlist
lazy from ...database.repositories.songs import get_all_songs_set
lazy from ...lang import Language
lazy from ...utils.fmt import format_split_duration
lazy from ...utils.fonts import get_system_font
lazy from ...utils.graph import (
    make_hbar_ranking,
    make_pie,
    make_world_map,
    make_year_dateline,
)
lazy from ...utils.maths import split_duration
lazy from ..widgets.country_flag import get_country_flag_image
lazy from ..widgets.graph import GraphWidget
lazy from ..widgets.ranking import RankingWidget

_MAX_LABEL_LENGTH = 30


class StatsView(ttk.Frame):
    _language: Language
    _source_a: ttk.Combobox | None
    _source_b: ttk.Combobox | None
    _comparison_source_frame: ttk.Frame | None
    _result_frame: ttk.LabelFrame
    _source_ids: dict[str, str]
    _result: tk.Widget | None
    _operation: ttk.Combobox
    _metric: ttk.Combobox
    _value_mode: ttk.Combobox
    _display_mode: ttk.Combobox
    _generate_button: ttk.Button
    _metric_options: list[tuple[str, str]]
    _song_tree_sort: dict[str, bool]

    _metric_keys: ClassVar[tuple[str, ...]] = (
        "stats_artists_by_song_count",
        "stats_artists_by_duration",
        "stats_tags_by_song_count",
        "stats_tags_by_duration",
        "stats_countries_by_song_count",
        "stats_countries_by_duration",
        "stats_years_by_song_count",
        "stats_years_by_duration",
        "stats_song_languages_by_song_count",
        "stats_song_languages_by_duration",
        "stats_album_upload_by_song_count",
        "stats_album_upload_by_duration",
    )

    def __init__(
        self, parent: tk.Misc, language: Language, on_back: Callable[[], None]
    ) -> None:
        super().__init__(parent, padding=20)
        self._language = language
        self._source_a = None
        self._source_b = None
        self._comparison_source_frame = None
        self._source_ids = {}
        self._song_tree_sort = {}
        self._result = None
        self._operation = cast(ttk.Combobox, object())
        self._metric = cast(ttk.Combobox, object())
        self._value_mode = cast(ttk.Combobox, object())
        self._display_mode = cast(ttk.Combobox, object())
        self._generate_button = cast(ttk.Button, object())
        self._metric_options = []
        self._build(on_back)

    def _build(self, on_back: Callable[[], None]) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.columnconfigure(1, weight=1)
        ttk.Button(
            header, text=self._language.get_phrase("menu_back"), command=on_back
        ).grid(row=0, column=0, padx=(0, 12))
        ttk.Label(
            header,
            text=self._language.get_phrase("stats_title"),
            font=(get_system_font(), 16, "bold"),
        ).grid(row=0, column=1)

        content = ttk.Frame(self)
        content.grid(row=1, column=0, sticky="nsew")
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        controls = ttk.Frame(content)
        controls.grid(row=0, column=0, sticky="ns", padx=(0, 20))
        self._build_source_controls(controls)
        self._build_metric_controls(controls)

        self._result_frame = ttk.LabelFrame(
            content, text=self._language.get_phrase("stats_result")
        )
        self._result_frame.grid(row=0, column=1, sticky="nsew")
        self._result_frame.columnconfigure(0, weight=1)
        self._result_frame.rowconfigure(0, weight=1)
        self._show_placeholder()

    def _build_source_controls(self, parent: ttk.Frame) -> None:
        sources = self._load_sources()
        source_box = ttk.LabelFrame(
            parent, text=self._language.get_phrase("stats_song_set")
        )
        source_box.pack(fill=tk.X, pady=(0, 12))
        ttk.Label(source_box, text=self._language.get_phrase("stats_primary_set")).pack(
            anchor="w", padx=8, pady=(8, 2)
        )
        self._source_a = ttk.Combobox(
            source_box, state="readonly", values=list(sources.keys()), width=28
        )
        self._source_a.pack(fill=tk.X, padx=8, pady=(0, 8))
        self._source_a.current(0)

        ttk.Label(
            source_box, text=self._language.get_phrase("stats_set_operation")
        ).pack(anchor="w", padx=8, pady=(0, 2))
        self._operation = ttk.Combobox(
            source_box,
            state="readonly",
            width=28,
            values=[
                self._language.get_phrase("stats_no_operation"),
                self._language.get_phrase("stats_intersection"),
                self._language.get_phrase("stats_union"),
            ],
        )
        self._operation.current(0)
        self._operation.pack(fill=tk.X, padx=8, pady=(0, 8))
        self._comparison_source_frame = ttk.Frame(source_box)
        ttk.Label(
            self._comparison_source_frame,
            text=self._language.get_phrase("stats_comparison_set"),
        ).pack(anchor="w", padx=8, pady=(0, 2))
        self._source_b = ttk.Combobox(
            self._comparison_source_frame,
            state="readonly",
            values=list(sources.keys()),
            width=28,
        )
        self._source_b.pack(fill=tk.X, padx=8, pady=(0, 8))
        self._source_b.current(0)
        self._source_ids = {label: source_id for label, source_id in sources.items()}
        self._source_a.bind("<<ComboboxSelected>>", self._source_changed)
        self._operation.bind("<<ComboboxSelected>>", self._operation_changed)
        self._source_b.bind("<<ComboboxSelected>>", self._selection_changed)

    def _build_metric_controls(self, parent: ttk.Frame) -> None:
        metric_box = ttk.LabelFrame(
            parent, text=self._language.get_phrase("stats_measure")
        )
        metric_box.pack(fill=tk.X)
        self._metric_options = [
            (
                key,
                self._language.get_phrase(
                    key.removesuffix("_by_song_count") + "_metric"
                ),
            )
            for key in self._metric_keys
            if key.endswith("_by_song_count")
        ]
        self._metric = ttk.Combobox(
            metric_box,
            state="readonly",
            width=34,
            values=[label for _, label in self._metric_options],
        )
        self._metric.current(0)
        self._metric.pack(fill=tk.X, padx=8, pady=8)
        self._value_mode = ttk.Combobox(
            metric_box,
            state="readonly",
            width=34,
            values=[
                self._language.get_phrase("song_count"),
                self._language.get_phrase("sum_of_durations"),
            ],
        )
        self._value_mode.current(0)
        self._display_mode = ttk.Combobox(
            metric_box,
            state="readonly",
            width=34,
            values=[
                self._language.get_phrase("table"),
                self._language.get_phrase("stats_graph"),
            ],
        )
        self._display_mode.current(0)
        self._generate_button = ttk.Button(
            metric_box,
            text=self._language.get_phrase("stats_generate"),
            command=self._generate,
        )
        self._generate_button.pack(fill=tk.X, padx=8, pady=8)
        self._metric.bind("<<ComboboxSelected>>", self._selection_changed)
        self._value_mode.bind("<<ComboboxSelected>>", self._selection_changed)
        self._display_mode.bind("<<ComboboxSelected>>", self._selection_changed)
        self._update_optional_controls()

    def _source_changed(self, _event: tk.Event) -> None:
        assert self._source_a is not None
        self._selection_changed()

    def _operation_changed(self, _event: tk.Event) -> None:
        assert self._comparison_source_frame is not None
        if self._operation.current() == 0:
            self._comparison_source_frame.pack_forget()
        else:
            self._comparison_source_frame.pack(fill=tk.X)
        self._update_optional_controls()

    def _selection_changed(self, _event: tk.Event | None = None) -> None:
        self._update_optional_controls()

    def _update_optional_controls(self) -> None:
        selected_index = self._metric.current()
        if selected_index < 0 or selected_index >= len(self._metric_options):
            self._value_mode.pack_forget()
            self._display_mode.pack_forget()
        else:
            metric_key = self._metric_options[selected_index][0]
            family = metric_key.removesuffix("_by_song_count").removesuffix(
                "_by_duration"
            )
            self._value_mode.pack_forget()
            if any(key == family + "_by_duration" for key in self._metric_keys):
                self._value_mode.pack(
                    fill=tk.X, padx=8, pady=(0, 8), before=self._generate_button
                )
            self._display_mode.pack_forget()
            if family in {
                "stats_artists",
                "stats_countries",
                "stats_song_languages",
                "stats_album_upload",
            }:
                self._display_mode.pack(
                    fill=tk.X, padx=8, pady=(0, 8), before=self._generate_button
                )
        values = [label for _, label in self._metric_options]
        if self._operation.current() != 0:
            values += [
                self._language.get_phrase("stats_set_songs"),
                self._language.get_phrase("stats_subset_check"),
            ]
        selected = self._metric.get()
        self._metric.configure(values=values)
        if selected in values:
            self._metric.set(selected)
        elif values:
            self._metric.current(0)
            self._update_optional_controls()

    def _generate(self) -> None:
        selected = self._metric.get()
        if selected == self._language.get_phrase("stats_set_songs"):
            self._show_set_songs()
            return
        if selected == self._language.get_phrase("stats_subset_check"):
            self._show_subset_result()
            return
        key = next(key for key, label in self._metric_options if label == selected)
        family = key.removesuffix("_by_song_count").removesuffix("_by_duration")
        suffix = "_by_duration" if self._value_mode.current() == 1 else "_by_song_count"
        candidate = family + suffix
        if any(candidate == existing for existing, _ in self._metric_options):
            key = candidate
        self._get_graphing_method(key)()

    def _load_sources(self) -> dict[str, str]:
        with Session(engine) as session:
            playlists = get_all_playlists(session)
            albums = get_all_albums(session)
        sources = {self._language.get_phrase("entire_library"): "library"}
        sources.update(
            {
                f"{self._language.get_phrase('playlist')}: {playlist.title}": f"playlist:{playlist.id}"
                for playlist in playlists
            }
        )
        sources.update(
            {
                f"{self._language.get_phrase('album_title')}: {album}": f"album:{album.id}"
                for album in albums
            }
        )
        return sources

    def get_selected_song_set(self, selector: ttk.Combobox) -> tuple[str, set[Song]]:
        """Resolve a UI source to the set that future stats calculations will use."""
        source_id = self._source_ids[selector.get()]
        with Session(engine) as session:
            if source_id == "library":
                label, song_set = (
                    self._language.get_phrase("entire_library"),
                    get_all_songs_set(session),
                )
            elif source_id.startswith("playlist:"):
                playlist_id = int(source_id.removeprefix("playlist:"))
                playlist = get_playlist(session, playlist_id)
                assert playlist
                label, song_set = playlist.title, playlist.get_songs_set()
            else:
                album_id = int(source_id.removeprefix("album:"))
                album = get_album(session, album_id)
                assert album
                label, song_set = str(album), set(album.songs)
            if selector is self._source_a and self._operation.current() != 0:
                assert self._source_b is not None
                other_label, other_set = self.get_selected_song_set(self._source_b)
                operation = "∩" if self._operation.current() == 1 else "∪"
                label = f"{label} {operation} {other_label}"
                other_ids = {song.id for song in other_set}
                if operation == "∩":
                    song_set = {song for song in song_set if song.id in other_ids}
                else:
                    songs_by_id = {song.id: song for song in song_set}
                    songs_by_id.update({song.id: song for song in other_set})
                    song_set = set(songs_by_id.values())
            return label, song_set

    def _show_set_songs(self) -> None:
        assert self._source_a is not None and self._source_b is not None
        _, songs = self.get_selected_song_set(self._source_a)
        self._show_song_tree(songs, None)

    def _show_subset_result(self) -> None:
        assert self._source_a is not None and self._source_b is not None
        _, songs_a = self._get_single_source_set(self._source_a)
        _, songs_b = self._get_single_source_set(self._source_b)
        ids_a = {song.id for song in songs_a}
        excess = {song for song in songs_b if song.id not in ids_a}
        frame = ttk.Frame(self._result_frame)
        text = (
            self._language.get_phrase("stats_subset_yes")
            if not excess
            else self._language.get_phrase("stats_subset_no")
        )
        ttk.Label(frame, text=text, font=(get_system_font(), 14, "bold")).pack(pady=12)
        if excess:
            self._show_song_tree(excess, frame)
            self.display_result(frame)
        else:
            self.display_result(frame)

    def _get_single_source_set(self, selector: ttk.Combobox) -> tuple[str, set[Song]]:
        operation = self._operation.current()
        try:
            self._operation.current(0)
            return self.get_selected_song_set(selector)
        finally:
            self._operation.current(operation)

    def _show_song_tree(self, songs: set[Song], parent: ttk.Frame | None) -> None:
        frame = parent or ttk.Frame(self._result_frame)
        tree = ttk.Treeview(frame, columns=("artist", "album"), show="tree headings")
        tree.heading("#0", text=self._language.get_phrase("song_title_label"))
        tree.heading("artist", text=self._language.get_phrase("artist").title())
        tree.heading("album", text=self._language.get_phrase("album_title"))
        for column in ("#0", "artist", "album"):
            tree.heading(
                column, command=lambda col=column: self._sort_song_tree(tree, col)
            )
        for song in sorted(songs, key=lambda item: item.title.casefold()):
            tree.insert(
                "",
                tk.END,
                text=song.title,
                values=(song.get_artists()[0].name, song.album.title),
            )
        scrollbar = ttk.Scrollbar(
            frame,
            orient=tk.VERTICAL,
            command=cast(Callable[..., tuple[float, float] | None], tree.yview),
        )
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        if parent is None:
            self.display_result(frame)

    def _sort_song_tree(self, tree: ttk.Treeview, column: str) -> None:
        items = [
            (
                tree.set(item, column) if column != "#0" else tree.item(item, "text"),
                item,
            )
            for item in tree.get_children("")
        ]
        descending = self._song_tree_sort.get(column, False)
        items.sort(key=lambda pair: pair[0].casefold(), reverse=descending)
        self._song_tree_sort[column] = not descending
        for index, (_, item) in enumerate(items):
            tree.move(item, "", index)

    def _show_placeholder(self) -> None:
        self.display_result(
            ttk.Label(
                self._result_frame,
                text=self._language.get_phrase("stats_placeholder"),
                anchor="center",
            )
        )

    def _create_report_widget(
        self,
        parent: tk.Misc,
        graph_factory: Callable[[], pygal.AnyGraph],
        data: dict[str, float],
        language: Language,
        label_header: str,
        value_header: str,
        label_formatter: Callable[[str], str],
        value_formatter: Callable[[float], str],
        item_image_factory: Callable[[tk.Misc, str], ImageTk.PhotoImage | None]
        | None = None,
    ) -> tk.Widget:
        if self._display_mode.get() == self._language.get_phrase("stats_graph"):
            return GraphWidget(parent, graph_factory(), language)
        return RankingWidget(
            parent,
            data,
            language,
            label_header,
            value_header,
            label_formatter,
            value_formatter,
            item_image_factory,
        )

    def _show_artists_by_song_count(self) -> None:
        assert self._source_a is not None
        set_label, song_set = self.get_selected_song_set(self._source_a)
        data: dict[str, float] = {}
        artist_countries: dict[str, str | None] = {}

        for song in song_set:
            artist = song.get_artists()[0]
            song_main_artist = artist.name
            artist_countries.setdefault(song_main_artist, artist.country_code)
            if song_main_artist in data:
                data[song_main_artist] += 1
            else:
                data[song_main_artist] = 1

        return self.display_result(
            self._create_report_widget(
                self._result_frame,
                graph_factory=lambda: make_pie(
                    title=self._language.get_composite_phrase(
                        keys=["stats_artists_by_song_count", "in_song_set"],
                        after=f": {set_label}",
                    ),
                    language=self._language,
                    data=data,
                    as_percentage=True,
                ),
                data=data,
                language=self._language,
                label_header=self._language.get_phrase("artist").title(),
                value_header=self._language.get_phrase("song_count"),
                label_formatter=self._truncate_str,
                value_formatter=lambda value: str(int(value)),
                item_image_factory=lambda parent, name: get_country_flag_image(
                    parent, artist_countries.get(name) or ""
                ),
            )
        )

    def _show_artists_by_duration(self) -> None:
        assert self._source_a is not None
        set_label, song_set = self.get_selected_song_set(self._source_a)
        data: dict[str, float] = {}
        artist_countries: dict[str, str | None] = {}

        for song in song_set:
            artist = song.get_artists()[0]
            song_main_artist = artist.name
            artist_countries.setdefault(song_main_artist, artist.country_code)
            if song_main_artist in data:
                data[song_main_artist] += song.duration
            else:
                data[song_main_artist] = song.duration

        return self.display_result(
            self._create_report_widget(
                self._result_frame,
                graph_factory=lambda: make_pie(
                    title=self._language.get_composite_phrase(
                        keys=["stats_artists_by_duration", "in_song_set"],
                        after=f": {set_label}",
                    ),
                    language=self._language,
                    data=data,
                    as_percentage=True,
                ),
                data=data,
                language=self._language,
                label_header=self._language.get_phrase("artist").title(),
                value_header=self._language.get_phrase("sum_of_durations"),
                label_formatter=self._truncate_str,
                value_formatter=lambda value: format_split_duration(
                    *split_duration(int(value), "hh:mm:ss")
                ),
                item_image_factory=lambda parent, name: get_country_flag_image(
                    parent, artist_countries.get(name) or ""
                ),
            )
        )

    def _show_tags_by_song_count(self) -> None:
        assert self._source_a is not None
        set_label, song_set = self.get_selected_song_set(self._source_a)
        data: dict[str, float] = {}

        for song in song_set:
            for tag in song.tags:
                tag_name = (
                    tag.name if not tag.builtin else self._language.get_phrase(tag.name)
                )
                if tag_name in data:
                    data[tag_name] += 1
                else:
                    data[tag_name] = 1

        chart = make_hbar_ranking(
            title=self._language.get_composite_phrase(
                keys=["stats_tags_by_song_count", "in_song_set"],
                after=f": {set_label}",
            ),
            language=self._language,
            data=data,
        )

        return self.display_result(
            GraphWidget(self._result_frame, chart, self._language)
        )

    def _show_tags_by_duration(self) -> None:
        assert self._source_a is not None
        set_label, song_set = self.get_selected_song_set(self._source_a)
        data: dict[str, float] = {}

        for song in song_set:
            for tag in song.tags:
                tag_name = (
                    tag.name if not tag.builtin else self._language.get_phrase(tag.name)
                )
                if tag_name in data:
                    data[tag_name] += song.duration
                else:
                    data[tag_name] = song.duration

        chart = make_hbar_ranking(
            title=self._language.get_composite_phrase(
                keys=["stats_tags_by_duration", "in_song_set"],
                after=f": {set_label}",
            ),
            language=self._language,
            data=data,
        )

        return self.display_result(
            GraphWidget(self._result_frame, chart, self._language)
        )

    def _show_artists_countries_by_song_count(self) -> None:
        assert self._source_a is not None
        set_label, song_set = self.get_selected_song_set(self._source_a)
        data: dict[str, float] = {}
        ranking_data: dict[str, float] = {}

        for song in song_set:
            song_main_artist = song.get_artists()[0]
            country = song_main_artist.country_code
            ranking_country = country or ""
            ranking_data[ranking_country] = ranking_data.get(ranking_country, 0) + 1
            if country:
                if country in data:
                    data[country] += 1
                else:
                    data[country] = 1

            # Artists with no country code are omitted from the map.

        return self.display_result(
            self._create_report_widget(
                self._result_frame,
                graph_factory=lambda: make_world_map(
                    title=self._language.get_composite_phrase(
                        keys=["stats_countries_by_song_count", "in_song_set"],
                        after=f": {set_label}",
                    ),
                    label=self._language.get_phrase("song_count"),
                    language=self._language,
                    data=data,
                    as_percentage=True,
                ),
                data=ranking_data,
                language=self._language,
                label_header=self._language.get_phrase("country"),
                value_header=self._language.get_phrase("song_count"),
                label_formatter=self._format_country_label,
                value_formatter=lambda value: str(int(value)),
                item_image_factory=lambda parent, code: get_country_flag_image(
                    parent, code
                ),
            )
        )

    def _show_artists_countries_by_duration(self) -> None:
        assert self._source_a is not None
        set_label, song_set = self.get_selected_song_set(self._source_a)
        data: dict[str, float] = {}
        ranking_data: dict[str, float] = {}

        for song in song_set:
            song_main_artist = song.get_artists()[0]
            country = song_main_artist.country_code
            ranking_country = country or ""
            ranking_data[ranking_country] = (
                ranking_data.get(ranking_country, 0) + song.duration
            )
            if country:
                if country in data:
                    data[country] += song.duration
                else:
                    data[country] = song.duration

            # Artists with no country code are omitted from the map.

        return self.display_result(
            self._create_report_widget(
                self._result_frame,
                graph_factory=lambda: make_world_map(
                    title=self._language.get_composite_phrase(
                        keys=["stats_countries_by_duration", "in_song_set"],
                        after=f": {set_label}",
                    ),
                    label=self._language.get_phrase("sum_of_durations_pct"),
                    language=self._language,
                    data=data,
                    as_percentage=True,
                ),
                data=ranking_data,
                language=self._language,
                label_header=self._language.get_phrase("country"),
                value_header=self._language.get_phrase("sum_of_durations"),
                label_formatter=self._format_country_label,
                value_formatter=lambda value: format_split_duration(
                    *split_duration(int(value), "hh:mm:ss")
                ),
                item_image_factory=lambda parent, code: get_country_flag_image(
                    parent, code
                ),
            )
        )

    def _format_country_label(self, code: str) -> str:
        if not code:
            return self._language.get_phrase("unknown")
        name = self._language.get_isocountry_name(code)
        return code.upper() if len(name) >= _MAX_LABEL_LENGTH else name

    def _truncate_str(self, text: str, max_length: int | None = None) -> str:
        """Truncate a string to a maximum length, adding ellipsis if necessary."""
        if max_length is None:
            max_length = _MAX_LABEL_LENGTH
        if len(text) <= max_length:
            return text
        return text[: max_length - 1] + "\u2026"  # Ellipsis character

    def _show_years_by_song_count(self) -> None:
        assert self._source_a is not None
        set_label, song_set = self.get_selected_song_set(self._source_a)
        data: dict[int, float] = {}

        for song in song_set:
            year = song.album.year
            if year is not None:
                data[year] = data.get(year, 0) + 1

        chart = make_year_dateline(
            title=self._language.get_composite_phrase(
                keys=["stats_years_by_song_count", "in_song_set"],
                after=f": {set_label}",
            ),
            data=dict(sorted(data.items())),
        )

        return self.display_result(
            GraphWidget(self._result_frame, chart, self._language)
        )

    def _show_years_by_duration(self) -> None:
        assert self._source_a is not None
        set_label, song_set = self.get_selected_song_set(self._source_a)
        data: dict[int, float] = {}

        for song in song_set:
            year = song.album.year
            if year is not None:
                data[year] = data.get(year, 0) + song.duration

        chart = make_year_dateline(
            title=self._language.get_composite_phrase(
                keys=["stats_years_by_duration", "in_song_set"],
                after=f": {set_label}",
            ),
            data=dict(sorted(data.items())),
        )

        return self.display_result(
            GraphWidget(self._result_frame, chart, self._language)
        )

    def _show_song_languages_by_song_count(self) -> None:
        assert self._source_a is not None
        set_label, song_set = self.get_selected_song_set(self._source_a)
        data: dict[str, float] = {}

        for song in song_set:
            language = song.language
            if language is None:
                language = self._language.get_phrase("instrumental")
            else:
                language = self._language.get_phrase(f"lang_{language}")
            data[language] = data.get(language, 0) + 1

        self.display_result(
            self._create_report_widget(
                self._result_frame,
                graph_factory=lambda: make_pie(
                    title=self._language.get_composite_phrase(
                        keys=["stats_song_languages_by_song_count", "in_song_set"],
                        after=f": {set_label}",
                    ),
                    data=dict(sorted(data.items())),
                    language=self._language,
                    as_percentage=True,
                ),
                data=data,
                language=self._language,
                label_header=self._language.get_phrase("language").capitalize(),
                value_header=self._language.get_phrase("song_count"),
                label_formatter=self._truncate_str,
                value_formatter=lambda value: str(int(value)),
            )
        )

    def _show_song_languages_by_duration(self) -> None:
        assert self._source_a is not None
        set_label, song_set = self.get_selected_song_set(self._source_a)
        data: dict[str, float] = {}

        for song in song_set:
            language = song.language
            if language is None:
                language = self._language.get_phrase("instrumental")
            else:
                language = self._language.get_phrase(f"lang_{language}")
            data[language] = data.get(language, 0) + song.duration

        self.display_result(
            self._create_report_widget(
                self._result_frame,
                graph_factory=lambda: make_pie(
                    title=self._language.get_composite_phrase(
                        keys=["stats_song_languages_by_duration", "in_song_set"],
                        after=f": {set_label}",
                    ),
                    data=dict(sorted(data.items())),
                    language=self._language,
                    as_percentage=True,
                ),
                data=data,
                language=self._language,
                label_header=self._language.get_phrase("language").capitalize(),
                value_header=self._language.get_phrase("sum_of_durations"),
                label_formatter=self._truncate_str,
                value_formatter=lambda value: format_split_duration(
                    *split_duration(int(value), "hh:mm:ss")
                ),
            )
        )

    def _show_songs_by_album_upload(self, metric_key: str) -> None:
        assert self._source_a is not None
        set_label, song_set = self.get_selected_song_set(self._source_a)
        manually_uploaded = self._language.get_phrase("manually_uploaded")
        not_manually_uploaded = self._language.get_phrase("not_manually_uploaded")
        by_duration = metric_key == "stats_album_upload_by_duration"
        data: dict[str, float] = {
            manually_uploaded: 0,
            not_manually_uploaded: 0,
        }
        for song in song_set:
            value = song.duration if by_duration else 1
            category = (
                manually_uploaded
                if song.album.uploaded_manually
                else not_manually_uploaded
            )
            data[category] += value

        value_header = self._language.get_phrase(
            "sum_of_durations" if by_duration else "song_count"
        )
        value_formatter: Callable[[float], str]
        if by_duration:
            value_formatter = lambda value: format_split_duration(
                *split_duration(int(value), "hh:mm:ss")
            )
        else:
            value_formatter = lambda value: str(int(value))

        self.display_result(
            self._create_report_widget(
                self._result_frame,
                graph_factory=lambda: make_pie(
                    title=self._language.get_composite_phrase(
                        keys=[metric_key, "in_song_set"],
                        after=f": {set_label}",
                    ),
                    data=data,
                    language=self._language,
                    as_percentage=True,
                ),
                data=data,
                language=self._language,
                label_header=self._language.get_phrase("upload_status"),
                value_header=value_header,
                label_formatter=self._truncate_str,
                value_formatter=value_formatter,
            )
        )

    def _get_graphing_method(self, metric_key: str) -> Callable[[], None]:
        match metric_key:
            case "stats_artists_by_song_count":
                return self._show_artists_by_song_count
            case "stats_artists_by_duration":
                return self._show_artists_by_duration
            case "stats_tags_by_song_count":
                return self._show_tags_by_song_count
            case "stats_tags_by_duration":
                return self._show_tags_by_duration
            case "stats_countries_by_song_count":
                return self._show_artists_countries_by_song_count
            case "stats_countries_by_duration":
                return self._show_artists_countries_by_duration
            case "stats_years_by_song_count":
                return self._show_years_by_song_count
            case "stats_years_by_duration":
                return self._show_years_by_duration
            case "stats_song_languages_by_song_count":
                return self._show_song_languages_by_song_count
            case "stats_song_languages_by_duration":
                return self._show_song_languages_by_duration
            case "stats_album_upload_by_song_count":
                return lambda: self._show_songs_by_album_upload(metric_key)
            case "stats_album_upload_by_duration":
                return lambda: self._show_songs_by_album_upload(metric_key)
            case _:
                return self._show_placeholder

    def display_result(self, result: tk.Widget) -> None:
        """Replace the output with a stats result widget."""
        if self._result is not None:
            self._result.pack_forget()
        self._result = result
        self._result.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
