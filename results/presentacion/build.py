"""Genera el PDF 16:9 y las PNG de una presentación a partir de sus diapositivas HTML.

Estructura de cada carpeta de presentación (p. ej. results/presentacion):
    estilo.css        estilos propios (el tamaño de página y .slide los pone este script)
    slides/*.html     una diapositiva por fichero: <section class="slide ...">...</section>
    figs/             imágenes o SVG que usan las diapositivas (rutas relativas: figs/x.svg)
    meta.txt          opcional: línea 1 = título del documento, línea 2 = pie de página

Se juntan en orden alfabético, se numeran (salvo la primera) y se imprimen a PDF con Chrome o Edge sin
interfaz. Las PNG van a <carpeta>/png/diapo_NN.png.

Uso: .venv/Scripts/python.exe results/presentacion/build.py results/presentacion
"""
from pathlib import Path
import shutil
import subprocess
import sys

import fitz  # PyMuPDF (viene con pymupdf4llm)

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "google-chrome", "chromium", "chrome",
]

BASE_CSS = """
@page { size: 254mm 142.875mm; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; }
.slide { width: 254mm; height: 142.875mm; position: relative; overflow: hidden; break-after: page; }
.slide p { margin: 0; }
img, svg { display: block; }
"""


def find_chrome():
    for c in CHROME_CANDIDATES:
        path = c if Path(c).exists() else shutil.which(c)
        if path:
            return path
    raise FileNotFoundError("No se encuentra Chrome/Edge para imprimir el PDF")


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    d = Path(sys.argv[1]).resolve()
    slides, png = d / "slides", d / "png"
    html, pdf = d / "presentacion.html", d / "presentacion.pdf"
    files = sorted(slides.glob("*.html"))
    if not files:
        raise SystemExit(f"No hay diapositivas en {slides}")
    meta = (d / "meta.txt").read_text(encoding="utf-8").splitlines() if (d / "meta.txt").exists() else []
    title = meta[0] if meta else "Fund KID Pipeline AWS"
    foot = meta[1] if len(meta) > 1 else "Romero, Dapena y García · MIAX 2026"
    css = (d / "estilo.css").read_text(encoding="utf-8") if (d / "estilo.css").exists() else ""
    parts = []
    for i, f in enumerate(files, 1):
        body = f.read_text(encoding="utf-8").replace(" %", "&nbsp;%")   # el % no se separa de su cifra
        footer = "" if i == 1 else f'<div class="foot"><span>{foot}</span><span>{i}</span></div>'
        parts.append(body.replace("</section>", footer + "</section>", 1))
    html.write_text(f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{title}</title>'
                    f"<style>{BASE_CSS}{css}</style></head><body>{''.join(parts)}</body></html>",
                    encoding="utf-8")
    subprocess.run([find_chrome(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--allow-file-access-from-files", "--virtual-time-budget=4000",
                    f"--print-to-pdf={pdf}", html.as_uri()], check=True, capture_output=True, timeout=180)
    doc = fitz.open(pdf)
    png.mkdir(exist_ok=True)
    for old in png.glob("diapo_*.png"):
        old.unlink()
    for i, page in enumerate(doc, 1):
        page.get_pixmap(dpi=110).save(png / f"diapo_{i:02d}.png")
    print(f"{pdf}: {doc.page_count} diapositivas ({len(files)} ficheros)")
    if doc.page_count != len(files):
        raise SystemExit("Alguna diapositiva se desborda: hay más páginas que ficheros")


if __name__ == "__main__":
    main()
