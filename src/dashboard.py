"""Cuadro de mando de los KID, en varias páginas. Solo lee de la API (D-4.1).

El mismo código sirve en los dos despliegues (D-4.3):
- En producción, en el navegador del usuario con stlite (Streamlit sobre Pyodide), servido desde S3 y CloudFront
  (`src/index.html`). La URL de la API llega en `api_url.txt`, que escribe Terraform.
- Como alternativa apagada, en un contenedor de ECS Express. La URL llega en la variable de entorno `API_URL`.

Las páginas son funciones de este fichero (`st.navigation`), para seguir subiendo a S3 un solo `.py` (D-4.5).
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

CAMPOS = ("isin", "nombre_producto", "nombre_clase", "gestora", "fecha_documento", "sri",
          "periodo_mantenimiento_anios", "gastos_corrientes_pct", "costes_entrada_pct", "costes_salida_pct")
NUMERICAS = ("sri", "periodo_mantenimiento_anios", "gastos_corrientes_pct", "costes_entrada_pct", "costes_salida_pct")
ETIQUETAS = {"isin": "ISIN", "nombre_producto": "Fondo", "nombre_clase": "Clase", "gestora": "Gestora (KID)",
             "gestora_fuente": "Gestora", "fecha_documento": "Fecha del KID", "sri": "SRI",
             "periodo_mantenimiento_anios": "Periodo (años)", "gastos_corrientes_pct": "Gastos corrientes %",
             "costes_entrada_pct": "Entrada %", "costes_salida_pct": "Salida %", "url_pdf": "KID"}
GESTORAS = {"azvalor": "Azvalor", "bestinver": "Bestinver", "cobas": "Cobas AM"}
EJEMPLOS = ("renta variable con gastos por debajo del 1,5 %", "los fondos de Cobas más baratos",
            "renta fija con riesgo bajo", "internacional con SRI ≤ 5, los más baratos")


def url_api() -> str:
    if os.environ.get("API_URL"):
        return os.environ["API_URL"].rstrip("/")
    fichero = Path("api_url.txt")
    return fichero.read_text(encoding="utf-8").strip().rstrip("/") if fichero.exists() else "http://localhost:8000"


API_URL = url_api()

st.set_page_config(page_title="Fund KID", page_icon="📄", layout="wide")


@st.cache_data(ttl=600, show_spinner="Consultando la API…")
def get(ruta: str, **params) -> list | dict:
    r = requests.get(f"{API_URL}{ruta}", params={k: v for k, v in params.items() if v is not None}, timeout=90)
    r.raise_for_status()
    return r.json()


def pedir(ruta: str, **params):
    """`get` con el aviso de la base de datos dormida: Aurora se pausa sola y tarda unos segundos en despertar."""
    try:
        return get(ruta, **params)
    except requests.HTTPError as e:
        if e.response is not None and e.response.status_code < 500:
            raise
        st.warning("La base de datos se está despertando (se pausa sola cuando no se usa). Recarga en unos segundos.")
    except requests.RequestException:
        st.warning("La base de datos se está despertando (se pausa sola cuando no se usa). Recarga en unos segundos.")
    st.stop()


def tabla(filas: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(filas)
    for col in NUMERICAS:
        if col in df:
            df[col] = pd.to_numeric(df[col], errors="coerce")  # por si la API devuelve decimales como texto
    if "gestora_fuente" in df:
        df["gestora_fuente"] = df["gestora_fuente"].map(lambda g: GESTORAS.get(g, g))
    if "nombre_clase" in df:
        df["nombre_clase"] = df["nombre_clase"].fillna("")
    return df


def texto(valor) -> str:
    """Un valor para mostrar: «—» si falta y los números sin ceros de sobra (5.0 -> 5)."""
    if valor is None or (isinstance(valor, float) and pd.isna(valor)) or valor == "":
        return "—"
    return f"{valor:g}" if isinstance(valor, float) else str(valor)


def mostrar_tabla(df: pd.DataFrame, alto: int | None = None) -> None:
    columnas = [c for c in ("gestora_fuente", "nombre_producto", "nombre_clase", "isin", "sri",
                            "gastos_corrientes_pct", "periodo_mantenimiento_anios", "costes_entrada_pct",
                            "costes_salida_pct", "fecha_documento", "url_pdf") if c in df]
    config = {c: ETIQUETAS[c] for c in columnas}
    config |= {
        "sri": st.column_config.ProgressColumn("SRI", min_value=1, max_value=7, format="%d"),
        "gastos_corrientes_pct": st.column_config.NumberColumn("Gastos corrientes", format="%.2f %%"),
        "costes_entrada_pct": st.column_config.NumberColumn("Entrada", format="%.2f %%"),
        "costes_salida_pct": st.column_config.NumberColumn("Salida", format="%.2f %%"),
        "periodo_mantenimiento_anios": st.column_config.NumberColumn("Periodo", format="%g años"),
        "url_pdf": st.column_config.LinkColumn("KID", display_text="PDF"),
    }
    st.dataframe(df[columnas], hide_index=True, use_container_width=True, column_config=config,
                 **({"height": alto} if alto else {}))


def etiqueta(fila: dict) -> str:
    clase = fila.get("nombre_clase")
    clase = f" · {clase}" if isinstance(clase, str) and clase else ""  # en un DataFrame, la clase vacía es NaN
    return f"{fila.get('nombre_producto') or '?'}{clase} ({fila.get('isin')})"


def todos() -> pd.DataFrame:
    return tabla(pedir("/fondos"))


# --- Páginas ---


def portada() -> None:
    st.title("Datos fundamentales de fondos")
    st.markdown("Los **KID** que publican Bestinver, Azvalor y Cobas AM, leídos con **Amazon Bedrock** y salida "
                "estructurada. Cada dato trae la frase del documento de la que sale.")
    df, calidad = todos(), pedir("/calidad")
    if df.empty:
        st.info("Aún no hay KID cargados.")
        return
    c = st.columns(5)
    c[0].metric("Clases de fondos", len(df))
    c[1].metric("Gestoras", df["gestora_fuente"].nunique())
    c[2].metric("SRI medio", f"{df['sri'].mean():.1f}")
    c[3].metric("Gastos corrientes medios", f"{df['gastos_corrientes_pct'].mean():.2f} %")
    if calidad.get("evidencias"):
        c[4].metric("Evidencias verificadas", f"{calidad['evidencias_verificadas']}/{calidad['evidencias']}")
    izq, der = st.columns(2)
    with izq:
        st.subheader("Clases por indicador de riesgo")
        por_sri = df.pivot_table(index="sri", columns="gestora_fuente", values="isin", aggfunc="count", fill_value=0)
        st.bar_chart(por_sri, x_label="SRI", y_label="Clases")
    with der:
        st.subheader("Gastos corrientes medios por gestora")
        st.bar_chart(df.groupby("gestora_fuente")["gastos_corrientes_pct"].mean(), x_label="Gestora",
                     y_label="% anual", horizontal=True)
    st.subheader("Cómo se obtienen")
    st.markdown(
        "1. **Captura** de las webs de las gestoras (robots.txt, pausas y peticiones condicionales), PDF a **S3**.\n"
        "2. **Extracción** con Kimi K3.1 en Bedrock: herramienta en **modo estricto** con los campos del Anexo A y la "
        "evidencia literal de cada uno, que después se comprueba contra el documento.\n"
        "3. **Aurora PostgreSQL** sin duplicados (el SHA-256 del PDF es la identidad), **API** en Lambda y esta "
        "aplicación, que corre en tu navegador.\n\n"
        "Si cambia un KID, el lote semanal lo detecta y avisa por correo.")


def explorador() -> None:
    st.title("Explorador")
    with st.sidebar:
        st.header("Filtros")
        gestora = st.selectbox("Gestora", [None, *GESTORAS], format_func=lambda g: "Todas" if g is None
                               else GESTORAS[g])
        sri = st.slider("Indicador de riesgo (SRI)", 1, 7, (1, 7))
        gastos = st.slider("Gastos corrientes máximos (%)", 0.0, 2.5, 2.5, 0.05)
        periodo = st.slider("Periodo de mantenimiento (años)", 0, 10, (0, 10))
        sin_entrada = st.checkbox("Sin comisión de entrada")
        busca = st.text_input("Nombre, clase o ISIN")
        orden = st.selectbox("Ordenar por", [None, "gastos", "sri", "periodo", "nombre", "fecha"],
                             format_func=lambda o: {None: "Gestora y nombre", "gastos": "Gastos", "sri": "Riesgo",
                                                    "periodo": "Periodo", "nombre": "Nombre",
                                                    "fecha": "Fecha del KID"}[o])
        desc = st.toggle("De mayor a menor")
    filtros = {"gestora": gestora, "sri_min": sri[0], "sri_max": sri[1],
               "gastos_max": None if gastos >= 2.5 else gastos,
               "periodo_min": periodo[0] or None, "periodo_max": None if periodo[1] >= 10 else periodo[1],
               "sin_costes_entrada": True if sin_entrada else None, "texto": busca.strip() or None,
               "orden": orden, "desc": desc}
    df = tabla(pedir("/fondos", **filtros))
    if df.empty:
        st.info("No hay fondos con esos filtros.")
        return
    c = st.columns(3)
    c[0].metric("Clases", len(df))
    c[1].metric("SRI medio", f"{df['sri'].mean():.1f}")
    c[2].metric("Gastos corrientes medios", f"{df['gastos_corrientes_pct'].mean():.2f} %")
    mostrar_tabla(df)
    st.download_button("Descargar CSV", df.drop(columns=["evidencias"], errors="ignore").to_csv(index=False),
                       "fondos_kid.csv", "text/csv")
    st.subheader("Gastos corrientes frente a riesgo")
    st.scatter_chart(df, x="sri", y="gastos_corrientes_pct", color="gestora_fuente", size=60,
                     x_label="SRI", y_label="Gastos corrientes (%)")


def ficha() -> None:
    st.title("Ficha del fondo")
    df = todos()
    if df.empty:
        st.info("Aún no hay KID cargados.")
        return
    opciones = df.sort_values(["nombre_producto", "nombre_clase"]).to_dict("records")
    isines = [f["isin"] for f in opciones]
    pedido = st.query_params.get("isin")
    indice = isines.index(pedido) if pedido in isines else 0
    elegido = st.selectbox("Clase", opciones, index=indice, format_func=etiqueta)
    st.query_params["isin"] = elegido["isin"]
    datos, ev = pedir(f"/fondos/{elegido['isin']}"), pedir(f"/fondos/{elegido['isin']}/evidencias")
    v = datos["vigente"]
    st.subheader(etiqueta(v))
    st.caption(f"{v.get('gestora') or ''} · KID del {v.get('fecha_documento') or 'fecha no indicada'} · "
               f"extraído con {v.get('modelo')}")
    c = st.columns(5)
    c[0].metric("SRI", v.get("sri") or "—")
    for col, campo, nombre, sufijo in ((c[1], "gastos_corrientes_pct", "Gastos corrientes", " %"),
                                       (c[2], "periodo_mantenimiento_anios", "Periodo recomendado", " años"),
                                       (c[3], "costes_entrada_pct", "Coste de entrada", " %"),
                                       (c[4], "costes_salida_pct", "Coste de salida", " %")):
        valor = v.get(campo)
        col.metric(nombre, "—" if valor is None else f"{float(valor):g}{sufijo}")
    enlaces = st.columns(2)
    if v.get("url_pdf"):
        enlaces[0].link_button("Abrir el KID original (PDF de la gestora)", v["url_pdf"])
    if v.get("url_ficha"):
        enlaces[1].link_button("Ficha en la web de la gestora", v["url_ficha"])

    st.subheader("Cada dato, con su prueba")
    st.caption("La evidencia es la frase literal del KID que el modelo citó antes de dar el valor. ✅ = aparece en el "
               "documento y cuadra con el valor; ⚠️ = no se pudo comprobar.")
    filas = [{"Campo": ETIQUETAS.get(e["campo"], e["campo"]),
              "Valor": texto(e["valor"]),
              "Evidencia en el KID": e["evidencia"] or "(no aparece en el documento)",
              "Verificado": {True: "✅", False: "⚠️", None: "·"}[e["verificado"]]} for e in ev["campos"]]
    st.dataframe(pd.DataFrame(filas), hide_index=True, use_container_width=True,
                 column_config={"Evidencia en el KID": st.column_config.TextColumn(width="large")})
    if datos["historico"]:
        st.subheader("Versiones anteriores del KID")
        hist = tabla(datos["historico"])
        st.dataframe(hist[[c for c in ("fecha_documento", "sri", "gastos_corrientes_pct", "descargado_en", "url_pdf")
                           if c in hist]], hide_index=True,
                     column_config={"url_pdf": st.column_config.LinkColumn("KID", display_text="PDF")})


def comparador() -> None:
    st.title("Comparador")
    df = todos()
    opciones = df.sort_values(["nombre_producto", "nombre_clase"]).to_dict("records")
    elegidos = st.multiselect("Elige de 2 a 4 clases", opciones, max_selections=4, format_func=etiqueta,
                              default=opciones[:2] if len(opciones) >= 2 else None)
    if len(elegidos) < 2:
        st.info("Elige al menos dos clases.")
        return
    r = pedir("/comparar", isin=[e["isin"] for e in elegidos])
    comp = tabla(r["fondos"])
    comp.index = [etiqueta(f) for f in r["fondos"]]
    filas = ["gestora_fuente", "nombre_clase", "isin", "fecha_documento", "sri", "periodo_mantenimiento_anios",
             "gastos_corrientes_pct", "costes_entrada_pct", "costes_salida_pct"]
    vista = comp[[c for c in filas if c in comp]].rename(columns=ETIQUETAS).T.map(texto)
    st.dataframe(vista, use_container_width=True)
    izq, der = st.columns(2)
    with izq:
        st.subheader("Gastos corrientes (%)")
        st.bar_chart(comp["gastos_corrientes_pct"], horizontal=True)
    with der:
        st.subheader("Indicador de riesgo (SRI)")
        st.bar_chart(comp["sri"], horizontal=True)
    for f in r["fondos"]:
        if f.get("url_pdf"):
            st.markdown(f"- [{etiqueta(f)}]({f['url_pdf']}): KID original")


def buscador() -> None:
    st.title("Buscador en lenguaje natural")
    st.markdown("Escribe lo que buscas. Un modelo de Bedrock (Kimi K3.1) convierte la pregunta en filtros con "
                "**salida estructurada en modo estricto**, la misma técnica que la extracción, y la API los aplica.")
    if "pregunta" not in st.session_state:
        st.session_state.pregunta = EJEMPLOS[0]
    cols = st.columns(len(EJEMPLOS))
    for col, ejemplo in zip(cols, EJEMPLOS, strict=True):
        if col.button(ejemplo, use_container_width=True):
            st.session_state.pregunta = ejemplo
    with st.form("buscar"):
        pregunta = st.text_input("Pregunta", key="pregunta", max_chars=200)
        enviado = st.form_submit_button("Buscar", type="primary")
    if not (enviado or pregunta):
        return
    if len(pregunta.strip()) < 3:
        st.info("Escribe una pregunta algo más larga.")
        return
    r = pedir("/buscar", q=pregunta.strip())
    origen = f"Bedrock · {r['modelo']}" if r["interprete"] == "bedrock" else "reglas (respaldo sin modelo)"
    st.success(f"**{r['explicacion'] or 'Interpretación'}**  \nInterpretado con {origen}.")
    with st.expander("Filtros que ha aplicado la API"):
        st.json(r["filtros"])
    if not r["fondos"]:
        st.info("Ningún fondo cumple esos criterios.")
        return
    st.caption(f"{r['total']} clases")
    mostrar_tabla(tabla(r["fondos"]))


def calidad() -> None:
    st.title("Calidad de la extracción")
    q = pedir("/calidad")
    c = st.columns(3)
    c[0].metric("Clases extraídas", q["clases"])
    if q["evidencias"]:
        pct = 100 * q["evidencias_verificadas"] / q["evidencias"]
        c[1].metric(f"Evidencias verificadas ({pct:.1f} %)", f"{q['evidencias_verificadas']}/{q['evidencias']}")
    c[2].metric("KID con todo verificado", f"{q['kid_verificados']}/{q['clases']}")
    st.caption("Modelo en producción: " + (", ".join(q["modelos"]) or "—") + ". Una evidencia está verificada si el "
               "fragmento citado aparece en el texto del KID y contiene el valor extraído (D-2.4).")
    st.subheader("Por campo del Anexo A")
    pc = pd.DataFrame([{"Campo": ETIQUETAS.get(k, k), "Con valor": v["con_valor"], "Verificados": v["verificados"],
                        "Revisados": v["revisados"]} for k, v in q["por_campo"].items()])
    pc["Cobertura"] = pc["Con valor"] / max(q["clases"], 1)
    st.dataframe(pc, hide_index=True, use_container_width=True, column_config={
        "Cobertura": st.column_config.ProgressColumn("Cobertura", min_value=0, max_value=1, format="percent")})
    st.subheader("Por gestora")
    pg = pd.DataFrame([{"Gestora": GESTORAS.get(g, g), "Clases": v["clases"], "KID verificados": v["kid_verificados"],
                        "Evidencias verificadas": f"{v['evidencias_ok']}/{v['evidencias']}"}
                       for g, v in q["por_gestora"].items()])
    st.dataframe(pg, hide_index=True, use_container_width=True)
    st.subheader("Comparación de modelos")
    st.caption("Sobre 17 KID revisados a mano (170 campos) y los 68 KID capturados, 26/11/2026 (D-2.2 y D-2.5).")
    st.dataframe(pd.DataFrame({
        "": ["Exactitud en la referencia", "Evidencias que aparecen y cuadran", "ISIN y clase frente a la web",
             "Modo estricto", "Tiempo medio por KID", "Coste de los 68 KID"],
        "Kimi K3.1": ["170/170", "680/680", "68/68 y 47/47", "Sí", "7,4 s", "~3,5 $"],
        "Nova 2 Lite": ["159/170", "443/670", "58/67 y 38/46", "No (no lo admite)", "4,0 s", "céntimos"],
        "Reglas": ["170/170 (sobreajustadas)", "—", "68/68 y 47/47", "—", "< 0,1 s", "0 $"],
    }), hide_index=True, use_container_width=True)


PAGINAS = [(portada, "Portada", "🏠"), (explorador, "Explorador", "🔎"), (ficha, "Ficha del fondo", "📄"),
           (comparador, "Comparador", "⚖️"), (buscador, "Buscador", "💬"), (calidad, "Calidad", "✅")]

st.navigation([st.Page(f, title=t, icon=i, url_path=f.__name__, default=f is portada) for f, t, i in PAGINAS]).run()
