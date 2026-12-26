lazy import sys
lazy import tkinter as tk
lazy from importlib.resources import files
lazy from tkinter import ttk

lazy from sqlalchemy.orm import Session

lazy from ...constants import APP_NAME, APP_VERSION
lazy from ...database.engine import engine
lazy from ...database.repositories.config import get_config_or_create
lazy from ...lang import Language
lazy from ...utils.fonts import get_system_font
lazy from ..dialogs.about import AboutDialog
lazy from ..dialogs.language_select import LanguageSelectDialog
lazy from ..dialogs.tags import TagsDialog
lazy from ..widgets.graph_files import initialize_graph_html_storage
lazy from .albums import AlbumsView
lazy from .artists import ArtistsView
lazy from .playlists import PlaylistsView
lazy from .stats import StatsView


class MainWindow(tk.Tk):
    _finished_init: bool
    _app_title: str  # app name + version
    _app_logo: tk.PhotoImage

    def __init__(self) -> None:
        super().__init__()
        self._app_icon: tk.PhotoImage = tk.PhotoImage(
            file=str(files("pldb").joinpath("assets", "pldb-logo.png"))
        )
        self._app_logo = self._app_icon.subsample(16, 16)
        self.iconphoto(True, self._app_icon)
        if sys.platform == "win32":
            self.iconbitmap(  # pyright: ignore[reportUnknownMemberType]
                default=str(files("pldb").joinpath("assets", "pldb-logo.ico"))
            )
        initialize_graph_html_storage()
        self._finished_init = False

        lang_code = None
        with Session(engine) as session:
            config, created_now = get_config_or_create(session)
            lang_code = config.lang_code
        self._language: Language = Language(code=lang_code)
        if created_now:
            dialog = LanguageSelectDialog(self, current_language=self._language)
            self.wait_window(dialog)
            if dialog.result is not None:
                self.set_language(dialog.result)

        self._setup()

        self._finished_init = True

    def _setup(self):
        """
        Set up the main window.
        Should be called when the language is set.
        """
        for child in self.winfo_children():
            child.destroy()

        self._app_title = self._language.get_phrase("app_title").format(
            app_name=APP_NAME,
            version=APP_VERSION,
        )
        self.title(self._app_title)

        ttk.Label(self, image=self._app_logo).pack(side=tk.TOP, pady=(16, 8))
        ttk.Label(
            self,
            text=self._app_title,
            anchor="center",
            font=(get_system_font(), 16, "bold"),
        ).pack(side=tk.TOP, fill=tk.X)

        menu = ttk.Frame(self, padding=20)
        menu.pack(expand=True)

        menu_options = (
            "menu_manage_artists",
            "menu_manage_albums",
            "menu_manage_playlists",
            "menu_manage_tags",
            "menu_stats_graphs",
            "about",
            "menu_settings",
        )
        for row, option in enumerate(menu_options):
            ttk.Button(
                menu,
                text=self._language.get_phrase(option),
                command=(
                    self._show_artists
                    if option == "menu_manage_artists"
                    else self._show_albums
                    if option == "menu_manage_albums"
                    else self._show_playlists
                    if option == "menu_manage_playlists"
                    else self._show_tags
                    if option == "menu_manage_tags"
                    else self._show_stats
                    if option == "menu_stats_graphs"
                    else self._open_chlang
                    if option == "menu_settings"
                    else self._show_about
                    if option == "about"
                    else lambda: None
                ),
                width=24,
            ).grid(row=row, column=0, pady=3, sticky="ew")

        ttk.Button(
            menu,
            text=self._language.get_phrase("menu_exit"),
            command=self.destroy,
            width=24,
        ).grid(row=len(menu_options), column=0, pady=(12, 3), sticky="ew")

    def _show_artists(self) -> None:
        for child in self.winfo_children():
            child.destroy()
        ArtistsView(self, self._language, self._setup).pack(
            fill=tk.BOTH,
            expand=True,
        )

    def _show_albums(self) -> None:
        for child in self.winfo_children():
            child.destroy()
        AlbumsView(self, self._language, self._setup).pack(
            fill=tk.BOTH,
            expand=True,
        )

    def _show_playlists(self) -> None:
        for child in self.winfo_children():
            child.destroy()
        PlaylistsView(self, self._language, self._setup).pack(
            fill=tk.BOTH,
            expand=True,
        )

    def _show_tags(self) -> None:
        TagsDialog(self, self._language)

    def _show_stats(self) -> None:
        for child in self.winfo_children():
            child.destroy()
        StatsView(self, self._language, self._setup).pack(
            fill=tk.BOTH,
            expand=True,
        )

    def _show_about(self) -> None:
        AboutDialog(self, self._language)

    @property
    def language(self) -> Language:
        return self._language

    def set_language(self, lang_code: str) -> None:
        """
        Set the language of the application.
        This will force a call to _setup(), which will
        effectively re-render everything with the new
        language.

        Args:
            lang_code (str): The code of the language to set.
        """
        self._language = Language(code=lang_code)
        with Session(engine) as session:
            config, _ = get_config_or_create(session)
            config.lang_code = lang_code
            session.commit()
        if self._finished_init:
            self._setup()

    def _open_chlang(self) -> None:
        dialog = LanguageSelectDialog(self, current_language=self._language)
        self.wait_window(dialog)
        if dialog.result is not None:
            self.set_language(dialog.result)
