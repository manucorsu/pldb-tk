"""
Functions that make pygal graphs.
"""

import pygal
from pygal_maps_world import World

from pldb.lang import Language

from .fmt import percentage_formatter
from .maths import to_percentage_dict

count_pygal_colors = len(pygal.style.DefaultStyle.colors)


def make_pie(
    title: str,
    data: dict[str, float],
    language: Language,
    as_percentage: bool = True,
) -> pygal.Pie:
    """
    Creates a pygal Pie chart and returns it (without rendering it).

    Args:
        title (str): Title for the chart
        data (dict[str, float]): Dictionary of items to add to the chart. Keys are labels, values their... values.
        as_percentage (bool): Whether to display the values as percentages
    Returns:
        pygal.Pie: Pie chart
    """
    chart = pygal.Pie(
        title=title,
        print_values=True,
    )
    original_data = data.copy()
    data = dict(sorted(original_data.items(), key=lambda item: item[1], reverse=True))

    max_items = count_pygal_colors - 1
    if len(data) > max_items:
        items = list(data.items())
        data = dict(items[:max_items])
        data[language.get_phrase("others")] = sum(
            value for _, value in items[max_items:]
        )

    if as_percentage:
        chart.value_formatter = percentage_formatter
        data = to_percentage_dict(data)

    for key, value in data.items():
        chart.add(key, value)
    return chart


def make_world_map(
    title: str,
    label: str,
    data: dict[str, float],
    language: Language,
    as_percentage: bool = True,
) -> World:
    total = sum(data.values())
    area_names = language.get_isocountries_dict()
    for code, value in data.items():
        area_names[code] += f" ({value}/{total})"

    chart = World(title=title)
    chart.area_names = area_names

    if as_percentage:
        chart.value_formatter = percentage_formatter
        data = to_percentage_dict(
            data,
            pretty=False,  # would break the iso codes if True
        )

    chart.add(label, data)

    return chart
