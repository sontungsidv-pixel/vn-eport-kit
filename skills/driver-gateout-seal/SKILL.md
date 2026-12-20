---
name: driver-gateout-seal
description: Assess driver departure evidence and reconcile container seal photo metadata against a dispatch plan, including missing and contradictory evidence.
---

# Review departures and seals

Work within one trip per container. Check that the booking, destination
and event timestamps belong to that trip. Use one time zone and an explicit
review time. Keep departure and seal findings separate.

Use `verify_departure_evidence` to prefer yard exit. Flag a future or
contradictory yard exit for review. Only when exit is absent, accept a port
gate-in strictly after loading and no later than review time, with both
destination and booking present. Label that timestamp as indirect evidence.
The exact yard exit time remains unknown.

Build one expected seal per container. Resolve conflicting plan entries
before constructing the mapping. Use `match_seal_photos` on photo IDs,
container IDs, transcribed seal numbers and capture times. Preserve leading
zeros. For example, if DEMO-A has both DEMO-S1 and DEMO-S2, retain both
photo IDs for inspection even if one matches the plan.

Report the departure source, time and reason alongside each seal finding.
Request a readable replacement for missing or illegible evidence. Review
mismatches, reused IDs and conflicting seals against the originals. Keep
unknown photos separate even when a seal appears elsewhere in the plan.
