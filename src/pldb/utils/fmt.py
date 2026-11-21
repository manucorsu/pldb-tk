"""
Functions that format data for display.
"""

lazy from datetime import date


def percentage_formatter(x: float, round_to: int = 2) -> str:
    """
    Formats a float as a percentage (pygal-friendly).

    Args:
        x (float): Float to format
        round_to (int): Number of decimal places to round to. Cannot be negative. (default: 2)

    Returns:
        str: Formatted percentage

    Raises:
        ValueError: If round_to is negative
    """
    if round_to < 0:
        raise ValueError("round_to must be a non-negative integer")
    return f"{x:.{round_to}f}%"


def split_artists(raw: str) -> list[str]:
    """
    Splits by `,` and `&`.
    """
    artists = raw.split(",")
    final_artists: list[str] = []
    for artist in artists:
        final_artists.extend(artist.split("&"))
    return [a.strip() for a in final_artists]


def none_if_empty(value: str | None) -> str | None:
    if value is None or value.strip() == "":
        return None
    return value.strip()


def format_split_duration(hh: int, mm: int, ss: int) -> str:
    """
    Formats a split duration into a string.

    Args:
        hh (int): Hours
        mm (int): Minutes
        ss (int): Seconds

    Returns:
        str: Formatted duration
    """
    if hh > 0:
        return f"{hh:02d}:{mm:02d}:{ss:02d}"
    return f"{mm:02d}:{ss:02d}"


def year_from_date_formatter(value: date) -> str:
    """
    Formats a date object to return only the year as a string.
    """
    return str(value.year)
