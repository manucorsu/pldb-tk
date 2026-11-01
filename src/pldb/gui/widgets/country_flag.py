import tkinter as tk
from tkinter import ttk
lazy from pathlib import Path

lazy from PIL import Image, ImageTk


class CountryFlag(ttk.Label):
    _image: ImageTk.PhotoImage | None

    def __init__(self, parent: tk.Misc, country_code: str) -> None:
        super().__init__(parent)
        self._image = None
        if (
            len(country_code) != 2
            or not country_code.isascii()
            or not country_code.isalpha()
        ):
            return

        flag_path = (
            Path(__file__).resolve().parents[4]
            / "assets"
            / "flags"
            / f"{country_code.lower()}.png"
        )
        try:
            with Image.open(flag_path) as image:
                image.thumbnail((18, 14))
                self._image = ImageTk.PhotoImage(image, master=self)
        except OSError:
            return
        self.configure(image=self._image)
