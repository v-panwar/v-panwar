from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppConfig:
    book_url: str = "https://online.vitalsource.com/reader/books/200-ANBDLK-15-EN-SG-E/"
    profile_dir: Path = Path("Scraping_Project/.profile")
    default_out_dir: Path = Path("o/p")

    # Heuristic selectors (can be updated if UI changes).
    # Capture falls back to viewport screenshot if no container is found.
    reader_container_selectors: tuple[str, ...] = (
        # Prefer higher-level containers over raw canvases to avoid matching thumbnails.
        "[data-testid*='reader']",
        "[data-testid*='page-view']",
        "[data-testid*='page']",
        "[class*='Reader']",
        "[class*='reader']",
        "[class*='PageView']",
        "[class*='pageView']",
        "[class*='Page']",
    )

    # Page navigation/verification selectors (best-effort; varies by UI).
    page_number_input_selectors: tuple[str, ...] = (
        "input[aria-label*='page' i]",
        "input[placeholder*='page' i]",
        "input[type='number']",
        "[role='spinbutton']",
    )

    page_number_text_selectors: tuple[str, ...] = (
        "[aria-label*='page' i]",
        "[data-testid*='page' i]",
        "[class*='page' i]",
    )

    next_button_selectors: tuple[str, ...] = (
        "button:has-text('Next')",
        "[role='button']:has-text('Next')",
        "button[aria-label*='next' i]",
        "[aria-label*='next' i]",
    )

    prev_button_selectors: tuple[str, ...] = (
        "button:has-text('Prev')",
        "button:has-text('Previous')",
        "[role='button']:has-text('Previous')",
        "button[aria-label*='prev' i]",
        "button[aria-label*='previous' i]",
        "[aria-label*='prev' i]",
        "[aria-label*='previous' i]",
    )

