lazy import tkinter as tk
lazy from tkinter import ttk

lazy from ...lang import AVAILABLE_LANGUAGES, Language


class LanguageSelectDialog(tk.Toplevel):
    def __init__(self, parent: tk.Toplevel | tk.Tk, current_language: Language):
        super().__init__(parent)

        self.result: str
        self.title(current_language.get_phrase("language").capitalize())
        self.resizable(False, False)
        self._available_languages: dict[str, str] = {}
        for k, v in AVAILABLE_LANGUAGES.items():
            if k == current_language.code:
                v += f" ({current_language.get_phrase('current')})"
            self._available_languages[v] = k

        self._new_lang_code: tk.StringVar = tk.StringVar(value=current_language.code)

        ttk.Label(self, text="Select your language / seleccione su idioma").grid(
            row=0,
            column=0,
            padx=10,
            pady=(10, 5),
        )

        self._combo: ttk.Combobox = ttk.Combobox(
            self,
            textvariable=self._new_lang_code,
            values=tuple(self._available_languages.keys()),
            state="readonly",
        )
        self._combo.bind("<<ComboboxSelected>>", self._on_select_language)
        self._combo.grid(
            row=1,
            column=0,
            padx=10,
            pady=5,
        )

        ttk.Button(
            self,
            text="OK",
            command=self._accept,
        ).grid(
            row=2,
            column=0,
            padx=10,
            pady=(5, 10),
        )

        self.transient(parent)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self._ignore_close)

    def _ignore_close(self) -> None:
        pass

    def _on_select_language(self, _: tk.Event) -> None:
        shown = self._combo.get()
        self._new_lang_code.set(self._available_languages[shown])

    def _accept(self) -> None:
        self.result = self._new_lang_code.get()
        self.destroy()
