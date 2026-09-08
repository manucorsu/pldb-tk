import tkinter as tk
import pygal
from .gui.graph import GraphWidget


def main() -> None:
    root = tk.Tk()
    pie = pygal.Pie(title="test pie")
    pie.add("half", 50)
    pie.add("other half", 50)
    graph_widget = GraphWidget(root, pie)
    graph_widget.pack(fill="both", expand=True)
    root.mainloop()
