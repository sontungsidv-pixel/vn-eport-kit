"""Local structural checks for draft declarations."""

import math
import re
from dataclasses import dataclass

# ISO 6346 assigns letters values starting at 10, skipping multiples of 11.
_LETTERS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (i for i in range(10, 39) if i % 11)))


def validate_container_no(value: str, verify_check_digit: bool = False) -> bool:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Z]{4}[0-9]{7}", value):
        return False
    if not verify_check_digit:
        return True
    digits = [_LETTERS[c] for c in value[:4]] + [int(c) for c in value[4:-1]]
    checksum = sum(n << i for i, n in enumerate(digits))
    return checksum % 11 % 10 == int(value[-1])


def validate_customs_seal(value: str) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"HQ?/[0-9]{2}\.[0-9]{6}", value))


@dataclass(frozen=True)
class DeclarationDraft:
    booking: str
    containers: tuple[str, ...]
    seals: tuple[str, ...]
    gross_weight: float
    package_count: int


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]


def validate_declaration_draft(draft: DeclarationDraft) -> ValidationResult:
    errors = []
    warnings = []
    if not isinstance(draft.booking, str) or not draft.booking.strip():
        errors.append("Missing booking")
    if not draft.containers:
        errors.append("Missing containers")
    seen = set()
    for index, code in enumerate(draft.containers, 1):
        if not validate_container_no(code):
            errors.append(f"Invalid container at position {index}")
        elif code in seen:
            errors.append(f"Duplicate container at position {index}")
        elif not validate_container_no(code, verify_check_digit=True):
            warnings.append(f"Check digit mismatch at position {index}")
        seen.add(code)
    if len(draft.seals) != len(draft.containers):
        errors.append("Expected one seal per container")
    for index, seal in enumerate(draft.seals, 1):
        if not validate_customs_seal(seal):
            errors.append(f"Invalid seal at position {index}")
    weight = draft.gross_weight
    if (type(weight) not in (int, float) or weight <= 0
            or (type(weight) is float and not math.isfinite(weight))):
        errors.append("Invalid gross weight")
    if type(draft.package_count) is not int or draft.package_count <= 0:
        errors.append("Invalid package count")
    return ValidationResult(not errors, tuple(errors), tuple(warnings))


_BOOKING = r"\b(?:BOOKING|BKG)(?:[ \t]+(?:NO\.?|NUMBER|CODE))?[ \t]*[:#=][ \t]*([A-Z0-9]+(?:-[A-Z0-9]+)*)(?![A-Z0-9:])"


def extract_booking_codes(text: str, pattern: str = _BOOKING) -> list[str]:
    """Return one distinct code or [] on absence or conflict. Capture code in group 1."""
    regex = re.compile(rf"(?:{pattern})(?![A-Z0-9])", re.ASCII | re.IGNORECASE)
    codes = set()
    for match in regex.finditer(text):
        code = match.group(1 if regex.groups else 0)
        if not code:
            return []
        codes.add(code.upper())
        if len(codes) > 1:
            return []
    return list(codes)
