from datetime import datetime, timedelta
from hashlib import sha256

from .customs_validate import DeclarationDraft, extract_booking_codes, validate_declaration_draft
from .invoice_ledger import InvoiceLedger, InvoiceRecord, reconcile_invoices, verify_invoice_totals
from .invoice_split import split_by_weights
from .models import BookingRecord, ContainerPlan, Stage
from .port_adapter import MockPortAdapter
from .state_machine import OrderMachine
from .warehouse_cutoff import WarehousePlanStore, classify_cutoff_risk, parse_cutoff_time
from .gateout_seal import DepartureRecord, SealPhotoEvent, match_seal_photos, verify_departure_evidence


def main() -> None:
    plan = ContainerPlan(BookingRecord("DEMO-BOOKING"), "DEMO1234567")
    machine = OrderMachine(plan, MockPortAdapter())
    print(plan.container, machine.state.stage.value)
    for _ in range(5):
        state = machine.advance()
        print(state.stage.value)
    if state.stage != Stage.EIR_CREATED:
        raise RuntimeError("Incomplete mock workflow")
    total = state.quote.amount_vnd
    print(state.eir.receipt_id, total, "VND", split_by_weights(total, [2, 1]))

    source = sha256(b"DEMO-INVOICE").hexdigest()
    containers = ("DEMO1234566", "DEMO1234530")
    invoice = InvoiceRecord("DEMO-INVOICE", "DEMO-DATE", 100000, 0, 10,
                            10000, 110000, containers, source)
    report = reconcile_invoices([invoice], containers)
    if not verify_invoice_totals(invoice) or any(report.values()):
        raise RuntimeError("Invoice mismatch")
    ledger = InvoiceLedger()
    try:
        shares = split_by_weights(invoice.total, [2, 1])
        ledger.save_allocations(source, dict(zip(containers, shares)))
        ledger.mark_sent(containers[0])
        print("Invoice", ledger.get_allocations(source), containers[0], ledger.get_status(containers[0]))
    finally:
        ledger.close()

    booking, = extract_booking_codes("Booking: DEMO-BOOKING")
    seals = tuple(s.removeprefix("DEMO-") for s in ("DEMO-H/25.123456", "DEMO-HQ/26.123456"))
    result = validate_declaration_draft(DeclarationDraft(booking, containers, seals, 500, 2))
    print("Customs", result)
    if not result.ok:
        raise RuntimeError("Invalid draft")

    now = datetime(2030, 12, 20, 10)
    token = parse_cutoff_time("CUT 12H 20/12", now.date())
    if token is None:
        raise RuntimeError("Missing demo cutoff")
    store = WarehousePlanStore()
    try:
        rows = [{"container_no": c, "cutoff": token.cutoff_at.isoformat()} for c in containers]
        revision = store.upsert_rows(rows, expected_revision=0)
        print("Warehouse", revision, classify_cutoff_risk(token.cutoff_at, None, now))
    finally:
        store.close()

    record = DepartureRecord(containers[0], now - timedelta(hours=1), None, now,
                             "DEMO-PORT", booking)
    print("Gate-out", verify_departure_evidence(record, now))
    expected = dict(zip(containers, ("DEMO-SEAL-A", "DEMO-SEAL-B")))
    photo = SealPhotoEvent("DEMO-PHOTO", containers[0], "DEMO-SEAL-A", now)
    print("Seal photos", match_seal_photos(expected, [photo]))


if __name__ == "__main__":
    main()
