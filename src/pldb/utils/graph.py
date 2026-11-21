"""
Functions that make pygal graphs.
"""

lazy from datetime import UTC, date, datetime

lazy import pygal
lazy from pygal.style import DefaultStyle, Style
lazy from pygal_maps_world import World

lazy from pldb.lang import Language

lazy from .fmt import percentage_formatter, year_from_date_formatter
lazy from .maths import to_percentage_dict


def _to_colors_limited(
    data: dict[str, float],
    language: Language,
    style: type[Style] = DefaultStyle,
    include_others: bool = True,
) -> dict[str, float]:
    """
    Limits the number of colors to the number of colors in the style.

    Args:
        data (dict[str, float]): Dictionary of items to add to the chart. Keys are labels, values their... values.
        language (Language): Language to use for the chart
        style (type[Style]): Pygal style to use for the chart
        include_others (bool): Whether to include an "others" category if the number of items exceeds the number of colors in the style. If False, the excluded items will not be represented at all.
    Returns:
        dict[str, float]: Dictionary of items limited according to the style's colors.
    """
    result = dict(sorted(data.items(), key=lambda item: item[1], reverse=True))

    max_items = len(style.colors)
    if include_others:
        max_items -= 1
    if len(result) > max_items:
        items = list(result.items())
        result = dict(items[:max_items])
        if include_others:
            result[language.get_phrase("others")] = sum(
                value for _, value in items[max_items:]
            )
    return result


def make_pie(
    title: str,
    data: dict[str, float],
    language: Language,
    as_percentage: bool = True,
    style: type[Style] = DefaultStyle,
) -> pygal.Pie:
    """
    Creates a pygal Pie chart and returns it (without rendering it).

    Args:
        title (str): Title for the chart
        data (dict[str, float]): Dictionary of items to add to the chart. Keys are labels, values their... values.
        as_percentage (bool): Whether to display the values as percentages
        style (type[Style]): Pygal style to use for the chart
    Returns:
        pygal.Pie: Pie chart
    """
    chart = pygal.Pie(title=title, print_values=True, style=style)
    displayed_data = _to_colors_limited(data, language, style)

    if as_percentage:
        chart.value_formatter = percentage_formatter
        displayed_data = to_percentage_dict(displayed_data)

    for key, value in displayed_data.items():
        chart.add(key, value)
    return chart


def make_world_map(
    title: str,
    label: str,
    data: dict[str, float],
    language: Language,
    as_percentage: bool = True,
) -> World:
    displayed_data = data.copy()

    total = sum(displayed_data.values())
    area_names = language.get_isocountries_dict()
    for code, value in displayed_data.items():
        area_names[code] += f" ({value}/{total})"
    World.set_countries(area_names, clear=True)

    chart = World(title=title)

    if as_percentage:
        chart.value_formatter = percentage_formatter
        displayed_data = to_percentage_dict(
            displayed_data,
            pretty=False,  # would break the iso codes if True
        )

    chart.add(label, displayed_data)

    return chart


def make_hbar_ranking(
    title: str,
    data: dict[str, float],
    language: Language,
    style: type[Style] = DefaultStyle,
) -> pygal.HorizontalBar:
    displayed_data = _to_colors_limited(
        to_percentage_dict(data), language, style=style, include_others=False
    )
    chart = pygal.HorizontalBar(title=title, style=style, print_values=True)
    chart.value_formatter = percentage_formatter
    for k, v in displayed_data.items():
        chart.add(k, v)
    return chart


def make_year_dateline(
    title: str,
    data: dict[int, float],
) -> pygal.DateLine:
    """
    Creates a pygal DateLine chart and returns it (without rendering it).

    pygal will receive the data as a list of tuples in the form `(date(k, 1, 1, tzinfo=UTC), v)`.

    Args:
        title (str): Title for the chart
        data (dict[int, float]): Dictionary of items to add to the chart. Keys are years, values their... values.
    Returns:
        pygal.DateLine: DateLine chart
    """
    chart = pygal.DateLine(title=title, x_label_rotation=20)
    if data:
        first_year = min(data)
        last_year = max(data)
        first_decade = first_year // 10 * 10
        last_decade = -(-last_year // 10) * 10

        chart.x_labels = [
            date(year, 1, 1) for year in range(first_decade, last_decade + 1, 10)
        ]
        chart.x_value_formatter = year_from_date_formatter
        chart.xrange = (
            datetime(first_decade, 1, 1, tzinfo=UTC).timestamp(),
            datetime(last_decade, 1, 1, tzinfo=UTC).timestamp(),
        )

        values = [
            (date(year, 1, 1), data.get(year, 0))
            for year in range(first_year, last_year + 1)
        ]
    else:
        values = []

    chart.add(title, values)
    return chart
