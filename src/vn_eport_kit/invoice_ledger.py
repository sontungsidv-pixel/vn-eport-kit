"""Offline invoice checks and durable allocation snapshots."""

import sqlite3
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class InvoiceRecord:
    invoice_no: str
    issued_date: str
    subtotal: int
    discount: int
    vat_rate: int  # whole percent
    vat_amount: int
    total: int
    containers: tuple[str, ...]
    source_sha256: str


def verify_invoice_totals(record: InvoiceRecord) -> bool:
    """Allow at most two VND deviation from exact VAT on the net amount."""
    values = (record.subtotal, record.discount, record.vat_rate,
              record.vat_amount, record.total)
    if any(type(value) is not int or value < 0 for value in values):
        return False
    net = record.subtotal - record.discount
    return (
        net >= 0
        and not (record.discount > 0 and record.discount == record.vat_amount)
        and net + record.vat_amount == record.total
        and abs(net * record.vat_rate - 100 * record.vat_amount) <= 200
    )


class InvoiceLedger:
    """Use globally unique delivery keys. Any recorded status locks the split."""

    def __init__(self, path: str | Path = ":memory:"):
        self._db = sqlite3.connect(path)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.executescript("""
            CREATE TABLE IF NOT EXISTS allocations (
                sha TEXT NOT NULL, key TEXT PRIMARY KEY, amount INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS by_source ON allocations(sha);
            CREATE TABLE IF NOT EXISTS sent (
                key TEXT PRIMARY KEY, status TEXT NOT NULL
            );
        """)

    def close(self) -> None:
        self._db.close()

    def get_allocations(self, sha: str) -> dict[str, int]:
        return dict(self._db.execute(
            "SELECT key, amount FROM allocations WHERE sha=?", (sha,)
        ))

    def save_allocations(self, sha: str, allocations: Mapping[str, int]) -> None:
        """Replace an unsent split atomically. Identical retries are harmless."""
        parts = dict(allocations)
        if not sha.strip() or not parts or any(
            not isinstance(k, str) or not k.strip() or type(v) is not int or v < 0
            for k, v in parts.items()
        ):
            raise ValueError("Expected a source and nonnegative whole VND per key")
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            previous = self.get_allocations(sha)
            if previous == parts:
                return
            if self._db.execute(
                "SELECT 1 FROM allocations JOIN sent USING(key) WHERE sha=?", (sha,)
            ).fetchone():
                raise ValueError("Allocation conflict after delivery activity")
            self._db.execute("DELETE FROM allocations WHERE sha=?", (sha,))
            try:
                self._db.executemany(
                    "INSERT INTO allocations VALUES (?, ?, ?)",
                    ((sha, key, amount) for key, amount in parts.items()),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("Delivery key belongs to another source") from exc

    def mark_sent(self, key: str, status: str = "sent") -> None:
        if not status.strip():
            raise ValueError("Missing status")
        with self._db:
            cursor = self._db.execute(
                "INSERT INTO sent SELECT key, ? FROM allocations WHERE key=? "
                "ON CONFLICT(key) DO UPDATE SET status=excluded.status", (status, key)
            )
            if not cursor.rowcount:
                raise ValueError("Unknown allocation key")

    def get_status(self, key: str) -> str | None:
        row = self._db.execute("SELECT status FROM sent WHERE key=?", (key,)).fetchone()
        return row[0] if row else None


def reconcile_invoices(
    invoices: Iterable[InvoiceRecord], expected_containers: Iterable[str]
) -> dict[str, list[str]]:
    """Report missing, repeated and unexpected container numbers respectively."""
    expected = set(expected_containers)
    counts = Counter(code for record in invoices for code in record.containers)
    return {
        "missing": sorted(expected - counts.keys()),
        "duplicates": sorted(code for code, n in counts.items() if n > 1),
        "mismatched": sorted(counts.keys() - expected),
    }
