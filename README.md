# vn-eport-kit

An offline Python example for following an ePort order from a booking to an
equipment interchange receipt (EIR). The demo uses one synthetic container,
`DEMO1234567`. It makes no network calls and moves no money.

Python 3.10+ · MIT · Zero runtime dependencies

## Run locally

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

The demo ends at `EIR_CREATED` and allocates 100001 VND as 66667 and 33334 VND.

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
Trạng thái chỉ được lưu trong bộ nhớ của từng phiên.
