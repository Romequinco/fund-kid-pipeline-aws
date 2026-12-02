"""Mapa de la arquitectura del boceto C y todas sus variantes (figs/mapa_*.svg).

Un único dibujo en coordenadas 1000 x 440. Cada elemento lleva las etapas a las que pertenece; cada variante decide
qué se resalta (ámbar), qué se ve normal y qué se atenúa, y qué trozo se recorta. El texto va dentro del SVG con su
fuente (un SVG en <img> no hereda el CSS de la página). Al generar, comprueba el tamaño de letra en el PDF:
>= 10 pt en lo visible y >= 8 pt en lo atenuado.

Uso: .venv/Scripts/python.exe results/presentacion/mapa.py
"""
from html import escape
from pathlib import Path

FIGS = Path(__file__).resolve().parent / "figs"

FONDO, AMBAR = "#10273A", "#F5B301"
BLANCO, CLARO, MEDIO, LINEA = "#F4F7FA", "#C5D3DD", "#9FB3C2", "#6F889B"
T_LIN, T_TXT, T_ZONA = "#2B465B", "#587389", "#223D52"
PANEL = "#15324A"          # relleno de las cajas vivas: algo más claro que el fondo
# un color por gestora, el mismo en todas las diapositivas
GESTORA = {"bestinver": "#8EC1E6", "cobas": "#F08A6B", "azvalor": "#7FD1AE"}

T, S = 18, 15.5           # título de caja y texto normal, en unidades del mapa
SANS = "Bahnschrift, 'Segoe UI', sans-serif"
MONO = "Consolas, monospace"
PT_MM = 0.3528


# ------------------------------------------------------------------ modelo
# Cada elemento: (tipo, etapas, datos). Etapas: cap (captura), ext (extracción), app (API y aplicación),
# gh (GitHub y despliegue), eje (camino de los datos en la portada).
EL = []


def zona(x, y, w, h, rotulo, etapas, trazo="solido"):
    EL.append(("zona", set(etapas), dict(x=x, y=y, w=w, h=h, rotulo=rotulo, trazo=trazo)))


def caja(x, y, w, h, lineas, etapas, clave=None):
    EL.append(("caja", set(etapas), dict(x=x, y=y, w=w, h=h, lineas=lineas, clave=clave)))


def puerta(x, y, w, h, rotulo, etapas):
    EL.append(("puerta", set(etapas), dict(x=x, y=y, w=w, h=h, rotulo=rotulo)))


def flecha(puntos, etapas, tipo="dato", rotulos=()):
    EL.append(("flecha", set(etapas), dict(puntos=puntos, tipo=tipo, rotulos=rotulos)))


def barra(x, y, w, etapas, color):
    EL.append(("barra", set(etapas), dict(x=x, y=y, w=w, color=color)))


def texto(x, y, t, etapas, ancla="start", peso=300, color="claro", tam=S, fuente=SANS):
    EL.append(("texto", set(etapas), dict(x=x, y=y, t=t, ancla=ancla, peso=peso, color=color, tam=tam,
                                          fuente=fuente)))


# --- Webs de las gestoras (arriba a la izquierda)
zona(0, 0, 182, 150, "Webs de las gestoras", {"cap", "eje"}, trazo="raya")
for i, (web, n, g) in enumerate([("bestinver.es", 41, "bestinver"), ("cobasam.com", 22, "cobas"),
                                 ("azvalor.com", 5, "azvalor")]):
    y = 56 + 36 * i
    texto(12, y, web, {"cap", "eje"})
    texto(170, y, str(n), {"cap", "eje"}, ancla="end", peso=600, color="blanco")
    barra(12, y + 6, 158 * n / 41, {"cap", "eje"}, GESTORA[g])

# --- GitHub Actions (abajo a la izquierda)
zona(0, 178, 182, 262, "GitHub Actions", {"gh", "cap", "eje"})
caja(12, 212, 158, 76, [("t", "lote"), ("s", "lunes, 6:00 UTC"), ("s", "capture · extract")],
     {"cap", "gh", "eje", "lote"})
caja(12, 298, 158, 72, [("t", "deploy"), ("s", "en cada push a main"), ("s", "terraform apply")], {"gh"})
caja(12, 380, 158, 50, [("t", "ci.yml"), ("s", "134 tests · ruff")], {"gh"})
flecha([(150, 150), (150, 212)], {"cap", "eje"}, rotulos=[(142, 172, "PDF", "end")])

# --- AWS
zona(232, 0, 578, 440, "AWS eu-west-3 · todo en Terraform", {"cap", "ext", "app", "gh", "eje"})
zona(244, 176, 134, 186, "bootstrap", {"gh"}, trazo="punto")
caja(252, 208, 118, 64, [("t", "rol OIDC"), ("s", "de GitHub")], {"gh", "cap", "eje"})
caja(252, 286, 118, 64, [("t", "S3 tfstate"), ("s", "estado remoto")], {"gh"})
flecha([(170, 250), (252, 250)], {"cap", "gh", "eje"}, tipo="control",
       rotulos=[(211, 238, "token", "middle")])
flecha([(170, 334), (211, 334), (211, 262), (252, 262)], {"gh"}, tipo="control")

caja(392, 38, 184, 98, [("t", "S3 documentos"), ("m", "kid/<gestora>/"), ("m", "<sha256>.pdf"),
                        ("m", "manifest/*.jsonl")], {"cap", "ext", "eje"})
flecha([(370, 224), (385, 224), (385, 96), (392, 96)], {"cap", "eje"},
       rotulos=[(376, 128, "PDF +", "end"), (376, 146, "manifiesto", "end")])
caja(392, 184, 168, 80, [("t", "Bedrock"), ("s", "Kimi K3.1"), ("s", "herramienta estricta")],
     {"ext", "eje"})
flecha([(484, 136), (484, 184)], {"ext", "eje"}, rotulos=[(493, 165, "Markdown, 3 págs.", "start")])
caja(392, 314, 184, 116, [("t", "Aurora PostgreSQL"), ("s", "Serverless v2"), ("m", "documentos"),
                          ("m", "kid"), ("m", "kid_vigente")], {"ext", "app", "eje"})
flecha([(484, 264), (484, 314)], {"ext", "eje"}, rotulos=[(493, 285, "10 campos +", "start"),
                                                          (493, 302, "10 evidencias", "start")])

# columna derecha de AWS: aviso, API y web
caja(632, 38, 150, 64, [("t", "SNS"), ("s", "fund-kid-cambios")], {"gh"})
flecha([(576, 70), (632, 70)], {"gh"}, tipo="control", rotulos=[(604, 62, "aviso", "middle")])
caja(632, 176, 110, 66, [("t", "Lambda"), ("s", "FastAPI")], {"app", "eje"})
puerta(742, 192, 122, 34, "Function URL", {"app", "eje"})
texto(800, 262, "JSON", {"app", "eje"}, ancla="end", peso=400, color="ambar")
flecha([(632, 205), (560, 205)], {"app"}, tipo="control", rotulos=[(596, 197, "/buscar", "middle")])
flecha([(576, 352), (604, 352), (604, 230), (632, 230)], {"app", "eje"},
       rotulos=[(611, 286, "Data", "start"), (611, 303, "API", "start")])
caja(632, 316, 110, 114, [("t", "S3 web"), ("s", "index.html"), ("s", "dashboard.py"), ("s", "api_url.txt")],
     {"app"})
puerta(742, 336, 122, 34, "CloudFront", {"app"})
texto(800, 394, "la app", {"app"}, ancla="end", peso=400, color="ambar")

# --- Usuario
zona(878, 0, 122, 440, "Usuario", {"app", "gh", "eje"}, trazo="raya")
caja(888, 38, 104, 64, [("t", "correo"), ("s", "del grupo")], {"gh"})
flecha([(782, 70), (888, 70)], {"gh"}, tipo="control")
caja(888, 160, 104, 270, [("t", "Navegador"), ("s", "Pyodide"), ("s", "+ stlite"), ("s", "6 páginas")],
     {"app", "eje"})
flecha([(864, 209), (888, 209)], {"app", "eje"})
flecha([(864, 353), (888, 353)], {"app"})


# ------------------------------------------------------------------ dibujo
class Variante:
    """modo: 'normal' (todo visible), 'foco' (etapas resaltadas, resto atenuado), 'eje' (portada),
    'silueta' (sin texto, todo atenuado)."""

    def __init__(self, nombre, ancho_mm, modo="normal", foco=(), caja_vista=(0, 0, 1000, 440), extra=""):
        self.nombre, self.ancho_mm, self.modo, self.foco = nombre, ancho_mm, modo, set(foco)
        self.vb, self.extra = caja_vista, extra
        self.mm = ancho_mm / caja_vista[2]          # mm por unidad
        self.avisos = []

    def estado(self, etapas):
        if self.modo == "normal":
            return "n"
        if self.modo == "silueta":
            return "t"
        return "f" if etapas & self.foco else "t"

    def comprobar(self, tam, est, t):
        pt = tam * self.mm / PT_MM
        minimo = 8 if est == "t" else 10
        if pt < minimo - 0.05 and self.modo != "silueta":
            self.avisos.append(f"{self.nombre}: «{t}» a {pt:.1f} pt (mínimo {minimo})")


def _t(v, x, y, t, tam, color, peso=300, ancla="start", fuente=SANS, est="n"):
    if v.modo == "silueta":
        return ""
    v.comprobar(tam, est, t)
    return (f'<text x="{x}" y="{y}" font-family="{fuente}" font-size="{tam}" font-weight="{peso}" '
            f'fill="{color}" text-anchor="{ancla}">{escape(t)}</text>')


def dibujar(v):
    out = []
    eje_portada = v.modo == "eje"
    for tipo, etapas, d in EL:
        est = v.estado(etapas)
        if eje_portada:
            est = "f" if "eje" in etapas else "t"
        out.append(globals()[f"_{tipo}"](v, est, d, eje_portada))
    return "\n".join(out)


def _zona(v, est, d, portada):
    color = {"n": LINEA, "f": MEDIO, "t": T_ZONA}[est]
    raya = {"solido": "", "raya": ' stroke-dasharray="7 5"', "punto": ' stroke-dasharray="2 4"'}[d["trazo"]]
    s = (f'<rect x="{d["x"]}" y="{d["y"]}" width="{d["w"]}" height="{d["h"]}" fill="none" stroke="{color}" '
         f'stroke-width="1.2"{raya}/>')
    tcol = {"n": MEDIO, "f": MEDIO, "t": T_TXT}[est]
    return s + _t(v, d["x"] + 10, d["y"] + 22, d["rotulo"], S, tcol, 600, est=("t" if portada else est))


def _caja(v, est, d, portada):
    borde = {"n": LINEA, "f": AMBAR, "t": T_LIN}[est]
    relleno = FONDO if est == "t" else PANEL
    s = [f'<rect x="{d["x"]}" y="{d["y"]}" width="{d["w"]}" height="{d["h"]}" fill="{relleno}" '
         f'stroke="{borde}" stroke-width="{2 if est == "f" else 1.3}"/>']
    y = d["y"] + 24
    for k, t in d["lineas"]:
        if v.modo == "foco" and est == "t" and k != "t":
            continue                          # en un recorte, lo atenuado solo conserva el título
        if k == "t":
            col = {"n": BLANCO, "f": BLANCO, "t": T_TXT}[est]
            s.append(_t(v, d["x"] + 10, y, t, T, col, 600, est=est))
            y += 20
        else:
            e2 = "t" if portada else est
            col = {"n": CLARO, "f": (AMBAR if k == "m" else CLARO), "t": T_TXT}[e2]
            s.append(_t(v, d["x"] + 10, y, t, S, col, 300, fuente=MONO if k == "m" else SANS, est=e2))
            y += 18.5
    return "".join(s)


def _puerta(v, est, d, portada):
    borde = {"n": MEDIO, "f": AMBAR, "t": T_LIN}[est]
    col = {"n": BLANCO, "f": BLANCO, "t": T_TXT}[est]
    return (f'<rect x="{d["x"]}" y="{d["y"]}" width="{d["w"]}" height="{d["h"]}" fill="{FONDO}" stroke="{borde}" '
            f'stroke-width="2.2"/>'
            + _t(v, d["x"] + d["w"] / 2, d["y"] + 23, d["rotulo"], S, col, 600, "middle",
                 est=("t" if portada else est)))


def _flecha(v, est, d, portada):
    dato = d["tipo"] == "dato"
    if est == "n":
        col = AMBAR if dato else MEDIO
    else:
        col = AMBAR if est == "f" else T_LIN
    pts = " ".join(f"{x},{y}" for x, y in d["puntos"])
    raya = "" if dato else ' stroke-dasharray="5 4"'
    s = [f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{2.2 if dato else 1.6}"{raya} '
         f'marker-end="url(#p{col[1:]})"/>']
    for x, y, t, ancla in d["rotulos"]:
        if v.modo == "foco" and est == "t":
            break
        e2 = "t" if portada else est
        tcol = {"n": (AMBAR if dato else CLARO), "f": AMBAR, "t": T_TXT}[e2]
        s.append(_t(v, x, y, t, S, tcol, 400 if e2 != "t" else 300, ancla, est=e2))
    return "".join(s)


def _barra(v, est, d, portada):
    col = T_LIN if est == "t" else d["color"]
    return f'<rect x="{d["x"]}" y="{d["y"]}" width="{d["w"]:.1f}" height="6" fill="{col}"/>'


def _texto(v, est, d, portada):
    if v.modo == "foco" and est == "t":
        return ""
    e2 = "t" if portada else est
    if e2 == "t":
        col = T_TXT
    else:
        col = {"blanco": BLANCO, "claro": CLARO, "ambar": AMBAR}[d["color"]]
    return _t(v, d["x"], d["y"], d["t"], d["tam"], col, d["peso"], d["ancla"], d["fuente"], est=e2)


def marcadores(v, puntos, r=13, tam=17):
    """Círculos numerados en ámbar sobre el mapa: (n, x, y)."""
    s = []
    for n, x, y in puntos:
        v.comprobar(tam, "f", str(n))
        s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{AMBAR}" stroke="{FONDO}" stroke-width="2.5"/>'
                 f'<text x="{x}" y="{y + tam * 0.36:.1f}" font-family="{SANS}" font-size="{tam}" font-weight="700" '
                 f'fill="{FONDO}" text-anchor="middle">{n}</text>')
    return "".join(s)


def svg(v, extra=""):
    x, y, w, h = v.vb
    alto = v.ancho_mm * h / w
    flechas = [AMBAR, MEDIO, T_LIN]
    marks = "".join(
        f'<marker id="p{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse" markerUnits="userSpaceOnUse"><path d="M0,1 L10,5 L0,9 z" fill="{c}"/></marker>'
        for c in flechas)
    # markerUnits=userSpaceOnUse con 7 unidades queda pequeño: se escala a 11
    marks = marks.replace('markerWidth="7" markerHeight="7"', 'markerWidth="11" markerHeight="11"')
    cuerpo = dibujar(v)
    if v.modo == "silueta":                   # sin texto, la silueta necesita algo más de contraste
        cuerpo = cuerpo.replace(T_LIN, "#3F5C72").replace(T_ZONA, "#355169")
    if v.modo == "foco":                      # marco fino: es una ventana sobre el mapa
        cuerpo += (f'<rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" fill="none" stroke="{T_ZONA}" '
                   f'stroke-width="2"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{v.ancho_mm}mm" height="{alto:.2f}mm" '
            f'viewBox="{x} {y} {w} {h}"><defs>{marks}</defs>{cuerpo}{v.extra}{extra}</svg>')


def guardar(v, extra=""):
    FIGS.mkdir(exist_ok=True)
    (FIGS / f"mapa_{v.nombre}.svg").write_text(svg(v, extra), encoding="utf-8")
    for a in v.avisos:
        print("AVISO", a)


def localizador(nombre, marco, ancho_mm=46):
    """El mapa entero en silueta, con el trozo de la diapositiva marcado en ámbar."""
    v = Variante(f"loc_{nombre}", ancho_mm, "silueta")
    x, y, w, h = marco
    guardar(v, f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{AMBAR}" stroke-width="7"/>')


def principal():
    guardar(Variante("completo", 228))
    # recortes por etapa: (x, y, ancho, alto) en unidades del mapa. Cada recorte va a la diapositiva en el lado
    # en el que está en el mapa (captura a la izquierda, aplicación a la derecha).
    cap = (-6, -6, 600, 300)
    guardar(Variante("captura", 140, "foco", {"cap"}, cap))
    ext = (384, 30, 244, 406)
    guardar(Variante("extraccion", 62.5, "foco", {"ext"}, ext))
    app = (388, 150, 618, 290)
    guardar(Variante("app", 150, "foco", {"app"}, app))
    gh = (-6, 168, 386, 278)
    guardar(Variante("github", 92, "foco", {"gh"}, gh))
    demo = Variante("demo", 162, "foco", {"app"}, app)
    guardar(demo, marcadores(demo, [(1, 924, 353), (2, 803, 176), (3, 576, 316), (4, 596, 172)]))
    cierre = Variante("cierre", 124, "silueta")
    guardar(cierre, marcadores(cierre, [(1, 91, 75), (2, 476, 224), (3, 308, 240), (4, 803, 353), (5, 560, 372)],
                               r=26, tam=34))
    print("mapa: variantes generadas en", FIGS)


if __name__ == "__main__":
    principal()
    import figuras
    figuras.principal()
