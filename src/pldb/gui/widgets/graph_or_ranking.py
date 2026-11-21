lazy import tkinter as tk
lazy from collections.abc import Callable
lazy from tkinter import ttk

lazy import pygal

lazy from ...lang import Language
lazy from ...utils.fmt import percentage_formatter
lazy from ...utils.maths import to_percentage_dict
lazy from .graph import GraphWidget


class GraphOrRankingWidget(ttk.Frame):
    _language: Language
    _data: dict[str, float]
    _label_header: str
    _value_header: str
    _label_formatter: Callable[[str], str]
    _value_formatter: Callable[[float], str]
    _item_widget_factory: Callable[[tk.Misc, str], ttk.Widget] | None
    _mode: ttk.Combobox
    _content: ttk.Frame
    _graph_widget: GraphWidget
    _ranking_view: ttk.Frame
    _canvas: tk.Canvas | None
    _percentages: dict[str, float]

    def __init__(
        self,
        parent: tk.Misc,
        graph: pygal.AnyGraph,
        data: dict[str, float],
        language: Language,
        label_header: str,
        value_header: str,
        label_formatter: Callable[[str], str],
        value_formatter: Callable[[float], str],
        item_widget_factory: Callable[[tk.Misc, str], ttk.Widget] | None = None,
    ) -> None:
        super().__init__(parent)
        self._language = language
        self._canvas = None
        self._data = data
        self._label_header = label_header
        self._value_header = value_header
        self._label_formatter = label_formatter
        self._value_formatter = value_formatter
        self._item_widget_factory = item_widget_factory
        self._percentages = to_percentage_dict(data, pretty=False)

        mode_frame = ttk.Frame(self)
        mode_frame.pack(fill=tk.X, padx=12, pady=(8, 0))
        ttk.Label(mode_frame, text=language.get_phrase("stats_display_as")).pack(
            side=tk.LEFT, padx=(0, 8)
        )
        self._mode = ttk.Combobox(
            mode_frame,
            state="readonly",
            values=(
                language.get_phrase("stats_graph"),
                language.get_phrase("stats_ranking"),
            ),
            width=18,
        )
        self._mode.current(0)
        self._mode.pack(side=tk.LEFT)
        self._mode.bind("<<ComboboxSelected>>", self._mode_changed)

        self._content = ttk.Frame(self)
        self._content.pack(fill=tk.BOTH, expand=True)
        self._graph_widget = GraphWidget(self._content, graph, language)
        self._graph_widget.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
        self._ranking_view = self._build_ranking_view()
        self._ranking_view.pack_forget()

    def _build_ranking_view(self) -> ttk.Frame:
        view = ttk.Frame(self._content)
        view.rowconfigure(2, weight=1)
        view.columnconfigure(0, weight=1)

        value_width = max(
            len(self._value_header),
            max(
                (len(self._value_formatter(value)) for value in self._data.values()),
                default=0,
            ),
        )
        percentage_header = self._language.get_phrase("percentage")
        percentage_width = max(
            len(percentage_header),
            len(percentage_formatter(100)),
            max(
                (
                    len(percentage_formatter(value))
                    for value in self._percentages.values()
                ),
                default=0,
            ),
        )

        header = ttk.Frame(view)
        header.grid(row=0, column=0, sticky="ew", padx=12, pady=(8, 4))
        self._configure_columns(header)
        ttk.Label(header, text=self._label_header).grid(row=0, column=1, sticky="w")
        ttk.Label(
            header, text=self._value_header, anchor=tk.CENTER, width=value_width
        ).grid(row=0, column=2, padx=(8, 16), sticky="ew")
        ttk.Label(
            header,
            text=percentage_header,
            anchor=tk.CENTER,
            width=percentage_width,
        ).grid(row=0, column=3, padx=(8, 0), sticky="ew")

        total = sum(self._data.values())
        summary = ttk.Frame(view)
        summary.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 4))
        self._configure_columns(summary)
        ttk.Label(summary, text=self._language.get_phrase("total")).grid(
            row=0, column=1, sticky="w"
        )
        ttk.Label(
            summary,
            text=self._value_formatter(total),
            anchor=tk.CENTER,
            width=value_width,
        ).grid(row=0, column=2, padx=(8, 16), sticky="ew")
        ttk.Label(
            summary,
            text=percentage_formatter(100 if total else 0),
            anchor=tk.CENTER,
            width=percentage_width,
        ).grid(row=0, column=3, padx=(8, 0), sticky="ew")

        list_frame = ttk.Frame(view)
        list_frame.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 12))
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)
        self._canvas = tk.Canvas(list_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            list_frame, orient=tk.VERTICAL, command=self._scroll_canvas
        )
        self._canvas.configure(yscrollcommand=scrollbar.set)
        self._canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        right_padding = 12 + scrollbar.winfo_reqwidth()
        header.grid_configure(padx=(12, right_padding))
        summary.grid_configure(padx=(12, right_padding))

        rows = ttk.Frame(self._canvas)
        self._canvas.create_window((0, 0), window=rows, anchor="nw", tags=("rows",))
        rows.bind("<Configure>", self._update_scrollregion)
        self._canvas.bind("<Configure>", self._resize_rows)
        self._bind_mousewheel(self._canvas)
        self._bind_mousewheel(rows)

        sorted_data = sorted(
            self._data.items(),
            key=lambda item: (
                -item[1],
                self._label_formatter(item[0]).casefold(),
            ),
        )
        for key, value in sorted_data:
            row = ttk.Frame(rows)
            row.pack(fill=tk.X, pady=2)
            self._configure_columns(row)
            if self._item_widget_factory is not None:
                item_widget = self._item_widget_factory(row, key)
                item_widget.grid(row=0, column=0, padx=(0, 8), sticky="w")
                self._bind_mousewheel(item_widget)
            label = ttk.Label(row, text=self._label_formatter(key))
            label.grid(row=0, column=1, sticky="ew")
            value_label = ttk.Label(
                row,
                text=self._value_formatter(value),
                anchor=tk.CENTER,
                width=value_width,
            )
            value_label.grid(row=0, column=2, padx=(8, 16), sticky="ew")
            percentage_label = ttk.Label(
                row,
                text=percentage_formatter(self._percentages[key]),
                anchor=tk.CENTER,
                width=percentage_width,
            )
            percentage_label.grid(row=0, column=3, padx=(8, 0), sticky="ew")
            self._bind_mousewheel(label)
            self._bind_mousewheel(value_label)
            self._bind_mousewheel(percentage_label)
            self._bind_mousewheel(row)

        return view

    @staticmethod
    def _configure_columns(frame: ttk.Frame) -> None:
        frame.columnconfigure(0, minsize=26)
        frame.columnconfigure(1, weight=1)

    def _bind_mousewheel(self, widget: tk.Misc) -> None:
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            widget.bind(sequence, self._on_mousewheel)

    def _on_mousewheel(self, event: tk.Event) -> str:
        canvas = self._canvas
        assert canvas is not None
        if event.num == 4:
            units = -1
        elif event.num == 5:
            units = 1
        else:
            units = -event.delta // 120
            if units == 0:
                units = -1 if event.delta > 0 else 1
        canvas.yview_scroll(units, "units")
        return "break"

    def _mode_changed(self, _event: tk.Event) -> None:
        if self._mode.current() == 0:
            self._ranking_view.pack_forget()
            self._graph_widget.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
        else:
            self._graph_widget.pack_forget()
            self._ranking_view.pack(fill=tk.BOTH, expand=True)

    def _update_scrollregion(self, _event: tk.Event) -> None:
        canvas = self._canvas
        assert canvas is not None
        canvas.configure(scrollregion=canvas.bbox("all"))

    def _resize_rows(self, event: tk.Event) -> None:
        canvas = self._canvas
        assert canvas is not None
        canvas.itemconfigure("rows", width=event.width)

    def _scroll_canvas(self, *args: str) -> None:
        canvas = self._canvas
        assert canvas is not None
        canvas.yview(*args)  # pyright: ignore[reportUnknownMemberType]
