import io
import tempfile
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import ttk

import pygal
import resvg_py
from lxml import etree
from lxml.etree import Element as LxmlElement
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
        graph_tree = self.graph.render_tree(force_uri_protocol="https")
        assert isinstance(graph_tree, LxmlElement)
        html_bytes: bytes = etree.tostring(
            graph_tree,
            method="html",
            encoding="utf-8",
        )

        with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as file:
            file.write(html_bytes)

        webbrowser.open_new(Path(file.name).as_uri())
