## Scraping_Project (VitalSource → PDF)

Personal-use tool to capture a paginated VitalSource reader **page-by-page** and assemble module-wise PDFs under `o/p/`.

### Key idea

- Use a **persistent browser profile** so you can login once and reuse the session.
- Capture the visible page area as images.
- Build a PDF from captured images (image-based PDF).

### Setup

Create a virtual environment at repo root (recommended by `RULE.md`):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

Install dependencies:

```bash
pip install -r Scraping_Project/requirements.txt
python -m playwright install chromium
```

### Usage

Login (first time, non-headless):

```bash
python -m vitalsource_pdf login --url "https://online.vitalsource.com/reader/books/200-ANBDLK-15-EN-SG-E/"
```

Capture a module (page range):

```bash
python -m vitalsource_pdf capture --module "module-1" --start-page 1 --end-page 25 --out "o/p"
```

Build a module PDF:

```bash
python -m vitalsource_pdf build-pdf --module "module-1" --out "o/p"
```

Optional: merge multiple module PDFs into one:

```bash
python -m vitalsource_pdf merge --out "o/p/book.pdf" "o/p/module-1/module-1.pdf" "o/p/module-2/module-2.pdf"
```

### Notes

- This tool does **not** store passwords. Prefer manual login using the `login` command.
- If the UI changes, you may need to update selectors in `vitalsource_pdf/config.py`.

