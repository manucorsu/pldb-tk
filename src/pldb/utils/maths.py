"""
General-purpose math functions.
"""

from typing import Literal, overload


def to_percentage_dict(data: dict[str, float], pretty: bool = True) -> dict[str, float]:
    """
    Converts the values of a dictionary to percentages.

    Args:
        data (dict[str, float]): Dictionary of items to convert to percentages.
        pretty (bool): Whether to include the original values in the keys (default: True).

    Returns:
        dict[str, float]: Dictionary of items with values converted to percentages.
    """
    total = sum(data.values())
    if total == 0:
        return {key: 0 for key in data}

    for k in list(data.keys()):
        v = data[k]
        percentage_v = v / total * 100
        if pretty:
            new_key = f"{k} ({v}/{total})"
            data[new_key] = percentage_v
            del data[k]
        else:
            data[k] = percentage_v
    return data


def microseconds_to_seconds(microseconds: int) -> int:
    """
    Converts microseconds to seconds, **truncating** the result.

    Args:
        microseconds (int): Microseconds to convert

    Returns:
        int: Seconds, truncated
    """
    return microseconds // 1_000_000


@overload
def split_duration(seconds: int, mode: Literal["hh:mm:ss"]) -> tuple[int, int, int]: ...


@overload
def split_duration(
    seconds: int, mode: Literal["mm:ss"] = "mm:ss"
) -> tuple[int, int]: ...


def split_duration(
    seconds: int, mode: Literal["hh:mm:ss", "mm:ss"] = "mm:ss"
) -> tuple[int, int] | tuple[int, int, int]:
    if mode == "hh:mm:ss":
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        seconds = seconds % 60
        return hours, minutes, seconds
    minutes = seconds // 60
    seconds = seconds % 60
    return minutes, seconds
