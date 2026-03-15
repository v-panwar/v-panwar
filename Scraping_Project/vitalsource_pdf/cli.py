from __future__ import annotations

import argparse
import sys
from pathlib import Path

from vitalsource_pdf.config import AppConfig
from vitalsource_pdf.pdf import build_pdf_from_images, merge_pdfs
from vitalsource_pdf.runner import capture_range, login_interactive
from vitalsource_pdf.utils import slugify


def _path(value: str) -> Path:
    return Path(value).expanduser()


def main(argv: list[str] | None = None) -> int:
    """
    CLI entrypoint.

    Args:
        argv: Optional argv override.

    Returns:
        Process exit code.
    """
    cfg = AppConfig()
    parser = argparse.ArgumentParser(prog="vitalsource_pdf")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_login = sub.add_parser("login", help="Open browser and login interactively.")
    p_login.add_argument("--url", default=cfg.book_url, help="Book reader URL.")
    p_login.add_argument(
        "--profile-dir",
        type=_path,
        default=cfg.profile_dir,
        help="Persistent profile directory (stores session locally).",
    )

    p_cap = sub.add_parser("capture", help="Capture a page range as images.")
    p_cap.add_argument("--url", default=cfg.book_url, help="Book reader URL.")
    p_cap.add_argument("--module", required=True, help="Module name (used for output folder).")
    p_cap.add_argument("--start-page", type=int, required=True, help="Start page number (1-based).")
    p_cap.add_argument("--end-page", type=int, required=True, help="End page number (inclusive).")
    p_cap.add_argument(
        "--out",
        type=_path,
        default=cfg.default_out_dir,
        help='Output root directory (default: "o/p").',
    )
    p_cap.add_argument(
        "--profile-dir",
        type=_path,
        default=cfg.profile_dir,
        help="Persistent profile directory (stores session locally).",
    )
    p_cap.add_argument("--headless", action="store_true", help="Run browser headless.")
    p_cap.add_argument("--min-delay", type=float, default=0.8, help="Min per-page delay (seconds).")
    p_cap.add_argument("--max-delay", type=float, default=2.0, help="Max per-page delay (seconds).")
    p_cap.add_argument("--rest-every", type=int, default=25, help="Rest every N pages (0 disables).")
    p_cap.add_argument("--rest-seconds", type=float, default=15.0, help="Rest duration in seconds.")
    p_cap.add_argument(
        "--start-index",
        type=int,
        default=1,
        help="Image numbering start (default 1). Useful when capturing in parts.",
    )

    p_pdf = sub.add_parser("build-pdf", help="Build a module PDF from captured images.")
    p_pdf.add_argument("--module", required=True, help="Module name used during capture.")
    p_pdf.add_argument(
        "--out",
        type=_path,
        default=cfg.default_out_dir,
        help='Output root directory (default: "o/p").',
    )
    p_pdf.add_argument(
        "--images-subdir",
        default="images",
        help='Images folder under module dir (default: "images").',
    )
    p_pdf.add_argument("--quality", type=int, default=95, help="JPEG quality if conversion is needed.")

    p_merge = sub.add_parser("merge", help="Merge PDFs into one.")
    p_merge.add_argument("--out", type=_path, required=True, help="Output PDF path.")
    p_merge.add_argument("pdfs", nargs="+", type=_path, help="Input PDFs to merge (in order).")

    args = parser.parse_args(argv)

    if args.cmd == "login":
        login_interactive(url=args.url, profile_dir=args.profile_dir)
        return 0

    if args.cmd == "capture":
        if args.min_delay > args.max_delay:
            parser.error("--min-delay must be <= --max-delay")
        if args.rest_every < 0:
            parser.error("--rest-every must be >= 0")
        if args.start_index < 1:
            parser.error("--start-index must be >= 1")
        module_slug = slugify(args.module)
        module_dir = args.out / module_slug
        images_dir = module_dir / "images"
        capture_range(
            url=args.url,
            profile_dir=args.profile_dir,
            images_dir=images_dir,
            start_page=args.start_page,
            end_page=args.end_page,
            headless=args.headless,
            min_delay_s=args.min_delay,
            max_delay_s=args.max_delay,
            rest_every=args.rest_every,
            rest_seconds=args.rest_seconds,
            start_index=args.start_index,
        )
        return 0

    if args.cmd == "build-pdf":
        if not (1 <= args.quality <= 100):
            parser.error("--quality must be between 1 and 100")
        module_slug = slugify(args.module)
        module_dir = args.out / module_slug
        images_dir = module_dir / args.images_subdir
        out_pdf = module_dir / f"{module_slug}.pdf"
        build_pdf_from_images(images_dir=images_dir, out_pdf=out_pdf, jpeg_quality=args.quality)
        return 0

    if args.cmd == "merge":
        merge_pdfs(out_pdf=args.out, input_pdfs=args.pdfs)
        return 0

    print(f"Unknown command: {args.cmd}", file=sys.stderr)
    return 2

