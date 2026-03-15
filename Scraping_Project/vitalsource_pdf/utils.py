from __future__ import annotations

import random
import re
import time
from pathlib import Path


def slugify(value: str) -> str:
    """
    Convert an arbitrary string to a filesystem-friendly slug.

    Args:
        value: Input string.

    Returns:
        A lowercase slug containing letters, numbers, dashes, and underscores.
    """
    value = value.strip().lower()
    value = re.sub(r"\s+", "-", value)
    value = re.sub(r"[^a-z0-9\-_]+", "", value)
    value = re.sub(r"-{2,}", "-", value).strip("-")
    return value or "module"


def ensure_dir(path: Path) -> None:
    """
    Ensure directory exists.

    Args:
        path: Directory path.
    """
    path.mkdir(parents=True, exist_ok=True)


def jitter_sleep(min_s: float, max_s: float) -> None:
    """
    Sleep for a random duration in [min_s, max_s].

    Args:
        min_s: Minimum seconds.
        max_s: Maximum seconds.
    """
    if max_s < min_s:
        min_s, max_s = max_s, min_s
    time.sleep(random.uniform(min_s, max_s))

