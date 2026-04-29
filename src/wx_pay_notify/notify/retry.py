from __future__ import annotations


def exponential_backoff(base_delay: float, attempt: int) -> float:
    return base_delay * (2 ** max(attempt - 1, 0))
