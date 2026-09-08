import tkinter as tk
from tkinter import ttk
from .gui.graph import GraphWidget
from .utils.graph import make_pie


def main() -> None:
    root = tk.Tk()
    pie = make_pie(title="test pie", data={"half": 50, "other half": 50})
    graph_widget = GraphWidget(root, pie)
    graph_widget.pack(fill="both", expand=True)
    root.mainloop()
