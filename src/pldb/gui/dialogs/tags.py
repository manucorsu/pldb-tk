import tkinter as tk
lazy from collections.abc import Callable
lazy from tkinter import messagebox, ttk
lazy from typing import cast

lazy from sqlalchemy.orm import Session

lazy from ...database.engine import engine
lazy from ...database.models import Tag
lazy from ...database.repositories.tags import (
    create_tag,
    delete_tag,
    get_all_tags,
    tag_name_exists,
    update_tag,
)
lazy from ...lang import Language


class TagEditDialog(tk.Toplevel):
    _language: Language
    _on_saved: Callable[[], None]
    _tag: Tag | None
    _tag_name: tk.StringVar

    def __init__(
        self,
        parent: tk.Tk | tk.Toplevel,
        language: Language,
        on_saved: Callable[[], None],
        tag: Tag | None = None,
    ) -> None:
        super().__init__(parent)
        self._language = language
        self._on_saved = on_saved
        self._tag = tag
        self._tag_name = tk.StringVar(value=tag.name if tag else "")
        self.title(
            language.get_phrase("tagmenu_update_title" if tag else "tagmenu_add_title")
        )
        self.resizable(False, False)
        self.transient(parent)
        self._build()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.wait_visibility()
        self.grab_set()

    def _build(self) -> None:
        ttk.Label(self, text=self._language.get_phrase("name")).grid(
            row=0, column=0, padx=(12, 6), pady=(12, 6), sticky="w"
        )
        name_entry = ttk.Entry(self, textvariable=self._tag_name, width=32)
        name_entry.grid(row=0, column=1, padx=(6, 12), pady=(12, 6))
        buttons = ttk.Frame(self)
        buttons.grid(row=1, column=0, columnspan=2, pady=(6, 12))
        ttk.Button(
            buttons,
            text=self._language.get_phrase("menu_back"),
            command=self.destroy,
        ).pack(side=tk.LEFT, padx=6)
        ttk.Button(
            buttons,
            text=self._language.get_phrase(
                "tagmenu_update" if self._tag else "tagmenu_add"
            ),
            command=self._save,
        ).pack(side=tk.LEFT, padx=6)
        name_entry.focus_set()

    def _save(self) -> None:
        name = self._tag_name.get().strip()
        if not name:
            invalid_name = self._language.get_phrase("invalid_name")
            messagebox.showwarning(invalid_name, invalid_name, parent=self)
            return
        with Session(engine) as session:
            if tag_name_exists(session, name, self._tag.id if self._tag else None):
                duplicate = self._language.get_phrase("tagmenu_duplicate")
                messagebox.showwarning(duplicate, duplicate, parent=self)
                return
            if self._tag is None:
                create_tag(session, name)
            else:
                update_tag(session, self._tag.id, name)
        self._on_saved()
        self.destroy()


class TagsDialog(tk.Toplevel):
    _language: Language

    def __init__(self, parent: tk.Tk, language: Language) -> None:
        super().__init__(parent)
        self._language = language
        self._tags: list[Tag] = []
        self._table: ttk.Treeview
        self._edit_button: ttk.Button
        self._delete_button: ttk.Button
        self.title(language.get_phrase("tagmenu_title"))
        self.transient(parent)
        self.geometry("360x420")
        self._build()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.wait_visibility()
        self.grab_set()

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        table_frame = ttk.Frame(self, padding=12)
        table_frame.grid(row=0, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)
        self._table = ttk.Treeview(
            table_frame, columns=("name",), show="headings", selectmode="browse"
        )
        self._table.heading("name", text=self._language.get_phrase("name"))
        self._table.column("name", minwidth=220, stretch=True)
        self._table.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(
            table_frame,
            orient=tk.VERTICAL,
            command=cast(Callable[..., tuple[float, float] | None], self._table.yview),
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self._table.configure(yscrollcommand=scrollbar.set)
        self._table.bind("<<TreeviewSelect>>", self._on_selection_changed)
        buttons = ttk.Frame(self, padding=(12, 0, 12, 12))
        buttons.grid(row=1, column=0, sticky="ew")
        ttk.Button(
            buttons,
            text=self._language.get_phrase("tagmenu_add"),
            command=self._open_add,
        ).pack(side=tk.LEFT, padx=(0, 6))
        self._edit_button = ttk.Button(
            buttons,
            text=self._language.get_phrase("tagmenu_edit"),
            command=self._open_edit,
            state=tk.DISABLED,
        )
        self._edit_button.pack(side=tk.LEFT, padx=6)
        self._delete_button = ttk.Button(
            buttons,
            text=self._language.get_phrase("tagmenu_delete"),
            command=self._delete,
            state=tk.DISABLED,
        )
        self._delete_button.pack(side=tk.LEFT, padx=6)
        ttk.Button(
            buttons, text=self._language.get_phrase("menu_back"), command=self.destroy
        ).pack(side=tk.RIGHT)
        self._refresh()

    def _refresh(self) -> None:
        with Session(engine) as session:
            self._tags = get_all_tags(session)
        builtin_names = self._language.get_all_builtin_tags()
        translated_builtin_names = dict(
            zip(builtin_names, self._language.get_all_builtin_tags_translated())
        )
        self._tags = [
            tag for tag in self._tags if not tag.builtin or tag.name in builtin_names
        ]
        self._tags.sort(
            key=lambda tag: (
                translated_builtin_names[tag.name] if tag.builtin else tag.name
            ).casefold()
        )
        for item in self._table.get_children():
            self._table.delete(item)
        for tag in self._tags:
            displayed_name = (
                translated_builtin_names[tag.name] if tag.builtin else tag.name
            )
            self._table.insert("", tk.END, iid=str(tag.id), values=(displayed_name,))
        self._on_selection_changed()

    def _selected_tag(self) -> Tag | None:
        selection = self._table.selection()
        if not selection:
            return None
        tag_id = int(selection[0])
        return next((tag for tag in self._tags if tag.id == tag_id), None)

    def _on_selection_changed(self, _event: tk.Event | None = None) -> None:
        tag = self._selected_tag()
        state = tk.NORMAL if tag is not None and not tag.builtin else tk.DISABLED
        self._edit_button.configure(state=state)
        self._delete_button.configure(state=state)

    def _open_add(self) -> None:
        TagEditDialog(self, self._language, self._refresh)

    def _open_edit(self) -> None:
        tag = self._selected_tag()
        if tag is not None and not tag.builtin:
            TagEditDialog(self, self._language, self._refresh, tag)

    def _delete(self) -> None:
        tag = self._selected_tag()
        if tag is None or tag.builtin:
            return
        if not messagebox.askyesno(
            self._language.get_phrase("tagmenu_delete_title"),
            self._language.get_phrase("tagmenu_delete_warning"),
            parent=self,
        ):
            return
        with Session(engine) as session:
            delete_tag(session, tag.id)
        self._refresh()
