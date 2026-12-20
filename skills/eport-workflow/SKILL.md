---
name: eport-workflow
description: Review or simulate an ePort order, check its payment QR and equipment interchange receipt, and reconcile uncertain outcomes without duplicate requests.
---

# ePort workflow

1. Dry-run with synthetic data such as DEMO1234567. Show the planned actions
   and stop before external changes unless explicitly authorized.
2. Preflight the booking, container, quote currency and positive whole-VND
   total. Check for existing orders and pending attempts under the same key.
3. For authorized submission, lock the key and durably record SUBMITTING
   before sending once. Store the confirmed order ID. Record QR_REQUESTING
   before requesting a QR once. Treat a pending marker after restart as uncertain.
4. Check QR structure, CRC, VND currency, amount and exact order reference.
   Independently verify the recipient against a trusted source. Never initiate
   payment from a QR check. Require separate settlement evidence for PAID.
5. Verify the equipment interchange receipt (EIR) against the booking,
   container and order. Require a receipt ID before marking EIR_CREATED.
6. On a timeout, ambiguous response or mismatch, mark NEEDS_RECONCILE.
   Block repeat submission and QR requests. Use read-only status lookups
   to compare order, settlement and receipt records. Report unresolved
   discrepancies for manual review. Never clear a pending marker on guesswork.

Report the stage, check results and next safe action. Omit raw QR contents,
credentials, personal data and source documents.
