lazy import tkinter as tk
lazy from collections.abc import Callable
lazy from tkinter import ttk
lazy from typing import ClassVar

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
lazy from ..widgets.graph_or_ranking import GraphOrRankingWidget

_MAX_LABEL_LENGTH = 30


class StatsView(ttk.Frame):
    _language: Language
    _source_a: ttk.Combobox | None
    _source_b: ttk.Combobox | None
    _year_metrics_frame: ttk.Frame | None
    _compare_sets_button: ttk.Radiobutton | None
    _comparison_source_frame: ttk.Frame | None
    _comparison_frame: ttk.LabelFrame | None
    _result_frame: ttk.LabelFrame
    _selected_metric: tk.StringVar
    _comparison_metric: tk.StringVar
    _source_ids: dict[str, str]
    _result: GraphWidget | GraphOrRankingWidget | ttk.Label | None
    _album_upload_metrics_frame: ttk.Frame | None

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
        "stats_compare_sets",
    )
    _album_upload_metric_keys: ClassVar[tuple[str, ...]] = (
        "stats_album_upload_by_song_count",
        "stats_album_upload_by_duration",
    )
    _comparison_metric_keys: ClassVar[tuple[str, ...]] = (
        "stats_set_a_in_set_b",
        "stats_set_b_in_set_a",
    )

    def __init__(
        self, parent: tk.Misc, language: Language, on_back: Callable[[], None]
    ) -> None:
        super().__init__(parent, padding=20)
        self._language = language
        self._source_a = None
        self._source_b = None
        self._year_metrics_frame = None
        self._compare_sets_button = None
        self._comparison_source_frame = None
        self._comparison_frame = None
        self._source_ids = {}
        self._result = None
        self._album_upload_metrics_frame = None
        self._selected_metric = tk.StringVar(value=self._metric_keys[0])
        self._comparison_metric = tk.StringVar(value=self._comparison_metric_keys[0])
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

    def _build_metric_controls(self, parent: ttk.Frame) -> None:
        metric_box = ttk.LabelFrame(
            parent, text=self._language.get_phrase("stats_measure")
        )
        metric_box.pack(fill=tk.X)
        year_metric_keys = (
            "stats_years_by_song_count",
            "stats_years_by_duration",
        )
        self._year_metrics_frame = ttk.Frame(metric_box)
        for key in year_metric_keys:
            ttk.Radiobutton(
                self._year_metrics_frame,
                text=self._language.get_phrase(key),
                value=key,
                variable=self._selected_metric,
                command=self._metric_changed,
            ).pack(anchor="w", padx=8, pady=3)

        self._album_upload_metrics_frame = ttk.Frame(metric_box)
        for key in self._album_upload_metric_keys:
            ttk.Radiobutton(
                self._album_upload_metrics_frame,
                text=self._language.get_phrase(key),
                value=key,
                variable=self._selected_metric,
                command=self._metric_changed,
            ).pack(anchor="w", padx=8, pady=3)

        for key in self._metric_keys:
            if key in year_metric_keys or key in self._album_upload_metric_keys:
                continue
            button = ttk.Radiobutton(
                metric_box,
                text=self._language.get_phrase(key),
                value=key,
                variable=self._selected_metric,
                command=self._metric_changed,
            )
            button.pack(anchor="w", padx=8, pady=3)
            if key == "stats_compare_sets":
                self._compare_sets_button = button

        assert self._compare_sets_button is not None
        self._year_metrics_frame.pack(fill=tk.X, before=self._compare_sets_button)
        self._album_upload_metrics_frame.pack(
            fill=tk.X, before=self._compare_sets_button
        )

        self._comparison_frame = ttk.LabelFrame(
            metric_box, text=self._language.get_phrase("stats_comparison_measure")
        )
        for key in self._comparison_metric_keys:
            ttk.Radiobutton(
                self._comparison_frame,
                text=self._language.get_phrase(key),
                value=key,
                variable=self._comparison_metric,
                command=self._get_graphing_method(key),
            ).pack(anchor="w", padx=8, pady=3)

    def _source_changed(self, _event: tk.Event) -> None:
        assert self._source_a is not None
        assert self._year_metrics_frame is not None
        assert self._album_upload_metrics_frame is not None
        assert self._compare_sets_button is not None

        source_id = self._source_ids[self._source_a.get()]
        if source_id.startswith("album:"):
            self._year_metrics_frame.pack_forget()
            self._album_upload_metrics_frame.pack_forget()
            if (
                self._selected_metric.get().startswith("stats_years_by_")
                or self._selected_metric.get() in self._album_upload_metric_keys
            ):
                self._selected_metric.set("stats_artists_by_song_count")
        else:
            self._year_metrics_frame.pack(fill=tk.X, before=self._compare_sets_button)
            self._album_upload_metrics_frame.pack(
                fill=tk.X, before=self._compare_sets_button
            )

        self._metric_changed()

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

    def _metric_changed(self) -> None:
        assert self._comparison_source_frame is not None
        assert self._comparison_frame is not None
        if self._selected_metric.get() == "stats_compare_sets":
            self._comparison_source_frame.pack(fill=tk.X)
            self._comparison_frame.pack(fill=tk.X, padx=8, pady=(6, 8))
        else:
            self._comparison_source_frame.pack_forget()
            self._comparison_frame.pack_forget()
        selected_method = self._get_graphing_method(self._selected_metric.get())
        selected_method()

    def get_selected_song_set(self, selector: ttk.Combobox) -> tuple[str, set[Song]]:
        """Resolve a UI source to the set that future stats calculations will use."""
        source_id = self._source_ids[selector.get()]
        with Session(engine) as session:
            if source_id == "library":
                return self._language.get_phrase("entire_library"), get_all_songs_set(
                    session
                )
            if source_id.startswith("playlist:"):
                playlist_id = int(source_id.removeprefix("playlist:"))
                playlist = get_playlist(session, playlist_id)
                assert playlist
                return playlist.title, playlist.get_songs_set()
            album_id = int(source_id.removeprefix("album:"))
            album = get_album(session, album_id)
            assert album
            return str(album), set(album.songs)

    def _show_placeholder(self) -> None:
        self.display_result(
            ttk.Label(
                self._result_frame,
                text=self._language.get_phrase("stats_placeholder"),
                anchor="center",
            )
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
            GraphOrRankingWidget(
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
            GraphOrRankingWidget(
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
            GraphOrRankingWidget(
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
            GraphOrRankingWidget(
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
            GraphOrRankingWidget(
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
            GraphOrRankingWidget(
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
            GraphOrRankingWidget(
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

    def display_result(
        self, result: GraphWidget | GraphOrRankingWidget | ttk.Label
    ) -> None:
        """Replace the output with a stats result widget."""
        if self._result is not None:
            self._result.pack_forget()
        self._result = result
        self._result.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
