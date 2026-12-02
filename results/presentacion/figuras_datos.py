"""Figuras SVG del boceto A que salen de los datos del repositorio (no versionados: data/).

- figs/portada.svg: los 68 KID como 68 documentos, colocados por el SRI que extrajo Kimi K3.1.
- figs/precision.svg: los 170 campos de la referencia (17 KID x 10 campos) para Kimi, reglas y Nova.
- figs/capturas.svg: las tres capturas del 19/11/2026, KID a KID.

Unidades: mm (el viewBox coincide con el tamaño impreso), así font-size 3,6 = 10,2 pt.
Uso, desde la raíz del repo: .venv/Scripts/python.exe results/presentacion/figuras_datos.py
"""
import glob
import json
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
FIGS = Path(__file__).resolve().parent / "figs"
KIMI = RAIZ / "data/extraccion/global.moonshotai.kimi-k3.1.jsonl"
NOVA = RAIZ / "data/extraccion/eu.amazon.nova-2-lite-v1_0.jsonl"

FONDO, TEXTO, GRIS, CLARO, LINEA, AMBAR = "#10273A", "#EAF0F4", "#9FB3C2", "#C5D3DD", "#3A566B", "#F5B301"
COLOR = {"bestinver": "#8EC1E6", "cobas": "#F08A6B", "azvalor": "#7FD1AE"}
NOMBRE = {"bestinver": "Bestinver", "cobas": "Cobas", "azvalor": "Azvalor"}
CORAL = "#FF6B7A"   # errores; distinto del color de Cobas
FONT = "font-family:Bahnschrift,'Segoe UI',sans-serif;font-weight:300"


def jsonl(p):
    return [json.loads(linea) for linea in open(p, encoding="utf-8")]


def manifiestos():
    return [(Path(f).stem, jsonl(f)) for f in sorted(glob.glob(str(RAIZ / "data/manifest/*.jsonl")))]


def svg(w, h, cuerpo):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}mm" height="{h}mm" '
            f'style="{FONT}">{cuerpo}</svg>')


def t(x, y, s, size=3.6, fill=TEXTO, anchor="start", weight=300, extra=""):
    return (f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}" {extra}>{s}</text>')


def doc(x, y, w, h, color):
    """Un PDF pequeño: rectángulo con la esquina doblada."""
    c = w * 0.32
    return (f'<path d="M{x:.2f},{y:.2f} h{w - c:.2f} l{c:.2f},{c:.2f} v{h - c:.2f} h{-w:.2f} z" fill="{color}"/>'
            f'<path d="M{x + w - c:.2f},{y:.2f} v{c:.2f} h{c:.2f}" fill="none" stroke="{FONDO}" stroke-width="0.35"/>')


def portada():
    gest = {}
    for _, filas in manifiestos():
        for d in filas:
            gest[d["sha256"]] = d["gestora"]
    por_sri = defaultdict(list)
    for r in jsonl(KIMI):
        por_sri[r["sri"]].append(gest[r["sha256"]])
    orden = ["bestinver", "cobas", "azvalor"]
    W, H = 228, 66
    colw, gap, pw, ph, dx, dy, por_fila = 30.0, 3.0, 4.3, 5.6, 5.1, 6.9, 6
    base = 49.0
    out = []
    # leyenda directa
    lx = 5 * (colw + gap)  # leyenda en el hueco de SRI 6 y 7
    for k, g in enumerate(orden):
        n = sum(1 for v in gest.values() if v == g)
        y = 14 + k * 7.5
        out.append(doc(lx, y - 4.2, 3.4, 4.4, COLOR[g]))
        out.append(t(lx + 5.2, y, f'{NOMBRE[g]} <tspan fill="{TEXTO}" font-weight="600">{n}</tspan>', 4.4, COLOR[g]))
    for s in range(1, 8):
        x0 = (s - 1) * (colw + gap)
        kids = sorted(por_sri.get(s, []), key=orden.index)
        for i, g in enumerate(kids):
            fila, col = divmod(i, por_fila)
            out.append(doc(x0 + col * dx, base - ph - fila * dy, pw, ph, COLOR[g]))
        filas = (len(kids) + por_fila - 1) // por_fila
        if kids:
            out.append(t(x0, base - ph - filas * dy - 1.6, str(len(kids)), 4.2, TEXTO, weight=600))
        else:
            out.append(t(x0, base - 2, "ninguno", 3.6, GRIS))
        out.append(f'<line x1="{x0}" y1="{base + 1.6}" x2="{x0 + colw - 1}" y2="{base + 1.6}" '
                   f'stroke="{GRIS}" stroke-width="0.3"/>')
        out.append(t(x0, base + 8.6, str(s), 6.4, TEXTO, weight=600))
    pie = "indicador resumido de riesgo (SRI, de 1 a 7) que Kimi K3.1 leyó en cada KID"
    out.append(t(0, base + 15.4, pie, 3.8, GRIS))
    (FIGS / "portada.svg").write_text(svg(W, H, "".join(out)), encoding="utf-8")


def precision():
    ref = json.load(open(RAIZ / "data/referencia.json", encoding="utf-8"))["documentos"]
    campos = list(ref[0]["campos"])
    nova = {d["sha256"]: d for d in jsonl(NOVA)}
    # fallos de Nova (D-2.2): el KID sin datos y el SRI de Consumo Global; el resto acierta
    fallos = {}
    for i, d in enumerate(ref):
        n = nova.get(d["sha256"], {})
        if all(n.get(c) is None for c in campos if c != "nombre_clase"):
            fallos[i] = ("vacio", campos)
        elif n.get("sri") != d["campos"]["sri"]["valor"]:
            fallos[i] = ("sri", ["sri"])
    W, H = 172, 92
    p, c = 3.65, 3.05
    top = 13.0
    X0 = {"kimi": 6, "reglas": 53, "nova": 100}
    grids = [("Kimi K3.1", X0["kimi"], AMBAR, "170/170"), ("Reglas", X0["reglas"], "#4F6B80", "170/170"),
             ("Nova 2 Lite", X0["nova"], "#8EA4B4", "159/170")]
    out = []
    for nombre, x0, color, cifra in grids:
        out.append(t(x0, 6.0, nombre, 4.6, TEXTO, weight=600))
        for i in range(len(ref)):
            for j, campo in enumerate(campos):
                x, y = x0 + j * p, top + i * p
                malo = nombre.startswith("Nova") and i in fallos and campo in fallos[i][1]
                if malo:
                    out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{c}" height="{c}" fill="none" '
                               f'stroke="{CORAL}" stroke-width="0.45"/>')
                else:
                    out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{c}" height="{c}" fill="{color}"/>')
        ybot = top + len(ref) * p
        out.append(t(x0, ybot + 8.6, cifra, 7.0, AMBAR if nombre.startswith("Kimi") else CLARO, weight=600))
    out.append(t(X0["reglas"], ybot + 13.6, "escritas sobre estos KID", 3.6, GRIS))
    out.append(t(X0["kimi"], ybot + 13.6, "con modo estricto", 3.6, GRIS))
    out.append(t(X0["nova"], ybot + 13.6, "sin modo estricto", 3.6, GRIS))
    # anotaciones de los fallos de Nova
    ax = X0["nova"] + 10 * p + 2.5
    for i, (tipo, _cs) in fallos.items():
        d = ref[i]
        y = top + i * p + c / 2
        if tipo == "vacio":
            out.append(f'<line x1="{X0["nova"] + 10 * p - 0.4}" y1="{y}" x2="{ax + 1}" y2="{y}" '
                       f'stroke="{CORAL}" stroke-width="0.35"/>')
            out.append(t(ax + 2, y + 1.2, f"{d['fondo'].replace('Bestinver ', '')}", 3.6, CORAL))
            out.append(t(ax + 2, y + 5.6, f"{d['clase'].replace('Clase', 'clase')}: sin datos", 3.6, CORAL))
        else:
            j = campos.index("sri")
            xs = X0["nova"] + j * p + c / 2
            out.append(f'<polyline points="{xs},{y + c / 2} {xs},{y + 6.2} {ax + 1},{y + 6.2}" fill="none" '
                       f'stroke="{CORAL}" stroke-width="0.35"/>')
            out.append(t(ax + 2, y + 7.4, f"{d['fondo'].replace('Bestinver ', '')}:", 3.6, CORAL))
            out.append(t(ax + 2, y + 11.8, "SRI 7 en lugar de 5", 3.6, CORAL))
    # ejes: qué es una fila y qué es una columna
    out.append(t(X0["kimi"], 10.6, "10 campos del Anexo A →", 3.6, GRIS))
    out.append(f'<text font-size="3.6" fill="{GRIS}" transform="translate(1.2,{top}) rotate(90)">'
               '17 KID revisados a mano →</text>')
    (FIGS / "precision.svg").write_text(svg(W, H, "".join(out)), encoding="utf-8")


def capturas():
    (e1, c1), (e2, c2), (e3, c3) = manifiestos()
    orden = {"bestinver": 0, "azvalor": 1, "cobas": 2}
    prim = {d["sha256"] for d in c1}
    kids = sorted(c2, key=lambda d: (orden[d["gestora"]], d["sha256"] not in prim, d["fondo"], d.get("clase") or ""))
    W, H = 228, 50
    p, c, x0 = 3.0, 2.45, 24.0
    filas = [
        ("19:07", lambda d: ("lleno", "#5E7A8F") if d["sha256"] in prim else ("vacio", LINEA),
         "49 descargados"),
        ("20:42", lambda d: ("lleno", "#5E7A8F") if d["sha256"] in prim else ("lleno", AMBAR),
         "19 nuevos: las clases de Bestinver"),
        ("20:53", lambda d: ("borde", CLARO), "68 respuestas 304: ninguno se baja"),
    ]
    out = []
    for k, (hora, estilo, texto) in enumerate(filas):
        y = 2 + k * 11.5
        out.append(t(0, y + 2.3, f"{k + 1}.ª captura", 3.6, TEXTO, weight=600))
        out.append(t(0, y + 6.4, hora + " UTC", 3.6, GRIS))
        for i, d in enumerate(kids):
            tipo, col = estilo(d)
            x = x0 + i * p
            if tipo == "lleno":
                out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{c}" height="{c * 1.3:.2f}" fill="{col}"/>')
            elif tipo == "borde":
                out.append(f'<rect x="{x + .2:.2f}" y="{y + .2:.2f}" width="{c - .4}" height="{c * 1.3 - .4:.2f}" '
                           f'fill="none" stroke="{col}" stroke-width="0.35"/>')
            else:
                out.append(f'<rect x="{x + .2:.2f}" y="{y + .2:.2f}" width="{c - .4}" height="{c * 1.3 - .4:.2f}" '
                           f'fill="none" stroke="{col}" stroke-width="0.3" stroke-dasharray="0.6 0.6"/>')
        out.append(t(x0, y + 7.3, texto, 3.6, AMBAR if k == 1 else (CLARO if k == 2 else GRIS)))
    # gestoras debajo
    y = 2 + 3 * 11.5 - 1.5
    i = 0
    for g in ["bestinver", "azvalor", "cobas"]:
        n = sum(1 for d in kids if d["gestora"] == g)
        xa, xb = x0 + i * p, x0 + (i + n) * p - (p - c)
        out.append(f'<rect x="{xa}" y="{y}" width="{xb - xa:.2f}" height="1.1" fill="{COLOR[g]}"/>')
        out.append(t((xa + xb) / 2, y + 5.6, f"{NOMBRE[g]} {n}", 3.8, COLOR[g], "middle", 400))
        i += n
    (FIGS / "capturas.svg").write_text(svg(W, H, "".join(out)), encoding="utf-8")


if __name__ == "__main__":
    FIGS.mkdir(exist_ok=True)
    portada()
    precision()
    capturas()
    print("figs: portada.svg, precision.svg, capturas.svg")
