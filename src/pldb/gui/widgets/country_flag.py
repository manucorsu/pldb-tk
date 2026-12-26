import tkinter as tk
from importlib.resources import files
from tkinter import ttk
lazy from functools import lru_cache
lazy from io import BytesIO
lazy from weakref import WeakKeyDictionary

lazy from PIL import Image, ImageTk

_photo_image_cache: WeakKeyDictionary[tk.Misc, dict[str, ImageTk.PhotoImage]] = (
    WeakKeyDictionary()
)


@lru_cache(maxsize=256)
def _load_flag_image(country_code: str) -> Image.Image | None:
    try:
        flag_data = (
            files("pldb")
            .joinpath("assets", "flags", f"{country_code}.png")
            .read_bytes()
        )
        with Image.open(BytesIO(flag_data)) as image:
            image.thumbnail((18, 14))
            return image.copy()
    except OSError:
        return None


def get_country_flag_image(
    master: tk.Misc, country_code: str
) -> ImageTk.PhotoImage | None:
    if (
        len(country_code) != 2
        or not country_code.isascii()
        or not country_code.isalpha()
    ):
        return None

    country_code = country_code.lower()
    root = master.winfo_toplevel()
    cache = _photo_image_cache.setdefault(root, {})
    if country_code not in cache:
        image = _load_flag_image(country_code)
        if image is None:
            return None
        cache[country_code] = ImageTk.PhotoImage(image, master=root)
    return cache[country_code]


class CountryFlag(ttk.Label):
    _image: ImageTk.PhotoImage | None

    def __init__(self, parent: tk.Misc, country_code: str) -> None:
        super().__init__(parent)
        self._image = get_country_flag_image(self, country_code)
        if self._image is not None:
            self.configure(image=self._image)
