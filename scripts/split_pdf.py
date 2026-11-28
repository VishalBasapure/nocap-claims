    # scripts/split_pdf.py
import sys
from pathlib import Path
from pypdf import PdfReader, PdfWriter

src, n = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 20
out = src.parent / "chunks"
out.mkdir(exist_ok=True)
r = PdfReader(src)
for i in range(0, len(r.pages), n):
    w = PdfWriter()
    for p in r.pages[i:i + n]:
        w.add_page(p)
    w.write(out / f"{src.stem}_part{i // n + 1:03}.pdf")
print(f"{len(r.pages)} pages -> {out}")