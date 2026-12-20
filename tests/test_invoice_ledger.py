import sqlite3
from dataclasses import replace

import pytest

from vn_eport_kit import InvoiceLedger, InvoiceRecord, reconcile_invoices, verify_invoice_totals

A, B, C = "DEMO1234566", "DEMO1234530", "DEMO1234519"
SHA = "DEMO-SHA"
RECORD = InvoiceRecord("DEMO-INVOICE", "DEMO-DATE", 1100, 100, 8, 80, 1080, (A, B), SHA)


@pytest.mark.parametrize("delta", [-3, -2, 0, 2, 3])
def test_vat(delta):
    record = replace(RECORD, vat_amount=80 + delta, total=1080 + delta)
    assert verify_invoice_totals(record) == (abs(delta) <= 2)


def test_money():
    assert verify_invoice_totals(replace(RECORD, discount=0, vat_rate=0, vat_amount=0, total=1100))
    assert not verify_invoice_totals(replace(RECORD, discount=80, subtotal=1080))
    assert not verify_invoice_totals(replace(RECORD, total=1081))
    assert not verify_invoice_totals(replace(RECORD, subtotal=1100.0))
    for field in ("subtotal", "discount", "vat_amount", "total", "vat_rate"):
        assert not verify_invoice_totals(replace(RECORD, **{field: -1}))


def test_partial_delivery(tmp_path):
    path = tmp_path / "DEMO.db"
    ledger = InvoiceLedger(path)
    parts = {A: 600, B: 480}
    try:
        ledger.save_allocations(SHA, {A: 1080})
        ledger.save_allocations(SHA, parts)
        assert ledger.get_status(A) is None
        ledger.mark_sent(A, "pending")
        ledger.mark_sent(A)
    finally:
        ledger.close()
    with sqlite3.connect(path) as db:
        assert db.execute("PRAGMA journal_mode").fetchone() == ("wal",)
    db.close()
    ledger = InvoiceLedger(path)
    try:
        assert ledger.get_status(A) == "sent"
        ledger.save_allocations(SHA, {B: 480, A: 600})
        for changed in ({A: 600, B: 481}, {A: 480, B: 600}, {A: 600, C: 480}, {B: 1080}):
            with pytest.raises(ValueError):
                ledger.save_allocations(SHA, changed)
            assert ledger.get_allocations(SHA) == parts
    finally:
        ledger.close()


def test_invalid_and_rollback():
    ledger = InvoiceLedger()
    try:
        with pytest.raises(ValueError):
            ledger.mark_sent(C)
        for parts in ({}, {A: -1}, {A: True}, {A: 0.5}):
            with pytest.raises(ValueError):
                ledger.save_allocations(SHA, parts)
        ledger.save_allocations(SHA, {A: 1})
        ledger.save_allocations("DEMO-OTHER", {B: 1})
        with pytest.raises(ValueError):
            ledger.save_allocations(SHA, {C: 1, B: 1})
        assert ledger.get_allocations(SHA) == {A: 1}
    finally:
        ledger.close()


def test_reconcile():
    records = [RECORD, replace(RECORD, containers=(A,))]
    assert reconcile_invoices(records, [A, C]) == {
        "missing": [C], "duplicates": [A], "mismatched": [B],
    }
