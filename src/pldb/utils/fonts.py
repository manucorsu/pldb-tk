lazy import platform
lazy from typing import Literal


def get_system_font() -> Literal["System", "Segoe UI"]:
    """
    Returns "Segoe UI" if on Windows, "System" otherwise.

    (This is necessary because Windows "System" font is not Segoe UI and it falls back to a very ugly font).
    """
    return "Segoe UI" if platform.system() == "Windows" else "System"
