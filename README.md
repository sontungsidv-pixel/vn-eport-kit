# vn-eport-kit

An offline Python example for following an ePort order from a booking to an
equipment interchange receipt (EIR). Version 0.2.0 also demonstrates invoice
reconciliation and draft declaration checks using synthetic data.
The demo makes no network calls and moves no money.

Python 3.10+ · MIT · Zero runtime dependencies

## Quickstart

From the repository root, install in an activated virtual environment and run
the demo and tests. Installation may fetch build and test tools.

```sh
python -m pip install -e ".[test]"
python -m vn_eport_kit.demo
python -m pytest -q
```

For an offline checkout with pytest already available, skip installation.
Set `$env:PYTHONPATH='src'` in PowerShell or `export PYTHONPATH=src` in a
POSIX shell, then run the same demo and test commands.

The order reaches `EIR_CREATED` and splits 100001 VND into 66667 and 33334 VND.
A separate two-container example records one simulated delivery in memory
and prints the declaration check result.

## Modules

| Module | Purpose |
| --- | --- |
| `models`, `state_machine`, `port_adapter` | Order records, state transitions and mock port operations |
| `qr_verify` | Structural payment QR checks |
| `invoice_split` | Parse VND and allocate integer shares |
| `invoice_ledger` | Check invoice arithmetic, reconcile containers and store allocations in SQLite |
| `customs_validate` | Extract booking codes and check declaration fields locally |

Use `verify_invoice_totals` before allocation. VAT is a whole percent of
subtotal less discount, with up to 2 VND deviation. Equal positive discount
and VAT are ambiguous. Both may be zero. `reconcile_invoices` returns sorted
container lists for missing, repeated and unexpected (`mismatched`) codes.

`InvoiceLedger()` uses memory. Pass a file path for persistent WAL storage.
Call `save_allocations(source_sha256, amounts)` with globally unique delivery
keys and check the sum against the invoice first. Once `mark_sent(key, status)`
records any status, only an identical allocation map for that source can
be saved again. Call `close()` when finished. The caller supplies the source
digest and delivery evidence.

`extract_booking_codes` recognizes Booking or BKG labels and returns an empty
list for missing or conflicting codes. Custom regexes capture the code in
group 1. Drafts expect one seal per container. A check digit mismatch produces
a warning. Use `validate_container_no(value, verify_check_digit=True)` for
strict ISO 6346 digit checks. These checks cannot establish official acceptance.

## Skills

- [ePort workflow](skills/eport-workflow/SKILL.md) covers order and payment evidence.
- [Invoice reconciliation](skills/invoice-reconcile/SKILL.md) covers discrepancies and partial delivery.
- [Customs declaration](skills/customs-declaration/SKILL.md) covers draft review before filing.

## Architecture

```mermaid
flowchart LR
    Plan[Booking and container] --> M[OrderMachine]
    M --> A[BasePortAdapter]
    A --> Mock[MockPortAdapter]
    M --> Q[QR checks]
    M --> P[Payment and EIR checks]
    M -->|exception or mismatch| R[NEEDS_RECONCILE]
    M -->|confirmed total| S[Integer invoice split]
```

Each `advance()` makes at most one adapter call and returns an immutable
snapshot. The full path includes two stages visible during adapter calls.

```text
DRAFT -> QUOTED -> SUBMITTING -> WAIT_PAYMENT -> QR_REQUESTING
      -> QR_READY -> PAID -> EIR_CREATED
```

The machine records intent before submission and QR creation. An exception
sets `NEEDS_RECONCILE` and propagates to the caller. Further calls in either
terminal stage do nothing. Missing payment or EIR evidence permits read-only
polling. A verified QR alone cannot advance the order to PAID.

**Scope.** The lock and state belong to one machine in memory. Restarting or
creating a second instance loses duplicate protection. A live integration
would need durable intent records, unique order keys, coordination across
workers and reconciliation with authoritative records before resuming.
See the [workflow skill](skills/eport-workflow/SKILL.md).

## Validation rules

- `verify_qr` checks a limited ASCII VietQR/EMV-style TLV profile. It checks
  CRC-16/CCITT-FALSE through the final 6304 header, currency 704, amount
  (54), and exactly one reference in 62/05 or 62/08. The sample omits bank
  routing data. CRC cannot authenticate the payee. This is a synthetic
  fixture with no claim of full payment interoperability.
- `parse_vnd_int` accepts nonnegative whole amounts such as `100.001,00`
  and `100,001.00`. Three digits after a separator indicate grouping.
  Nonzero cents raise `ValueError`.
- `split_by_weights` allocates whole VND by integer division, then gives
  leftover units to the largest remainders in stable input order.

## Tóm tắt tiếng Việt

Bộ công cụ minh họa quy trình ePort ngoại tuyến bằng dữ liệu giả, từ báo giá
đến kiểm tra QR, xác nhận thanh toán, đối chiếu EIR và chia tiền VND.
Khi kết quả gửi đơn hoặc yêu cầu QR chưa rõ, quy trình dừng để đối chiếu.
Trạng thái đơn hàng nằm trong bộ nhớ của từng phiên. Bản 0.2.0 bổ sung
đối chiếu hóa đơn và lưu phân bổ bằng SQLite trong bộ nhớ hoặc trên đĩa.
Khi đã ghi trạng thái gửi cho một phần hóa đơn, sổ sẽ chặn thay đổi phân bổ.
Mô-đun kiểm tra bản nháp rà soát booking, container, chì hải quan, trọng lượng
và số kiện. Demo không gửi hóa đơn hay nộp tờ khai.
