---
name: warehouse-cutoff
description: Review Vietnamese or English warehouse cutoff notes, flag containers near deadline and reconcile concurrent edits to a full loading plan.
---

# Review warehouse deadlines

Use one deadline note per container. Establish the operating date and local
time zone before comparing timestamps. Keep the original note for review.
For example, with a December reference date, `DEMO-A CUT 12H 20/12` means
noon on 20 December. Confirm the year around New Year. Equipment types such
as 20HC carry no deadline.

Use `parse_cutoff_time` with the reference date. Resolve competing times,
invalid dates and missing clocks with the planner. Leave uncertain deadlines
unknown. Compare actual gate-in and cutoff in the same local time using
`classify_cutoff_risk`. List missed and approaching deadlines first, with
container, deadline and remaining time. Flag any late gate-in separately
because GATED_IN records arrival regardless of punctuality.

When saving a plan, read revision and rows together with `snapshot()`.
Merge edits by container_no and check every omission against intended
removals. Pass all retained rows and the original revision to `upsert_rows`.
On RevisionConflict, reload and compare the original, proposed and latest
rows. Resolve overlapping edits before retrying. Never replay an old
snapshot with a newer revision.
