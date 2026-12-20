from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from vn_eport_kit import (
    DepartureRecord, SealPhotoEvent, match_seal_photos, verify_departure_evidence,
)

NOW = datetime(2030, 12, 18, 12)
HOUR = timedelta(hours=1)
RECORD = DepartureRecord("DEMO-A", NOW - HOUR, None, NOW, "DEMO-PORT", "DEMO-BKG")


def test_sources():
    indirect = verify_departure_evidence(RECORD, NOW)
    assert indirect.verified and indirect.source == "PORT_GATE_IN" and indirect.timestamp == NOW
    exit_at = NOW - HOUR / 2
    direct = verify_departure_evidence(replace(RECORD, yard_out_at=exit_at), NOW)
    assert direct.verified and direct.source == "YARD_OUT" and direct.timestamp == exit_at
    assert verify_departure_evidence(DepartureRecord("DEMO-A", yard_out_at=NOW), NOW).verified


@pytest.mark.parametrize("change", [
    dict(yard_out_at=NOW + HOUR), dict(yard_out_at=NOW - 2 * HOUR),
    dict(loading_done_at=None), dict(loading_done_at="DEMO-INVALID"),
    dict(port_gate_in_at=None), dict(port_gate_in_at=NOW - HOUR),
    dict(port_gate_in_at=NOW - 2 * HOUR), dict(port_gate_in_at=NOW + HOUR),
    dict(booking_no=" "), dict(destination_port=""), dict(container_no=""),
    dict(loading_done_at=NOW.replace(tzinfo=timezone.utc)),
    dict(loading_done_at=NOW - 4 * HOUR, port_gate_in_at=NOW - 3 * HOUR, yard_out_at=NOW - 2 * HOUR),
])
def test_reject(change):
    result = verify_departure_evidence(replace(RECORD, **change), NOW)
    assert not result.verified and result.source == "" and result.timestamp is None and result.reason


def test_photos():
    expected = {"DEMO-" + code: "DEMO-S" + code for code in "ABCD"}
    events = [
        SealPhotoEvent("DEMO-1", "DEMO-A", "DEMO-SA", NOW),
        SealPhotoEvent("DEMO-2", "DEMO-A", "DEMO-SA", NOW),
        SealPhotoEvent("DEMO-3", "DEMO-C", "DEMO-SA", NOW),
        SealPhotoEvent("DEMO-4", "DEMO-D", "DEMO-SD", NOW),
        SealPhotoEvent("DEMO-5", "DEMO-D", "DEMO-SA", NOW - HOUR),
        SealPhotoEvent("DEMO-6", "DEMO-X", "DEMO-SB", NOW),
    ]
    report = match_seal_photos(expected, events)
    assert report == dict(matched=["DEMO-A"], missing_photo=["DEMO-B"],
                          seal_mismatch=["DEMO-C"], ambiguous=["DEMO-D"],
                          unmatched_photo=["DEMO-6"])
    assert match_seal_photos(expected, reversed(events)) == report
    events.append(SealPhotoEvent("DEMO-1", "DEMO-B", "DEMO-SB", NOW))
    assert match_seal_photos(expected, events)["ambiguous"] == ["DEMO-A", "DEMO-B", "DEMO-D"]
