"""Review departure and photo metadata without inferring missing identifiers."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable


@dataclass(frozen=True)
class DepartureRecord:
    container_no: str
    loading_done_at: datetime | None = None
    yard_out_at: datetime | None = None
    port_gate_in_at: datetime | None = None
    destination_port: str = ""
    booking_no: str = ""


@dataclass(frozen=True)
class DepartureVerdict:
    verified: bool
    source: str
    timestamp: datetime | None
    reason: str


def verify_departure_evidence(record: DepartureRecord, now: datetime) -> DepartureVerdict:
    def reject(reason: str) -> DepartureVerdict:
        return DepartureVerdict(False, "", None, reason)

    if not (record.container_no or "").strip():
        return reject("missing container")
    loaded = record.loading_done_at
    direct = record.yard_out_at is not None
    stamp = record.yard_out_at if direct else record.port_gate_in_at
    if not isinstance(stamp, datetime) or not isinstance(now, datetime):
        return reject("missing or invalid timestamp")
    try:
        if stamp > now:
            return reject("future evidence")
        if direct:
            if loaded is not None and stamp < loaded:
                return reject("yard exit before loading completed")
            if isinstance(record.port_gate_in_at, datetime) and record.port_gate_in_at < stamp:
                return reject("port gate-in before yard exit")
            return DepartureVerdict(True, "YARD_OUT", stamp, "direct evidence")
        if not isinstance(loaded, datetime) or stamp <= loaded:
            return reject("gate-in must follow completed loading")
    except TypeError:
        return reject("incompatible timestamps")
    if not (record.destination_port or "").strip() or not (record.booking_no or "").strip():
        return reject("missing destination or booking")
    return DepartureVerdict(True, "PORT_GATE_IN", stamp, "indirect evidence")


@dataclass(frozen=True)
class SealPhotoEvent:
    photo_id: str
    container_no: str
    seal_no: str
    captured_at: datetime


def match_seal_photos(expected_by_cont: dict[str, str],
                      events: Iterable[SealPhotoEvent]) -> dict[str, list[str]]:
    """Report container IDs by outcome and unknown photo IDs separately."""
    groups = defaultdict(list)
    identities = defaultdict(set)
    unknown = set()
    for event in events:
        cont = event.container_no
        identities[event.photo_id].add((cont, event.seal_no))
        if not cont.strip() or cont not in expected_by_cont:
            unknown.add(event.photo_id)
        else:
            groups[cont].append(event)

    report = {key: [] for key in ("matched", "missing_photo", "seal_mismatch", "ambiguous")}
    for cont, expected in sorted(expected_by_cont.items()):
        photos = groups[cont]
        seals = {p.seal_no for p in photos}
        if not photos:
            status = "missing_photo"
        elif len(seals) > 1 or any(
            not p.photo_id.strip() or len(identities[p.photo_id]) > 1 for p in photos
        ):
            status = "ambiguous"
        elif not expected.strip() or expected not in seals:
            status = "seal_mismatch"
        else:
            status = "matched"
        report[status].append(cont)
    report["unmatched_photo"] = sorted(unknown)
    return report
