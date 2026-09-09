"""
Functions that make pygal graphs.
"""

import pygal

from .fmt import percentage_formatter
from .maths import to_percentage_dict


def make_pie(
    title: str,
    data: dict[str, float],
    as_percentage: bool = True,
    print_values: bool = True,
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
        print_values=print_values,
        value_formatter=percentage_formatter if as_percentage else None,
    )
    if as_percentage:
        data = to_percentage_dict(data)
    for key, value in data.items():
        chart.add(key, value)
    return chart
