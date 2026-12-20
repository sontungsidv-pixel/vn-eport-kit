---
name: invoice-reconcile
description: Check offline invoice totals, compare container coverage and review allocation changes after partial delivery. Use for invoice discrepancies and retry reviews.
---

# Reconcile invoices

1. Use local records and an independent expected container list. Use only DEMO-prefixed identifiers in examples. Keep source documents private.
2. Build an InvoiceRecord per invoice with whole VND and a whole percentage VAT rate. Run verify_invoice_totals on each. Flag failed equations, ambiguous equal positive discount and VAT, and VAT deviations above two VND for review.
3. Run reconcile_invoices on the full set. Report missing, repeated and unexpected containers separately. Stop on any discrepancy before saving allocations.
4. Check that delivery keys are globally unique, cover the intended containers and sum to the verified total in VND. Compare InvoiceLedger.get_allocations(source_sha256) with the proposed map, including each amount.
5. For an authorized local update, call save_allocations. On conflict preserve the original map and statuses. Report changed keys and totals for review. Never assign a new key to bypass a conflict.
6. Record delivery via mark_sent only with evidence of the status. A missing status alone cannot prove delivery failed. Do not send invoices or initiate payments. Close the ledger after use.
