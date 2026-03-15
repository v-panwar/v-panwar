from __future__ import annotations

import re
import time
from pathlib import Path

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

from vitalsource_pdf.config import AppConfig
from vitalsource_pdf.utils import ensure_dir, jitter_sleep


def login_interactive(url: str, profile_dir: Path) -> None:
    """
    Open a browser with a persistent profile for manual login.

    Args:
        url: Book reader URL.
        profile_dir: Persistent profile directory (stores session locally).
    """
    ensure_dir(profile_dir)
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
        )
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded")
        print()
        print("Login window opened.")
        print("1) Complete login in the browser.")
        print("2) Confirm you can see the book reader page.")
        print("3) Close the browser window when done.")
        print()
        try:
            # Wait until the user closes the page/window.
            while not page.is_closed():
                time.sleep(0.5)
        except KeyboardInterrupt:
            pass
        finally:
            try:
                context.close()
            except Exception:
                pass


def _first_visible_locator(page, selectors: tuple[str, ...]):
    for sel in selectors:
        loc = page.locator(sel).first
        try:
            if loc.count() > 0 and loc.is_visible():
                return loc
        except Exception:
            continue
    return None


def _find_best_container(page, cfg: AppConfig):
    """
    Find the best candidate element to screenshot.

    Strategy:
    - Try a set of selectors.
    - Choose the largest visible element (by bounding box area) to avoid matching thumbnails.
    """
    viewport = page.viewport_size or {"width": 1600, "height": 900}
    vw, vh = viewport["width"], viewport["height"]
    min_area = (vw * vh) * 0.10  # 10% of viewport
    # Try to avoid selecting the left "Contents" pane by biasing to the right side.
    min_x = vw * 0.18
    min_w = vw * 0.35
    min_h = vh * 0.35

    best = None
    best_area = 0.0
    for sel in cfg.reader_container_selectors:
        loc = page.locator(sel)
        try:
            count = loc.count()
        except Exception:
            continue
        for idx in range(min(count, 25)):
            cand = loc.nth(idx)
            try:
                if not cand.is_visible():
                    continue
                box = cand.bounding_box()
                if not box:
                    continue
                if box["x"] < min_x:
                    continue
                if box["width"] < min_w or box["height"] < min_h:
                    continue
                area = float(box["width"]) * float(box["height"])
                if area < min_area:
                    continue
                if area > best_area:
                    best_area = area
                    best = cand
            except Exception:
                continue

    return best


_PAGE_RE = re.compile(r"(?P<cur>\d+)\s*(?:/|of)\s*(?P<total>\d+)", re.IGNORECASE)


def _parse_page_number(text: str) -> int | None:
    text = (text or "").strip()
    if not text:
        return None
    m = _PAGE_RE.search(text)
    if m:
        try:
            return int(m.group("cur"))
        except Exception:
            return None
    # Sometimes only the current page number is displayed.
    if text.isdigit():
        try:
            return int(text)
        except Exception:
            return None
    return None


def _get_current_page_number(page, cfg: AppConfig) -> int | None:
    """
    Best-effort current page number extraction.

    Tries:
    - Page number input value (if present).
    - Common page indicator text patterns like "15 / 600" or "15 of 600".
    """
    # Input-based (best)
    for sel in cfg.page_number_input_selectors:
        loc = page.locator(sel).first
        try:
            if loc.count() == 0 or not loc.is_visible():
                continue
            val = loc.input_value()
            parsed = _parse_page_number(val) or (int(val) if val.strip().isdigit() else None)
            if parsed is not None:
                return parsed
        except Exception:
            continue

    # Text-based (fallback)
    for sel in cfg.page_number_text_selectors:
        loc = page.locator(sel).first
        try:
            if loc.count() == 0 or not loc.is_visible():
                continue
            txt = loc.inner_text()
            parsed = _parse_page_number(txt)
            if parsed is not None:
                return parsed
        except Exception:
            continue
    return None


def _wait_for_bbox_stable(locator, *, stable_ms: int = 900, poll_ms: int = 300) -> None:
    """
    Wait until the locator bounding box stops changing for stable_ms.
    """
    checks = max(2, stable_ms // poll_ms)
    prev = None
    stable = 0
    for _ in range(int(checks * 3)):  # allow some wiggle
        box = locator.bounding_box()
        if box is None:
            time.sleep(poll_ms / 1000.0)
            continue
        cur = (round(box["x"], 1), round(box["y"], 1), round(box["width"], 1), round(box["height"], 1))
        if prev == cur:
            stable += 1
            if stable >= checks:
                return
        else:
            stable = 0
            prev = cur
        time.sleep(poll_ms / 1000.0)


def _wait_for_page_stable(page, cfg: AppConfig, *, expect_page: int | None, timeout_s: float = 12.0) -> None:
    """
    Wait until the page appears stable and (if possible) matches expect_page.
    """
    start = time.time()
    last_seen = None
    while True:
        if time.time() - start > timeout_s:
            raise RuntimeError(f"Timed out waiting for page to stabilize (expected={expect_page}, seen={last_seen})")

        seen = _get_current_page_number(page, cfg)
        if seen is not None:
            last_seen = seen
            if expect_page is not None and seen != expect_page:
                # Give it time to update.
                page.wait_for_timeout(200)
                continue

        container = _find_best_container(page, cfg)
        if container is None:
            # If we can't find container, at least wait a little for the UI to settle.
            page.wait_for_timeout(500)
            # If we can read the page number and it matches, we accept.
            if expect_page is None or (last_seen == expect_page):
                return
            continue

        try:
            _wait_for_bbox_stable(container, stable_ms=900, poll_ms=300)
            return
        except PlaywrightError:
            page.wait_for_timeout(250)


def _goto_page(page, cfg: AppConfig, target_page: int) -> None:
    """
    Navigate to target_page before capture begins.
    """
    if target_page <= 0:
        raise ValueError("target_page must be positive.")

    # Try direct input jump.
    for sel in cfg.page_number_input_selectors:
        inp = page.locator(sel).first
        try:
            if inp.count() == 0 or not inp.is_visible():
                continue
            inp.click()
            inp.fill(str(target_page))
            page.keyboard.press("Enter")
            _wait_for_page_stable(page, cfg, expect_page=target_page, timeout_s=15.0)
            return
        except Exception:
            continue

    # Fallback: step navigation if current page is known.
    cur = _get_current_page_number(page, cfg)
    if cur is None:
        raise RuntimeError(
            "Could not find a 'go to page' input or current page indicator. "
            "Open the book at the desired start page manually, then rerun capture."
        )
    steps = target_page - cur
    if steps == 0:
        return

    def click_next() -> None:
        for bsel in cfg.next_button_selectors:
            btn = page.locator(bsel).first
            try:
                if btn.count() > 0 and btn.is_visible() and btn.is_enabled():
                    btn.click()
                    return
            except Exception:
                continue
        page.keyboard.press("ArrowRight")

    def click_prev() -> None:
        for bsel in cfg.prev_button_selectors:
            btn = page.locator(bsel).first
            try:
                if btn.count() > 0 and btn.is_visible() and btn.is_enabled():
                    btn.click()
                    return
            except Exception:
                continue
        page.keyboard.press("ArrowLeft")

    for _ in range(abs(steps)):
        if steps > 0:
            click_next()
        else:
            click_prev()
        # Wait for a page change if we can detect it, otherwise wait for stability.
        _wait_for_page_stable(page, cfg, expect_page=None, timeout_s=12.0)
    # Final verification if possible
    seen = _get_current_page_number(page, cfg)
    if seen is not None and seen != target_page:
        raise RuntimeError(f"Navigation mismatch: expected page {target_page}, but reader shows {seen}.")


def capture_range(
    *,
    url: str,
    profile_dir: Path,
    images_dir: Path,
    start_page: int,
    end_page: int,
    headless: bool,
    min_delay_s: float,
    max_delay_s: float,
    rest_every: int,
    rest_seconds: float,
    start_index: int,
) -> None:
    """
    Capture a range of pages as screenshots.

    This is intentionally heuristic-driven: it tries to find a likely reader container,
    and falls back to full-page screenshot if it can't.

    Args:
        url: Book reader URL.
        profile_dir: Persistent profile directory (stores session locally).
        images_dir: Directory to store captured images.
        start_page: Start page number (1-based, informational).
        end_page: End page number (inclusive, informational).
        headless: Run browser headless.
        min_delay_s: Minimum per-page delay.
        max_delay_s: Maximum per-page delay.
        rest_every: Rest every N pages (0 disables).
        rest_seconds: Rest duration seconds.
        start_index: Image numbering start (1-based).
    """
    if start_page <= 0 or end_page <= 0:
        raise ValueError("start_page and end_page must be positive.")
    if end_page < start_page:
        raise ValueError("end_page must be >= start_page.")

    ensure_dir(images_dir)
    cfg = AppConfig()

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=headless,
            viewport={"width": 1600, "height": 900},
        )
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded")

        # Best-effort: wait a bit for reader to render.
        page.wait_for_timeout(1500)
        # Ensure we are at the actual requested start page.
        _goto_page(page, cfg, start_page)

        total = end_page - start_page + 1
        for i in range(total):
            expected_page = start_page + i
            img_idx = start_index + i
            img_path = images_dir / f"{img_idx:04d}.png"
            if img_path.exists():
                # Resume support
                continue

            last_err: Exception | None = None
            for attempt in range(1, 4):
                try:
                    _wait_for_page_stable(page, cfg, expect_page=expected_page, timeout_s=15.0)
                    container = _find_best_container(page, cfg)
                    if container is None:
                        print(
                            f"[warn] No reader container found; falling back to viewport screenshot for page {expected_page}."
                        )
                        page.screenshot(path=str(img_path), full_page=False)
                    else:
                        container.screenshot(path=str(img_path))
                    last_err = None
                    break
                except (PlaywrightTimeoutError, PlaywrightError, RuntimeError) as e:
                    last_err = e
                    page.wait_for_timeout(350)
                    if attempt < 3:
                        continue
            if last_err is not None:
                raise RuntimeError(
                    f"Failed to capture page {expected_page} as {img_path.name}: {last_err}"
                ) from last_err

            # Navigate to next page except after final capture.
            if i < total - 1:
                # Prefer clicking "Next" if present; fallback to ArrowRight.
                clicked = False
                for bsel in cfg.next_button_selectors:
                    btn = page.locator(bsel).first
                    try:
                        if btn.count() > 0 and btn.is_visible() and btn.is_enabled():
                            btn.click()
                            clicked = True
                            break
                    except Exception:
                        continue
                if not clicked:
                    page.keyboard.press("ArrowRight")
                jitter_sleep(min_delay_s, max_delay_s)

                if rest_every and (i + 1) % rest_every == 0:
                    time.sleep(rest_seconds)

        context.close()

