import tkinter as tk
lazy from importlib.resources import files
lazy from tkinter import ttk

lazy from ...constants import APP_AUTHOR, APP_NAME, APP_VERSION
lazy from ...lang import Language
lazy from .license_viewer import LicenseDialog


class AboutDialog(tk.Toplevel):
    def __init__(self, parent: tk.Tk | tk.Toplevel, language: Language) -> None:
        super().__init__(parent)
        self.title(language.get_phrase("about"))
        self.resizable(False, False)
        self.geometry("360x440")

        source_logo = tk.PhotoImage(
            file=str(files("pldb").joinpath("assets", "pldb-logo.png"))
        )
        logo = source_logo.subsample(8, 8)
        self._logo: tk.PhotoImage = logo
        ttk.Label(self, image=logo).pack(pady=(16, 8))
        ttk.Label(self, text=APP_NAME, font=("TkDefaultFont", 16, "bold")).pack()
        ttk.Label(
            self, text=language.get_phrase("app_version").format(version=APP_VERSION)
        ).pack(pady=(2, 4))
        ttk.Label(
            self,
            text=language.get_phrase("by_author").format(author=APP_AUTHOR["full"]),
        ).pack(pady=(0, 12))
        ttk.Label(self, text=language.get_phrase("licensed_under_mit")).pack(
            pady=(0, 8)
        )
        ttk.Button(
            self,
            text=language.get_phrase("show_full_license"),
            command=lambda: LicenseDialog(
                self,
                language,
                files("pldb").joinpath("assets", "licenses", "LICENSE"),
            ),
        ).pack(pady=(0, 8))
        ttk.Button(
            self,
            text=language.get_phrase("third_party_licenses"),
            command=lambda: LicenseDialog(
                self,
                language,
                files("pldb").joinpath("assets", "licenses", "THIRDPARTYLICENSES"),
                title=language.get_phrase("third_party_licenses"),
            ),
        ).pack(pady=(0, 20))
        ttk.Button(
            self,
            text=language.get_phrase("close"),
            command=self.destroy,
        ).pack(pady=(0, 16))

        self.transient(parent)
        self.grab_set()
