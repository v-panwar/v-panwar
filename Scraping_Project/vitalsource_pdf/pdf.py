from __future__ import annotations

from pathlib import Path

from PIL import Image
from pypdf import PdfMerger

from vitalsource_pdf.utils import ensure_dir


def build_pdf_from_images(*, images_dir: Path, out_pdf: Path, jpeg_quality: int = 95) -> None:
    """
    Build a single PDF from a directory of page images.

    Args:
        images_dir: Directory containing images (expects sortable names like 0001.png).
        out_pdf: Output PDF path.
        jpeg_quality: JPEG quality when conversions occur.
    """
    if not images_dir.exists():
        raise FileNotFoundError(f"Images directory does not exist: {images_dir}")

    images = sorted([p for p in images_dir.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg"}])
    if not images:
        raise RuntimeError(f"No images found in {images_dir}")

    ensure_dir(out_pdf.parent)

    pil_images: list[Image.Image] = []
    for p in images:
        img = Image.open(p)
        # Ensure PDF-compatible mode
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        pil_images.append(img)

    first, rest = pil_images[0], pil_images[1:]
    first.save(
        out_pdf,
        "PDF",
        resolution=100.0,
        save_all=True,
        append_images=rest,
        quality=jpeg_quality,
    )

    for img in pil_images:
        try:
            img.close()
        except Exception:
            pass


def merge_pdfs(*, out_pdf: Path, input_pdfs: list[Path]) -> None:
    """
    Merge multiple PDFs into one.

    Args:
        out_pdf: Output PDF path.
        input_pdfs: List of PDFs to merge (in order).
    """
    if not input_pdfs:
        raise ValueError("No input PDFs provided.")

    ensure_dir(out_pdf.parent)

    merger = PdfMerger()
    try:
        for p in input_pdfs:
            if not p.exists():
                raise FileNotFoundError(f"Missing input PDF: {p}")
            merger.append(str(p))
        merger.write(str(out_pdf))
    finally:
        merger.close()

