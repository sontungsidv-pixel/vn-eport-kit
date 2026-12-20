"""ASCII EMV-style TLV subset for offline checks."""

import re
from binascii import crc_hqx


def crc16(payload: str) -> str:
    return f"{crc_hqx(payload.encode('ascii'), 0xFFFF):04X}"


def _fields(data: str) -> dict[str, str]:
    fields = {}
    while data:
        header = data[:4]
        if len(header) != 4 or not header.isdigit():
            raise ValueError("Invalid header")
        tag, size = header[:2], int(header[2:])
        if not size or size > len(data) - 4 or tag in fields:
            raise ValueError("Invalid length or duplicate tag")
        fields[tag] = data[4:4 + size]
        data = data[4 + size:]
    return fields


def verify_qr(payload: str, amount_vnd: int, reference: str) -> bool:
    """Match exact additional-data reference (62/05 or demo purpose 62/08)."""
    if (not isinstance(payload, str) or not payload.isascii()
            or not payload.isprintable() or type(amount_vnd) is not int
            or amount_vnd <= 0 or not reference):
        return False
    try:
        fields = _fields(payload)
        extra = _fields(fields["62"])
        refs = [extra[k] for k in ("05", "08") if k in extra]
        return (
            payload.startswith("000201")
            and list(fields)[-1] == "63"
            and len(fields["63"]) == 4
            and fields["63"] == crc16(payload[:-4])
            and fields["53"] == "704"
            and re.fullmatch(r"[0-9]+(?:\.00)?", fields["54"]) is not None
            and int(fields["54"].split(".")[0]) == amount_vnd
            and refs == [reference]
        )
    except (KeyError, ValueError):
        return False
