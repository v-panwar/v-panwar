## TODO (living checklist)

### Now
- [ ] Scaffold Python project under `Scraping_Project/` (CLI structure)
- [ ] Add deps: Playwright + PDF builder (keep minimal)
- [ ] Implement `login` command (persistent profile; manual login)
- [ ] Implement `capture` command
  - [ ] Args: module name, start page, end page, output dir (`o/p/`)
  - [ ] Navigate to start page reliably (page box if present; fallback next/prev)
  - [ ] Wait-for-stable page render
  - [ ] Screenshot page container only
  - [ ] Resume: skip existing image files
  - [ ] Throttling: per-page jitter + periodic rest
  - [ ] Retries + clear error reporting (page number)
- [ ] Implement `build-pdf` command (images → module PDF)
- [ ] Implement optional `merge` command (module PDFs → book PDF)

### Soon
- [ ] Add `config.json` support for module ranges
- [ ] Add `manifest.json` per module run (captured pages, failures)
- [ ] Add a “selector diagnostics” mode for when UI changes

### Later (optional)
- [ ] Optional `--use-print` mode if site print/export is stable and permitted
- [ ] Optional OCR step (only if you ever want searchable PDFs)

