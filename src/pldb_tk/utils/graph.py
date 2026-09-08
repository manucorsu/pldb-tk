import pygal


def make_pie(title: str, data: dict[str, float]) -> pygal.Pie:
    """
    Creates a pygal Pie chart and returns it (without rendering it).

    Args:
        title (str): Title for the chart
        data (dict[str, float]): Dictionary of items to add to the chart. Keys are labels, values their... values.
    Returns:
        pygal.Pie: Pie chart
    """
    chart = pygal.Pie(title=title)
    for key, value in data.items():
        chart.add(key, value)
    return chart
