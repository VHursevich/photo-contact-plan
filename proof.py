"""Small PDF writer for contact prints with selectable frame numbers."""

import io
import os
import tempfile
from itertools import groupby
from pathlib import Path

from layout import Layout

PT = 72 / 254  # PDF points per tenth of a millimetre
CAPTION = 55


def preview(path, width, height, dpi, cover):
    # Decode, orient and discard metadata. Cropped pixels are excluded from the
    # embedded stream so an extracted thumbnail matches the printed selection.
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise ValueError("install Pillow to print image files") from exc
    box = tuple(max(1, round(n * dpi / 254)) for n in (width, height))
    try:
        with Image.open(path) as original:
            oriented = ImageOps.exif_transpose(original)
            if cover:
                oriented = ImageOps.fit(oriented, box, method=Image.Resampling.LANCZOS)
            else:
                oriented.thumbnail(box, Image.Resampling.LANCZOS)
            rgba = oriented.convert("RGBA")
            clean = Image.new("RGB", rgba.size, "white")
            clean.paste(rgba, mask=rgba.getchannel("A"))
            data = io.BytesIO()
            clean.save(data, format="JPEG", quality=90, subsampling=0)
            return clean.size, data.getvalue()
    except Image.DecompressionBombError as exc:
        raise ValueError("image exceeds decoder size limit") from exc


class PDF:
    """Reserve 1 and 2 for the catalog and page tree, 3 for the typeface."""

    def __init__(self, out):
        self.out = out
        self.offsets = {0: 0}
        self.pages = []
        self.number = 3
        self.out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        self.add("<< /Type /Catalog /Pages 2 0 R >>", ref=1)
        self.add("<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>", ref=3)

    def add(self, body, ref=None):
        if ref is None:
            self.number += 1
            ref = self.number
        self.offsets[ref] = self.out.tell()
        self.out.write(f"{ref} 0 obj\n".encode())
        self.out.write(body.encode("ascii") if isinstance(body, str) else body)
        self.out.write(b"\nendobj\n")
        return ref

    def stream(self, attributes, data):
        head = f"<< {attributes} /Length {len(data)} >>\nstream\n".encode()
        return self.add(head + data + b"\nendstream")

    def page(self, layout, slots, files, dpi, cover):
        pw, ph = layout.paper
        commands = []
        refs = []
        image_height = layout.height - CAPTION
        for slot in slots:
            x, y = slot.x, ph - slot.y - image_height
            if files is None:
                commands.append(
                    f"0.65 G 0.35 w {x * PT:.4f} {y * PT:.4f} {layout.width * PT:.4f} {image_height * PT:.4f} re S"
                )
            else:
                (w, h), data = preview(
                    files[slot.frame - 1], layout.width, image_height, dpi, cover
                )
                ref = self.stream(
                    f"/Type /XObject /Subtype /Image /Width {w} /Height {h} "
                    "/BitsPerComponent 8 /ColorSpace /DeviceRGB /Filter /DCTDecode",
                    data,
                )
                name = f"/F{slot.frame}"
                refs.append(f"{name} {ref} 0 R")
                k = min(layout.width / w, image_height / h)
                dw, dh = (layout.width, image_height) if cover else (w * k, h * k)
                left = x + (layout.width - dw) / 2
                bottom = y + (image_height - dh) / 2
                commands.append(
                    f"q {dw * PT:.4f} 0 0 {dh * PT:.4f} {left * PT:.4f} {bottom * PT:.4f} cm {name} Do Q"
                )
            commands.append(
                f"BT /C 8 Tf {x * PT if files is None else (x + layout.width / 2) * PT - 9.6:.4f} {(y - 37) * PT:.4f} Td ({slot.frame:04d}) Tj ET"
            )
        content = self.stream("", "\n".join(commands).encode("ascii"))
        page = self.add(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {pw * PT:.4f} {ph * PT:.4f}] "
            f"/Resources << /Font << /C 3 0 R >> /XObject << {' '.join(refs)} >> >> "
            f"/Contents {content} 0 R >>"
        )
        self.pages.append(page)

    def finish(self):
        children = " ".join(f"{page} 0 R" for page in self.pages)
        self.add(
            f"<< /Type /Pages /Count {len(self.pages)} /Kids [{children}] >>", ref=2
        )
        start = self.out.tell()
        count = self.number + 1
        self.out.write(f"xref\n0 {count}\n0000000000 65535 f \n".encode())
        for ref in range(1, count):
            self.out.write(f"{self.offsets[ref]:010d} 00000 n \n".encode())
        self.out.write(
            f"trailer\n<< /Size {count} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode()
        )


def write_pdf(
    destination: Path, layout: Layout, count: int, *, files=None, dpi=240, cover=False
):
    if not 1 <= count <= 9999 or (files is not None and len(files) != count):
        raise ValueError("PDF requires 1..9999 frames")
    if layout.height <= CAPTION or layout.width < 80:
        raise ValueError("for PDF use slots at least 8 mm wide and taller than 5.5 mm")
    if not 72 <= dpi <= 600:
        raise ValueError("use 72..600 dpi")
    if files and any(destination.resolve() == Path(f).resolve() for f in files):
        raise ValueError("output must be separate from all inputs")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as out:
            temporary = Path(out.name)
            doc = PDF(out)
            for _, slots in groupby(layout.slots(count), lambda s: s.page):
                doc.page(layout, slots, files, dpi, cover)
            doc.finish()
        os.replace(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
