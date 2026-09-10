import io
import tkinter as tk
from tkinter import ttk

import pygal
import resvg_py
from PIL import Image, ImageTk

from ...lang import Language


class GraphWidget(ttk.Frame):
    """
    A Pygal graph rendered statically as a PNG.

    The graph can also be opened interactively in the user's
    default web browser.
    """

    def __init__(
        self, parent: tk.Misc, graph: pygal.AnyGraph, language: Language
    ) -> None:
        super().__init__(parent)

        self.graph: pygal.AnyGraph = graph

        self._image: Image.Image = self._render_graph()
        self._photo: ImageTk.PhotoImage = ImageTk.PhotoImage(self._image)

        self.image_label: ttk.Label = ttk.Label(self, image=self._photo)
        self.image_label.pack(fill="both", expand=True)

        self.browser_button: ttk.Button = ttk.Button(
            self,
            text=language.get_phrase("open_interactive_graph"),
            command=self._open_in_browser,
        )
        self.browser_button.pack(pady=5)

    def _render_graph(self) -> Image.Image:
        svg: str = self.graph.render(is_unicode=True)

        png_bytes: bytes = resvg_py.svg_to_bytes(
            svg_string=svg,
        )

        return Image.open(io.BytesIO(png_bytes))

    def _open_in_browser(self) -> None:
        self.graph.render_in_browser()
