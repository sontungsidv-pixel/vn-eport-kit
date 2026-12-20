from dataclasses import replace

import pytest

from vn_eport_kit import (
    DeclarationDraft, extract_booking_codes, validate_container_no,
    validate_customs_seal, validate_declaration_draft,
)

SEAL = "DEMO-H/25.123456".removeprefix("DEMO-")
DRAFT = DeclarationDraft("DEMO-BOOKING", ("DEMO1234566",), (SEAL,), 1.5, 1)


def test_digit_optional_and_remainder_ten():
    assert validate_container_no("DEMO1234566", verify_check_digit=True)
    assert validate_container_no("DEMO1234530", verify_check_digit=True)
    assert validate_container_no("DEMO1234567")
    assert not validate_container_no("DEMO1234567", verify_check_digit=True)
    for bad in ("DEMO123456", "DEMO12345678", "DEMO123456A", "DEMO123456７"):
        assert not validate_container_no(bad)


def test_seal():
    assert validate_customs_seal(SEAL)
    assert validate_customs_seal("DEMO-HQ/26.123456".removeprefix("DEMO-"))
    for replacement in ("", " ", "-", "x"):
        assert not validate_customs_seal(SEAL.replace(".", replacement))


def test_draft():
    result = validate_declaration_draft(DRAFT)
    assert result.ok and not result.errors and not result.warnings
    result = validate_declaration_draft(replace(DRAFT, containers=("DEMO1234567",)))
    assert result.ok and result.warnings
    bad = DeclarationDraft(" ", DRAFT.containers * 2 + ("DEMO",), (SEAL, SEAL, "DEMO"), 0, -1)
    result = validate_declaration_draft(bad)
    assert not result.ok and len(result.errors) == 6


@pytest.mark.parametrize("fields", [
    {"containers": (), "seals": ()}, {"seals": ()}, {"booking": ""},
    {"gross_weight": float("nan")}, {"gross_weight": float("inf")},
    {"package_count": True}, {"package_count": 0}, {"package_count": 1.5},
])
def test_invalid_fields(fields):
    assert not validate_declaration_draft(replace(DRAFT, **fields)).ok


def test_booking():
    assert extract_booking_codes("Booking No.: DEMO-1\nBKG: DEMO-1") == ["DEMO-1"]
    assert extract_booking_codes("Booking: DEMO1\nBooking: DEMO2") == []
    assert extract_booking_codes("Booking:\nBKG:") == []
    assert extract_booking_codes("Booking: BKG:") == []
    assert extract_booking_codes("DEMO") == []
    pattern = r"Booking:\s*(DEMO[0-9]{2})"
    assert extract_booking_codes("Booking: DEMO12.", pattern) == ["DEMO12"]
    for suffix in ("3", "A", "a"):
        assert extract_booking_codes("Booking: DEMO12" + suffix, pattern) == []
