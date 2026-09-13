"""
Functions that format data for display.
"""


def percentage_formatter(x: float, round_to: int = 2) -> str:
    """
    Formats a float as a percentage.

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
