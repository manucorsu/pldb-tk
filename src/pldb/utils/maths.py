"""
General-purpose math functions.
"""


def to_percentage_dict(data: dict[str, float]) -> dict[str, float]:
    """
    Converts the values of a dictionary to percentages.

    Args:
        data (dict[str, float]): Dictionary of items to convert to percentages

    Returns:
        dict[str, float]: Dictionary of items with values converted to percentages
    """
    total = sum(data.values())
    if total == 0:
        return {key: 0 for key in data}
    return {key: value / total * 100 for key, value in data.items()}


def microseconds_to_seconds(microseconds: int) -> int:
    """
    Converts microseconds to seconds, **truncating** the result.

    Args:
        microseconds (int): Microseconds to convert

    Returns:
        int: Seconds, truncated
    """
    return microseconds // 1_000_000
