
from pathlib import Path

import pdfplumber


def extract_text(path: Path) -> str:
    with pdfplumber.open(path) as pdf:
        pages = [
            page.extract_text(layout=True) or ""
            for page in pdf.pages
        ]

    if not pages:
        raise ValueError("Statement contains no pages")

    if any(not page.strip() for page in pages):
        raise ValueError("Statement contains pages requiring OCR")

    return "\n\n".join(
        f"--- Page {i} ---\n{page}"
        for i, page in enumerate(pages, start=1)
    )
