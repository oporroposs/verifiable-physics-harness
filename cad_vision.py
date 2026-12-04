import io
from pathlib import Path
import fitz  # PyMuPDF
from PIL import Image, ImageDraw


def index_and_overview_pdf(pdf_path: str, out_dir: str = "/tmp/cad_views") -> dict:
    """Extracts sheet titles and saves 120-DPI grid-overlaid overview PNGs."""
    doc = fitz.open(pdf_path)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    manifest = {"total_pages": len(doc), "sheets": []}

    for idx, page in enumerate(doc):
        page_num = idx + 1
        raw_text = page.get_text("text").strip()
        summary_lines = [line.strip() for line in raw_text.splitlines() if line.strip()][:12]

        pix = page.get_pixmap(dpi=120)
        img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
        draw = ImageDraw.Draw(img)
        w, h = img.size

        for frac in [0.25, 0.5, 0.75]:
            draw.line([(w * frac, 0), (w * frac, h)], fill=(255, 0, 0), width=2)
            draw.line([(0, h * frac), (w, h * frac)], fill=(255, 0, 0), width=2)

        overview_path = str(Path(out_dir) / f"page_{page_num:02d}_overview.png")
        img.save(overview_path)
        manifest["sheets"].append({
            "page": page_num,
            "overview_image": overview_path,
            "header_text_preview": " | ".join(summary_lines),
        })

    return manifest


def crop_cad_region(
    pdf_path: str,
    page_num: int,
    x_min: float,
    y_min: float,
    x_max: float,
    y_max: float,
    out_path: str = "/tmp/cad_crop.png",
    dpi: int = 350,
) -> str:
    """Vector-clips normalized [0.0, 1.0] box on a CAD PDF sheet and renders at 350 DPI."""
    doc = fitz.open(pdf_path)
    page = doc[page_num - 1]
    rect = page.rect

    x0 = max(0.0, x_min - 0.02) * rect.width
    y0 = max(0.0, y_min - 0.02) * rect.height
    x1 = min(1.0, x_max + 0.02) * rect.width
    y1 = min(1.0, y_max + 0.02) * rect.height

    clip_rect = fitz.Rect(x0, y0, x1, y1)
    pix = page.get_pixmap(clip=clip_rect, dpi=dpi)
    pix.save(out_path)
    return out_path
