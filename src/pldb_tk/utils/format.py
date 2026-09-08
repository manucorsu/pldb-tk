def percentage_formatter(x: float, round_to: int = 2) -> str:
    if round_to < 0:
        raise ValueError("round_to must be a non-negative integer")
    return f"{x:.{round_to}f}%"
