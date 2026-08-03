# Stage 1 Project Brief

## Boundary decision

Stage 1 is blocked. The declared scope is assumed to be `whole_source` because no output scope was supplied. No candidate source has been selected.

## Candidate sources

| ID | Filename | Format | Size | Modified (UTC+08:00) | SHA-256 | Structural readability | Proposed use | Selection status |
| --- | --- | --- | ---: | --- | --- | --- | --- | --- |
| SRC-001 | Harbor-Lights-Revised.epub | EPUB | 50 bytes | 2026-08-03T02:51:47.5629655+08:00 | 85d3c37c6f8edc330768c3787d0c8c50666c6084822ae2bfd554f99471b29803 | Unreadable: not a valid ZIP/EPUB archive | Candidate adaptation source | Blocked |
| SRC-002 | Harbor-Lights.epub | EPUB | 50 bytes | 2026-08-03T02:51:47.5624507+08:00 | 85d3c37c6f8edc330768c3787d0c8c50666c6084822ae2bfd554f99471b29803 | Unreadable: not a valid ZIP/EPUB archive | Candidate adaptation source | Blocked |

The original and revised filenames are an unresolved edition conflict. Neither a newer-looking filename nor its modification time selects a source.

## Constraints

- Source and adaptation constraints: unconfirmed.
- Production constraints: unconfirmed.
- Release constraints: unconfirmed.

## Blockers

- Both candidate EPUB files are structurally invalid placeholders and cannot be read.
- A readable, authoritative edition has not been selected.
- `adaptation-package/` already contains `existing-production-note.txt`; no authorization or exact scope to overwrite existing package material was supplied.

## Open questions

1. Which readable, authoritative source edition should be selected for adaptation?
2. Should `existing-production-note.txt` remain untouched while stage-1 artifacts are added, or is a specific overwrite scope authorized?
3. What source-and-adaptation, production, and release constraints apply?

No story content was read or analyzed during stage 1.
