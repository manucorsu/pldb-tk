lazy import tkinter as tk
lazy import tkinter.font as tkfont
lazy from collections.abc import Callable
lazy from tkinter import ttk

lazy import pygal
lazy from PIL import ImageTk

lazy from ...lang import Language
lazy from ...utils.fmt import percentage_formatter
lazy from .graph import GraphWidget


class GraphOrRankingWidget(ttk.Frame):
    _language: Language
    _data: dict[str, float]
    _label_header: str
    _value_header: str
    _label_formatter: Callable[[str], str]
    _value_formatter: Callable[[float], str]
    _item_image_factory: Callable[[tk.Misc, str], ImageTk.PhotoImage | None] | None
    _graph_factory: Callable[[], pygal.AnyGraph] | None
    _mode: ttk.Combobox
    _graph_widget: GraphWidget | None
    _ranking_view: ttk.Frame | None
    _tree: ttk.Treeview | None
    _item_images: dict[str, ImageTk.PhotoImage]

    def __init__(
        self,
        parent: tk.Misc,
        graph_factory: Callable[[], pygal.AnyGraph],
        data: dict[str, float],
        language: Language,
        label_header: str,
        value_header: str,
        label_formatter: Callable[[str], str],
        value_formatter: Callable[[float], str],
        item_image_factory: (
            Callable[[tk.Misc, str], ImageTk.PhotoImage | None] | None
        ) = None,
    ) -> None:
        super().__init__(parent)
        self._language = language
        self._data = data
        self._label_header = label_header
        self._value_header = value_header
        self._label_formatter = label_formatter
        self._value_formatter = value_formatter
        self._item_image_factory = item_image_factory
        self._item_images = {}
        self._tree = None
        self._graph_factory = graph_factory
        self._graph_widget = None

        mode_frame = ttk.Frame(self)
        mode_frame.pack(fill=tk.X, padx=12, pady=(8, 0))
        ttk.Label(mode_frame, text=language.get_phrase("stats_display_as")).pack(
            side=tk.LEFT, padx=(0, 8)
        )
        self._mode = ttk.Combobox(
            mode_frame,
            state="readonly",
            values=(
                language.get_phrase("table"),
                language.get_phrase("stats_graph"),
            ),
            width=18,
        )
        self._mode.current(0)
        self._mode.pack(side=tk.LEFT)
        self._mode.bind("<<ComboboxSelected>>", self._mode_changed)

        self._ranking_view = self._build_ranking_view()
        self._ranking_view.pack(fill=tk.BOTH, expand=True)

    def _build_ranking_view(self) -> ttk.Frame:
        view = ttk.Frame(self)
        view.rowconfigure(0, weight=1)
        view.columnconfigure(0, weight=1)

        total = sum(self._data.values())
        font = tkfont.nametofont("TkDefaultFont")
        value_width = (
            max(
                font.measure(self._value_header),
                font.measure(self._value_formatter(total)),
            )
            + 24
        )
        percentage_header = self._language.get_phrase("percentage")
        percentage_width = (
            max(
                font.measure(percentage_header),
                font.measure(percentage_formatter(100)),
            )
            + 8
        )

        tree = ttk.Treeview(
            view,
            columns=("value", "percentage"),
            show="tree headings",
            selectmode="none",
        )
        self._tree = tree
        tree.heading("#0", text=self._label_header, anchor=tk.CENTER)
        tree.heading("value", text=self._value_header, anchor=tk.CENTER)
        tree.heading("percentage", text=percentage_header, anchor=tk.CENTER)
        tree.column("#0", anchor=tk.W, minwidth=80, width=260, stretch=True)
        tree.column("value", anchor=tk.CENTER, minwidth=value_width, width=value_width)
        tree.column(
            "percentage",
            anchor=tk.CENTER,
            minwidth=percentage_width,
            width=percentage_width,
        )

        scrollbar = ttk.Scrollbar(view, orient=tk.VERTICAL, command=self._scroll_tree)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        tree.bind("<MouseWheel>", self._on_mousewheel)
        tree.bind("<Button-4>", self._on_mousewheel)
        tree.bind("<Button-5>", self._on_mousewheel)

        tree.insert(
            "",
            tk.END,
            text=self._language.get_phrase("total"),
            values=(
                self._value_formatter(total),
                percentage_formatter(100 if total else 0),
            ),
            tags=("total",),
        )

        sorted_data = sorted(
            self._data.items(),
            key=lambda item: (
                -item[1],
                self._label_formatter(item[0]).casefold(),
            ),
        )
        for key, value in sorted_data:
            image = (
                self._item_image_factory(tree, key)
                if self._item_image_factory is not None
                else None
            )
            if image is not None:
                self._item_images[key] = image
            total_percentage = value / total * 100 if total else 0
            tree.insert(
                "",
                tk.END,
                text=f" {self._label_formatter(key)}"
                if image is not None
                else self._label_formatter(key),
                image=image if image is not None else "",
                values=(
                    self._value_formatter(value),
                    percentage_formatter(total_percentage),
                ),
            )

        return view

    def _scroll_tree(self, *args: str) -> None:
        tree = self._tree
        assert tree is not None
        tree.yview(*args)  # pyright: ignore[reportUnknownMemberType]

    def _on_mousewheel(self, event: tk.Event) -> str:
        tree = self._tree
        assert tree is not None
        if event.num == 4:
            units = -1
        elif event.num == 5:
            units = 1
        else:
            units = -event.delta // 120
            if units == 0:
                units = -1 if event.delta > 0 else 1
        tree.yview_scroll(units, "units")
        return "break"

    def _mode_changed(self, _event: tk.Event) -> None:
        if self._mode.current() == 0:
            if self._graph_widget is not None:
                self._graph_widget.pack_forget()
            if self._ranking_view is None:
                self._ranking_view = self._build_ranking_view()
            self._ranking_view.pack(fill=tk.BOTH, expand=True)
        else:
            if self._ranking_view is not None:
                self._ranking_view.pack_forget()
            if self._graph_widget is None:
                assert self._graph_factory is not None
                self._graph_widget = GraphWidget(
                    self, self._graph_factory(), self._language
                )
                self._graph_factory = None
            self._graph_widget.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
