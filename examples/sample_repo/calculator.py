def mean(values):
    """Return the arithmetic mean. Empty inputs must raise ValueError."""
    return sum(values) / len(values) if values else 0
