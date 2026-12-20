"""Local warehouse deadlines and revisioned full-plan snapshots."""

import json
import re
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Iterable


@dataclass(frozen=True)
class CutoffToken:
    raw: str
    cutoff_at: datetime


_CLOCK = re.compile(
    r"(?<![\w/:])(\d{1,2})\s*(?::(\d{2})|(?:h|giờ|gio)(?:\s*(\d{2})(?![\w/]))?)"
    r"(?![A-Za-z])(?![\w/:])", re.I
)
_EXTRA_CLOCK_LIKE = re.compile(r"(?<![\w/:])\d{1,2}\s*(?:h|giờ|gio|p|phút|phut)(?=\s|$|\d|[^A-Za-z])", re.I)
_AMPM = re.compile(r"\b(?:am|pm)\b", re.I)
_DASH_DATE = re.compile(r"(?<![\w/])\d{1,2}-\d{1,2}-\d{2,4}(?![\w/])")
_DAY = re.compile(r"(?<![\w/])(\d{1,2})/(\d{1,2})(?:/(\d{4}))?(?![\w/])")


def parse_cutoff_time(text: str, reference_date: date) -> CutoffToken | None:
    """Read one local 24h clock with an optional day/month(/year), rejecting ambiguous inputs."""
    if _AMPM.search(text) or _DASH_DATE.search(text):
        return None
    clocks = list(_CLOCK.finditer(text))
    if len(clocks) != 1:
        return None
    clock = clocks[0]
    start, end = clock.span()
    rest = text[:start] + " " + text[end:]
    if _EXTRA_CLOCK_LIKE.search(rest):
        return None
    if re.match(r"\s+\d+\b(?!/)", text[end:]):
        return None
    if re.match(r"\s+\d+[A-Za-z]*p\b", text[end:], re.I):
        return None
    day = reference_date
    try:
        dates = list(_DAY.finditer(text))
        if len(dates) > 1:
            return None
        if dates:
            token = dates[0]
            d, m, y = token.groups()
            day = date(int(y or reference_date.year), int(m), int(d))
            start, end = min(start, token.start()), max(end, token.end())
        elif re.search(r"\d/|/\d", text):
            return None
        hour, minutes, suffix = clock.groups()
        at = datetime(day.year, day.month, day.day, int(hour), int(minutes or suffix or 0))
    except ValueError:
        return None
    return CutoffToken(text[start:end], at)


def classify_cutoff_risk(cutoff_at: datetime | None, gate_in_at: datetime | None,
                         now: datetime, warn_hours: float = 4.0) -> str:
    if gate_in_at is not None and gate_in_at <= now:
        return "GATED_IN"
    if cutoff_at is None:
        return "UNKNOWN"
    if now > cutoff_at:
        return "MISSED"
    if cutoff_at - now <= timedelta(hours=warn_hours):
        return "AT_RISK"
    return "ON_TIME"


class RevisionConflict(RuntimeError):
    """The supplied plan is based on an obsolete revision."""


class WarehousePlanStore:
    """Store a complete set of JSON rows keyed by container_no."""

    def __init__(self, path: str = ":memory:"):
        self._db = sqlite3.connect(path)
        self._db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS warehouse_plan (
                container_no TEXT PRIMARY KEY, payload TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS warehouse_revision (
                id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL
            );
            INSERT OR IGNORE INTO warehouse_revision VALUES(1, 0);
        """)

    @property
    def revision(self) -> int:
        return self._db.execute("SELECT revision FROM warehouse_revision").fetchone()[0]

    def snapshot(self) -> tuple[int, list[dict]]:
        with self._db:
            self._db.execute("BEGIN")
            revision = self.revision
            rows = self._db.execute("SELECT payload FROM warehouse_plan ORDER BY container_no")
            return revision, [json.loads(payload) for payload, in rows]

    def upsert_rows(self, rows: Iterable[dict], expected_revision: int | None = None) -> int:
        incoming = {}
        for row in rows:
            key = row.get("container_no")
            if not isinstance(key, str) or not key.strip() or key != key.strip() or key in incoming:
                raise ValueError("Expected unique, nonblank, trimmed container_no")
            incoming[key] = json.dumps(row, sort_keys=True, allow_nan=False)

        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            current = self.revision
            if expected_revision is not None and current != expected_revision:
                raise RevisionConflict(f"Expected {expected_revision}, found {current}")
            old = dict(self._db.execute("SELECT container_no, payload FROM warehouse_plan"))
            if old == incoming:
                return current
            self._db.executemany("""
                INSERT INTO warehouse_plan VALUES (?, ?)
                ON CONFLICT(container_no) DO UPDATE SET payload=excluded.payload
            """, ((k, v) for k, v in incoming.items() if old.get(k) != v))
            self._db.executemany("DELETE FROM warehouse_plan WHERE container_no=?",
                                 ((k,) for k in old.keys() - incoming.keys()))
            self._db.execute("UPDATE warehouse_revision SET revision=revision+1")
            return current + 1

    def close(self) -> None:
        self._db.close()
