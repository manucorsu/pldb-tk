import tkinter as tk
lazy from collections.abc import Callable
lazy from pathlib import Path
lazy from tkinter import messagebox, ttk
lazy from typing import cast

lazy from ...lang import Language


class ThirdPartyLicensesDialog(tk.Toplevel):
    def __init__(self, parent: tk.Tk, language: Language) -> None:
        super().__init__(parent)
        self.title(language.get_phrase("third_party_licenses"))
        self.geometry("900x650")
        self.minsize(480, 320)

        license_path = Path(__file__).resolve().parents[4] / "THIRDPARTYLICENSES"
        try:
            contents = license_path.read_text(encoding="utf-8")
        except OSError as error:
            messagebox.showerror(
                language.get_phrase("third_party_licenses"),
                f"{license_path}\n\n{error}",
                parent=self,
            )
            self.destroy()
            return

        content_frame = ttk.Frame(self, padding=10)
        content_frame.pack(fill=tk.BOTH, expand=True)
        content_frame.rowconfigure(0, weight=1)
        content_frame.columnconfigure(0, weight=1)

        license_text = tk.Text(
            content_frame,
            wrap=tk.NONE,
            font="TkFixedFont",
            state=tk.DISABLED,
        )
        vertical_scrollbar = ttk.Scrollbar(
            content_frame,
            orient=tk.VERTICAL,
            command=cast(Callable[..., tuple[float, float] | None], license_text.yview),
        )
        horizontal_scrollbar = ttk.Scrollbar(
            content_frame,
            orient=tk.HORIZONTAL,
            command=cast(Callable[..., tuple[float, float] | None], license_text.xview),
        )
        license_text.configure(
            yscrollcommand=vertical_scrollbar.set,
            xscrollcommand=horizontal_scrollbar.set,
        )
        license_text.grid(row=0, column=0, sticky="nsew")
        vertical_scrollbar.grid(row=0, column=1, sticky="ns")
        horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
        license_text.configure(state=tk.NORMAL)
        license_text.insert("1.0", contents)
        license_text.configure(state=tk.DISABLED)

        ttk.Button(
            self,
            text=language.get_phrase("menu_back"),
            command=self.destroy,
        ).pack(pady=(0, 10))

        self.transient(parent)
        self.grab_set()
