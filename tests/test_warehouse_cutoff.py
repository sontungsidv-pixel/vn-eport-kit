import sqlite3
from datetime import date, datetime, timedelta

import pytest

from vn_eport_kit import (
    RevisionConflict, WarehousePlanStore, classify_cutoff_risk, parse_cutoff_time,
)

DAY = date(2030, 12, 18)


@pytest.mark.parametrize("text, minute", [
    ("16h", 0), ("16h30", 30), ("16:30", 30), ("16 gio", 0), ("16 giờ", 0),
    ("16 giờ 30", 30), ("16h 20HC", 0),
])
def test_clock(text, minute):
    assert parse_cutoff_time(text, DAY).cutoff_at == datetime(2030, 12, 18, 16, minute)


@pytest.mark.parametrize("text", ["CUT 12H 20/12", "20/12 12h", "20GP CUT 12H 20/12/2030"])
def test_date(text):
    assert parse_cutoff_time(text, DAY).cutoff_at == datetime(2030, 12, 20, 12)


@pytest.mark.parametrize("text", [
    "20GP", "20HC", "20HQ", "16h30X", "24h", "12:60", "16h99", "16h3",
    "116:30", "12h 31/02", "12H 120/12", "12h 20/123", "12h 20/12X", "12h 14h",
    "CUT 16h 30p", "CUT 4:30 PM", "CUT 16h 20-12-2030", "12h 14h3",
])
def test_invalid(text):
    assert parse_cutoff_time(text, DAY) is None


def test_snapshot(tmp_path):
    path = tmp_path / "DEMO.db"
    first, second = WarehousePlanStore(path), WarehousePlanStore(path)
    a, b = ({"container_no": key} for key in ("DEMO-A", "DEMO-B"))
    try:
        assert first.upsert_rows([a, b], 0) == 1
        revision, rows = second.snapshot()
        assert rows == [a, b]
        with sqlite3.connect(path) as db:
            assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
            db.execute("""CREATE TRIGGER protect BEFORE UPDATE ON warehouse_plan
                          WHEN OLD.container_no='DEMO-A'
                          BEGIN SELECT RAISE(ABORT, 'unchanged row'); END""")
        assert first.upsert_rows([b, a], revision) == 1
        assert first.upsert_rows([a, dict(b, slot=2)], revision) == 2
        with pytest.raises(RevisionConflict):
            second.upsert_rows(rows, revision)
        assert second.snapshot() == (2, [a, dict(b, slot=2)])
        assert second.upsert_rows([a], 2) == 3
        with pytest.raises(ValueError):
            first.upsert_rows([a, a])
        assert first.snapshot() == (3, [a])
        assert first.upsert_rows([], 3) == 4
        assert second.snapshot() == (4, [])
    finally:
        first.close()
        second.close()


def test_risk():
    now = datetime(2030, 12, 18, 12)
    hour = timedelta(hours=1)
    assert classify_cutoff_risk(None, None, now) == "UNKNOWN"
    assert classify_cutoff_risk(now - hour, now, now) == "GATED_IN"
    assert classify_cutoff_risk(now - hour, now + hour, now) == "MISSED"
    assert classify_cutoff_risk(now, None, now) == "AT_RISK"
    assert classify_cutoff_risk(now + 4 * hour, None, now) == "AT_RISK"
    assert classify_cutoff_risk(now + 4 * hour, None, now, 3) == "ON_TIME"
