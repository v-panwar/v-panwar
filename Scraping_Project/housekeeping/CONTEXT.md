## What we are building

A personal-use automation tool to save a VitalSource book to PDFs by capturing the reader **page-by-page** (paginated “slide/PPT style”) and assembling images into PDFs.

- **Book URL**: `https://online.vitalsource.com/reader/books/200-ANBDLK-15-EN-SG-E/`
- **Scale**: ~600 pages total
- **Output**: module-wise PDFs under `o/p/` (and optionally a merged `book.pdf`)

## Roles (how the assistant should act)

- **Solution designer**: propose the simplest viable approach with trade-offs and a concrete plan.
- **Senior developer**: implement incrementally with small diffs, keep it maintainable, and follow `RULE.md` (plan-first + blueprint before code changes; never commit secrets).

## Non-goals / constraints

- **No credentials sharing**: password should never be shared in chat or committed. Prefer manual login once and reuse a saved browser session.
- **No DRM bypass**: we only automate what the UI/entitlements permit.
- **Fidelity requirements**: “good enough to read”; no need for clickable links or perfect typesetting.

## Proposed technical approach

- **Automation**: Python + Playwright (Chromium)
- **Session**: persistent browser profile (manual login once; reused across runs)
- **Capture**: screenshot the page container for each page in a module range
- **Assemble**: convert screenshots to a module PDF; optionally merge module PDFs
- **Stability**: human-pace throttling, retries, and resume support

## Folder layout (target)

- `Scraping_Project/` (project code)
- `o/p/`
  - `<module_slug>/images/0001.png ...`
  - `<module_slug>/<module_slug>.pdf`
  - `book.pdf` (optional)
- `Scraping_Project/housekeeping/` (this folder)
  - `CONTEXT.md` (this file)
  - `TODO.md`
  - `DECISIONS.md`

