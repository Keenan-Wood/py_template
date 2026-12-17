"""Example module showing the project's conventions. Replace it with your own code.

Conventions on display:

- Type hints on every public function (pyright checks ``src/`` in strict mode).
- Google-style docstrings whose ``Examples`` run as doctests under pytest.
- Validate inputs early and raise with a message that says what was expected.
- Pure functions with no hidden I/O, so they are easy to test.
"""

import math
from collections.abc import Sequence

__all__ = ["moving_average"]


def moving_average(values: Sequence[float], window: int) -> list[float]:
    """Return the simple moving average of ``values`` over ``window`` consecutive points.

    Args:
        values: The data series.
        window: How many consecutive points each average covers. Must be between 1 and
            ``len(values)``.

    Returns:
        ``len(values) - window + 1`` averages, one per window position.

    Raises:
        ValueError: If ``window`` is outside ``1..len(values)``.

    Examples:
        >>> moving_average([1.0, 2.0, 3.0, 4.0], window=2)
        [1.5, 2.5, 3.5]
    """
    if not 1 <= window <= len(values):
        msg = f"window must be between 1 and {len(values)}, got {window}"
        raise ValueError(msg)
    return [math.fsum(values[i : i + window]) / window for i in range(len(values) - window + 1)]
