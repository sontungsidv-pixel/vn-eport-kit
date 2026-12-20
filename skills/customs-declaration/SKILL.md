---
name: customs-declaration
description: Review a draft customs declaration offline for conflicting booking labels, container numbers, seals, gross weight and package count before manual review.
---

# Review a declaration draft

1. Read the supplied local text. Use extract_booking_codes with the source's booking pattern and capture the complete code in group 1. If the result is empty, report a missing or ambiguous booking and stop. Never choose the first conflicting label.
2. Preserve container order and duplicates. Pair each container with its seal in the same order. Keep the literal dot after the seal region. Do not silently repair malformed numbers.
3. Build DeclarationDraft with the booking, containers, seals, positive gross weight and positive integer package count. Run validate_declaration_draft.
4. Report errors and warnings separately by position. For strict check digits use validate_container_no with verify_check_digit=True and flag any failure for correction against the source.
5. State whether the structural checks passed. Leave filing and official acceptance to the responsible reviewer. Avoid disclosing source text and use only DEMO-prefixed identifiers in examples.
