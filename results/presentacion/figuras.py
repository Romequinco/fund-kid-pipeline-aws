"""Figuras del boceto C que no son el mapa: coste de la aplicación, esquema de la base de datos y buscador.

Escala común: 4 unidades por mm, así que 10 pt = 14,1 unidades. Se ejecuta desde mapa.py.
Cifras: docs/MEJORAS.md (costes), docs/DECISIONES.md D-4.3 y D-4.4, src/kid_pipeline/schema.sql.
"""
from html import escape

from mapa import AMBAR, BLANCO, CLARO, FIGS, LINEA, MEDIO, MONO, PANEL, SANS

U = 4                      # unidades por mm
P10 = 10 * 0.3528 * U      # 10 pt en unidades


def t(x, y, s, tam=15, col=CLARO, peso=300, ancla="start", fuente=SANS):
    assert tam >= P10 - 0.05, f"«{s}» por debajo de 10 pt"
    return (f'<text x="{x}" y="{y}" font-family="{fuente}" font-size="{tam}" font-weight="{peso}" fill="{col}" '
            f'text-anchor="{ancla}">{escape(s)}</text>')


def guardar(nombre, ancho_mm, alto_mm, cuerpo):
    w, h = ancho_mm * U, alto_mm * U
    marks = (f'<defs><marker id="pa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="11" markerHeight="11" '
             f'orient="auto" markerUnits="userSpaceOnUse"><path d="M0,1 L10,5 L0,9 z" fill="{AMBAR}"/></marker>'
             f'<marker id="pm" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="11" markerHeight="11" '
             f'orient="auto" markerUnits="userSpaceOnUse"><path d="M0,1 L10,5 L0,9 z" fill="{MEDIO}"/></marker></defs>')
    (FIGS / f"{nombre}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho_mm}mm" height="{alto_mm}mm" viewBox="0 0 {w} {h}">'
        f'{marks}{cuerpo}</svg>', encoding="utf-8")


def coste():
    """Coste al mes de cada forma de servir la aplicación (D-4.3 y MEJORAS, precios de París del 26/11/2026)."""
    x0, fin = 2, 262
    esc = (fin - x0) / 80                      # 80 $ ocupan todo el ancho
    xp = x0 + 14 * esc                         # presupuesto del grupo
    s = []

    def fila(y, rotulo, valor, tramos, destacada=False):
        col_t = BLANCO if destacada else CLARO
        s.append(t(x0, y, rotulo, 15, col_t, 600 if destacada else 300))
        s.append(t(fin, y + 2, valor, 24 if destacada else 21, AMBAR if destacada else BLANCO, 600, "end"))
        xa = x0
        for v, col in tramos:
            w = max(v * esc - 1.5, 3)
            s.append(f'<rect x="{xa:.1f}" y="{y + 10}" width="{w:.1f}" height="22" fill="{col}"/>')
            xa += v * esc
        s.append(f'<line x1="{xp:.1f}" y1="{y + 6}" x2="{xp:.1f}" y2="{y + 36}" stroke="{AMBAR}" stroke-width="1.6" '
                 f'stroke-dasharray="3 3"/>')

    fila(22, "ECS Express, la referencia", "~80 $", [(42, "#7F97A8"), (24, "#5E7A90"), (14, "#435F75")])
    s.append(t(x0, 78, "Fargate 42 · balanceador 24 · 4 IP 14", 14.5, MEDIO))
    fila(118, "EC2 t4g.micro + CloudFront", "~11 $", [(11, "#7F97A8")])
    fila(186, "stlite en S3 + CloudFront", "~0 $", [(0, AMBAR)], destacada=True)
    s.append(t(xp - 4, 250, "presupuesto del grupo: 14 $", 14.5, AMBAR, 400))
    s.append(f'<line x1="{xp:.1f}" y1="226" x2="{xp:.1f}" y2="236" stroke="{AMBAR}" stroke-width="1.6"/>')
    guardar("coste", 66, 64, "".join(s))


def esquema_bd():
    """Del PDF a la vista: la misma huella SHA-256 en S3, en documentos y en kid (schema.sql)."""
    s = []
    h = "b821a729…c7ca"

    def tabla(x, y, w, titulo, filas, borde=LINEA, sub=None):
        alto = 34 + 20 * len(filas) + (4 if sub else 0)
        out = [f'<rect x="{x}" y="{y}" width="{w}" height="{alto}" fill="{PANEL}" stroke="{borde}" '
               f'stroke-width="1.6"/>',
               t(x + 10, y + 23, titulo, 17, BLANCO, 600, fuente=MONO if "/" in titulo else SANS)]
        yy = y + 46
        for txt, col in filas:
            out.append(t(x + 10, yy, txt, 15, col, 300, fuente=MONO))
            yy += 20
        return "".join(out), alto

    a, alto_a = tabla(6, 30, 232, "S3 documentos", [
        ("kid/azvalor/", CLARO), (f"{h}.pdf", AMBAR), ("metadatos: url, fecha", CLARO)])
    s.append(a)
    b, alto_b = tabla(320, 30, 290, "documentos", [
        (f"sha256  {h}", AMBAR), ("gestora_fuente  azvalor", CLARO), ("url_pdf, s3_key", CLARO),
        ("descargado_en", CLARO)])
    s.append(b)
    c, alto_c = tabla(320, 210, 290, "kid", [
        (f"documento_sha256  {h}", AMBAR), ("isin  ES0112609005", CLARO), ("sri 5 · gastos 1,91 …", CLARO),
        ("evidencias (JSONB)", CLARO), ("modelo  kimi-k3.1", CLARO)])
    s.append(c)
    d, alto_d = tabla(662, 210, 246, "vista kid_vigente", [
        ("DISTINCT ON (isin)", CLARO), ("fecha_documento DESC", CLARO), ("/fondos, /buscar…", AMBAR)])
    s.append(d)
    # flechas
    s.append(f'<line x1="238" y1="80" x2="318" y2="80" stroke="{AMBAR}" stroke-width="2" marker-end="url(#pa)"/>')
    s.append(t(278, 70, "la misma", 14.5, AMBAR, 400, "middle"))
    s.append(f'<line x1="465" y1="{30 + alto_b}" x2="465" y2="208" stroke="{AMBAR}" stroke-width="2" '
             f'marker-end="url(#pa)"/>')
    s.append(f'<line x1="610" y1="280" x2="660" y2="280" stroke="{AMBAR}" stroke-width="2" marker-end="url(#pa)"/>')
    # sentencias
    s.append(t(630, 52, "capture:", 14.5, CLARO))
    s.append(t(630, 74, "INSERT … ON CONFLICT", 14.5, CLARO, fuente=MONO))
    s.append(t(630, 94, "(sha256) DO NOTHING", 14.5, AMBAR, fuente=MONO))
    s.append(t(482, 180, "extract: ON CONFLICT (documento_sha256)", 14.5, CLARO, fuente=MONO))
    s.append(t(482, 198, "DO UPDATE", 14.5, AMBAR, fuente=MONO))
    s.append(t(6, 166, "Data API: sin VPC ni driver", 15, CLARO))
    s.append(t(6, 186, "desde Lambda; se pausa a los", 15, CLARO))
    s.append(t(6, 206, "10 minutos sin uso.", 15, CLARO))
    s.append(t(6, 250, "Reprocesar el mismo PDF:", 15, BLANCO, 600))
    s.append(t(6, 272, "misma clave en S3, misma fila", 15, CLARO))
    s.append(t(6, 292, "en documentos y en kid.", 15, CLARO))
    s.append(t(6, 324, "Un KID nuevo del mismo ISIN:", 15, BLANCO, 600))
    s.append(t(6, 346, "otro SHA-256, otra fila;", 15, CLARO))
    s.append(t(6, 366, "el anterior queda de histórico.", 15, CLARO))
    guardar("esquema_bd", 228, 88, f'<g transform="translate(0,-24)">{"".join(s)}</g>')


def buscador():
    """/buscar: la pregunta se convierte en filtros con la misma técnica que la extracción (D-4.4)."""
    s = []

    def caja(x, y, w, h, lineas, borde=LINEA):
        out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{PANEL}" stroke="{borde}" stroke-width="1.6"/>']
        yy = y + 24
        for i, (txt, col, fuente) in enumerate(lineas):
            out.append(t(x + 10, yy, txt, 17 if i == 0 else 15, col, 600 if i == 0 else 300, fuente=fuente))
            yy += 21 if i == 0 else 19
        return "".join(out)

    def fl(x1, y1, x2, y2, col=AMBAR, raya=False):
        m = "pa" if col == AMBAR else "pm"
        r = ' stroke-dasharray="5 4"' if raya else ""
        return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="2"{r} '
                f'marker-end="url(#{m})"/>')

    W, G = 200, 34
    xs = [6 + i * (W + G) for i in range(4)]
    s.append(caja(xs[0], 20, W, 102, [("Pregunta", BLANCO, SANS), ("«renta variable con", AMBAR, SANS),
                                       ("gastos por debajo", AMBAR, SANS), ("del 1,5 %»", AMBAR, SANS)]))
    s.append(t(xs[0], 146, "máx. 200 caracteres, entre", 14.5, CLARO))
    s.append(t(xs[0], 165, "etiquetas: es dato, no orden", 14.5, CLARO))
    s.append(caja(xs[1], 20, W, 102, [("Kimi K3.1", BLANCO, SANS), ("herramienta estricta", CLARO, SANS),
                                       ("esquema Busqueda", AMBAR, MONO), ("+ catálogo de nombres", CLARO, SANS)],
                  borde=AMBAR))
    s.append(caja(xs[2], 20, W, 102, [("Filtros", BLANCO, MONO), ("gestora, SRI, gastos,", CLARO, SANS),
                                       ("periodo, sin entrada,", CLARO, SANS), ("orden", CLARO, SANS)]))
    s.append(caja(xs[3], 20, W, 102, [("sql_filtros", BLANCO, MONO), ("SQL con parámetros;", CLARO, SANS),
                                       ("el orden sale de una", CLARO, SANS), ("lista cerrada", CLARO, SANS)]))
    for i in range(3):
        s.append(fl(xs[i] + W, 70, xs[i + 1] - 2, 70))
    # respaldo por reglas
    s.append(caja(xs[1], 186, W, 64, [("filtros_por_reglas", BLANCO, MONO), ("si Bedrock falla", CLARO, SANS)]))
    s.append(fl(xs[1] + W / 2, 122, xs[1] + W / 2, 184, MEDIO, raya=True))
    s.append(f'<polyline points="{xs[1] + W},218 {xs[2] + W / 2},218 {xs[2] + W / 2},124" fill="none" '
             f'stroke="{MEDIO}" stroke-width="2" stroke-dasharray="5 4" marker-end="url(#pm)"/>')
    s.append(caja(xs[3], 186, W, 64, [("Aurora", BLANCO, SANS), ("kid_vigente", CLARO, MONO)]))
    s.append(fl(xs[3] + W / 2, 122, xs[3] + W / 2, 184))
    s.append(t(xs[3] + W / 2 + 8, 160, "Data API", 14.5, AMBAR, 400))
    guardar("buscador", 228, 64, "".join(s))


def principal():
    coste()
    esquema_bd()
    buscador()
    print("figuras: coste, esquema_bd y buscador")
