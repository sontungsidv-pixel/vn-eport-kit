"""Strict whole-VND arithmetic without floating point."""

import re
from collections.abc import Sequence


def parse_vnd_int(value: str | int) -> int:
    """Accept nonnegative amounts with optional grouping and zero cents."""
    if type(value) is int and value >= 0:
        return value
    if not isinstance(value, str):
        raise ValueError("Expected a VND string or nonnegative integer")
    raw = value.strip()
    match = re.fullmatch(
        r"([0-9]+|[0-9]{1,3}(?P<sep>[.,])[0-9]{3}(?:(?P=sep)[0-9]{3})*)"
        r"(?:(?P<decimal>[.,])00)?", raw
    )
    if not match or (match["sep"] and match["sep"] == match["decimal"]):
        raise ValueError("Invalid grouping or fractional VND")
    return int(match[1].replace(".", "").replace(",", ""))


def split_by_weights(total: int, weights: Sequence[int]) -> list[int]:
    """Largest remainders win leftover units. Resolve ties in input order."""
    if type(total) is not int or total < 0:
        raise ValueError("Expected nonnegative integer VND")
    if any(type(w) is not int or w < 0 for w in weights):
        raise ValueError("Expected nonnegative integer weights")
    denominator = sum(weights)
    if not denominator:
        raise ValueError("At least one positive weight required")
    parts = [divmod(total * w, denominator) for w in weights]
    shares = [q for q, _ in parts]
    ranked = sorted(range(len(parts)), key=lambda i: -parts[i][1])
    for i in ranked[:total - sum(shares)]:
        shares[i] += 1
    return shares
