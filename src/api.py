"""API HTTP sobre los KID: FastAPI en Lambda con Function URL (Mangum traduce el evento de Lambda a ASGI).

Solo lectura. Es, con la aplicación, la única puerta a los datos (regla 5 del enunciado).
Los filtros de `/fondos` y los del buscador en lenguaje natural son el mismo objeto, `buscador.Filtros` (D-4.4).
"""

from __future__ import annotations

import json
import logging
from functools import cache, lru_cache
from typing import Annotated

import boto3
from fastapi import FastAPI, HTTPException, Query, Response
from mangum import Mangum

from kid_pipeline import Config
from kid_pipeline.buscador import (
    MAX_PREGUNTA,
    Busqueda,
    Filtros,
    Gestora,
    Orden,
    filtros_por_reglas,
    interpretar,
    sql_filtros,
)
from kid_pipeline.db import BaseDatos
from kid_pipeline.schema import CAMPOS

log = logging.getLogger("api")

DESCRIPCION = """
Datos extraídos de los KID (Documentos de Datos Fundamentales) de fondos de Bestinver, Azvalor y Cobas AM, con
Amazon Bedrock y salida estructurada. Cada campo lleva la evidencia literal del KID de la que sale.

- `/fondos`: el KID vigente de cada clase, con filtros, orden y paginación (total en la cabecera `X-Total-Count`).
- `/fondos/{isin}` y `/fondos/{isin}/evidencias`: una clase, su histórico y la prueba de cada dato.
- `/comparar?isin=…&isin=…`: de 2 a 4 clases lado a lado.
- `/buscar?q=…`: buscador en lenguaje natural («renta variable con SRI ≤ 4 y gastos < 1 %»).
- `/resumen` y `/calidad`: cifras por gestora y verificación de las evidencias.
"""

app = FastAPI(title="Fund KID API", version="0.2.0", description=DESCRIPCION)


@cache
def config() -> Config:
    return Config.desde_entorno()


@cache
def db() -> BaseDatos:
    cfg = config()
    return BaseDatos(boto3.client("rds-data", region_name=cfg.region), cfg.db_cluster_arn, cfg.db_secret_arn,
                     cfg.db_name)


@cache
def bedrock():
    from botocore.config import Config as BotoConfig

    # La primera llamada con un esquema estricto nuevo lo compila (unos segundos); la Lambda tiene 120 s
    return boto3.client("bedrock-runtime", region_name=config().region,
                        config=BotoConfig(read_timeout=90, retries={"max_attempts": 2, "mode": "standard"}))


NUMERICOS = {"gastos_corrientes_pct", "costes_entrada_pct", "costes_salida_pct", "periodo_mantenimiento_anios",
             "sri_medio", "gastos_corrientes_medios"}


def legibles(filas: list[dict]) -> list[dict]:
    """La Data API devuelve JSONB y NUMERIC como texto: `evidencias` sale como objeto y los decimales como número."""
    for f in filas:
        if isinstance(f.get("evidencias"), str):
            f["evidencias"] = json.loads(f["evidencias"])
        for c in NUMERICOS & f.keys():
            if isinstance(f[c], str):
                f[c] = round(float(f[c]), 4)
    return filas


def consultar_fondos(f: Filtros) -> list[dict]:
    where, valores = sql_filtros(f)
    return legibles(db().consultar("SELECT * FROM kid_vigente" + where, **valores))


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/fondos")
def fondos(
    response: Response,
    gestora: Gestora | None = None,
    sri_min: int = Query(1, ge=1, le=7),
    sri_max: int = Query(7, ge=1, le=7),
    gastos_max: float | None = Query(None, ge=0, description="Gastos corrientes máximos, en % anual",
                                     examples=[1.0]),
    periodo_min: float | None = Query(None, ge=0, description="Periodo de mantenimiento mínimo, en años"),
    periodo_max: float | None = Query(None, ge=0, description="Periodo de mantenimiento máximo, en años"),
    sin_costes_entrada: bool | None = Query(None, description="Solo clases sin comisión de entrada"),
    texto: str | None = Query(None, max_length=60, description="En el nombre, la clase o el ISIN",
                              examples=["internacional"]),
    orden: Annotated[Orden | None, Query(description="Columna de orden")] = None,
    desc: bool = Query(False, description="De mayor a menor"),
    limite: int = Query(500, ge=1, le=500, description="Clases por página"),
    desplazamiento: int = Query(0, ge=0, description="Clases que se saltan (paginación)"),
) -> list[dict]:
    """KID vigente de cada clase, con filtros, orden y paginación. El total va en la cabecera `X-Total-Count`."""
    f = Filtros(gestora=gestora, sri_min=sri_min, sri_max=sri_max, gastos_max=gastos_max, periodo_min=periodo_min,
                periodo_max=periodo_max, sin_costes_entrada=sin_costes_entrada, texto=texto, orden=orden,
                descendente=desc)
    filas = consultar_fondos(f)  # son decenas de clases: se pagina en memoria y el total sale gratis
    response.headers["X-Total-Count"] = str(len(filas))
    return filas[desplazamiento:desplazamiento + limite]


def _versiones(isin: str) -> list[dict]:
    return legibles(db().consultar(
        "SELECT k.*, d.gestora_fuente, d.url_pdf, d.url_ficha, d.descargado_en FROM kid k "
        "JOIN documentos d ON d.sha256 = k.documento_sha256 "
        "WHERE k.isin = :isin ORDER BY k.fecha_documento DESC NULLS LAST, k.extraido_en DESC", isin=isin.upper()))


@app.get("/fondos/{isin}")
def fondo(isin: str) -> dict:
    """Todas las versiones del KID de una clase, de la más reciente a la más antigua."""
    filas = _versiones(isin)
    if not filas:
        raise HTTPException(404, f"No hay KID para {isin}")
    return {"isin": isin.upper(), "vigente": filas[0], "historico": filas[1:]}


def evidencias_de(fila: dict) -> list[dict]:
    """Por campo del Anexo A: el valor, el fragmento literal del KID y las dos comprobaciones (D-2.4)."""
    ev = fila.get("evidencias") or {}
    salida = []
    for c in CAMPOS:
        e = ev.get(c) or {}
        aparece, coherente = e.get("aparece"), e.get("coherente")
        salida.append({"campo": c, "valor": fila.get(c), "evidencia": e.get("evidencia", ""), "aparece": aparece,
                       "coherente": coherente, "verificado": None if aparece is None else bool(aparece and coherente)})
    return salida


@app.get("/fondos/{isin}/evidencias")
def evidencias(isin: str) -> dict:
    """La prueba de cada dato del KID vigente: de qué frase del documento sale y si se ha comprobado."""
    filas = _versiones(isin)
    if not filas:
        raise HTTPException(404, f"No hay KID para {isin}")
    v = filas[0]
    return {"isin": isin.upper(), "modelo": v.get("modelo"), "evidencias_ok": v.get("evidencias_ok"),
            "url_pdf": v.get("url_pdf"), "campos": evidencias_de(v)}


@app.get("/comparar")
def comparar(isin: Annotated[list[str], Query(description="De 2 a 4 ISIN")]) -> dict:
    """De 2 a 4 clases lado a lado, en el orden pedido."""
    pedidos = list(dict.fromkeys(i.strip().upper() for i in isin if i.strip()))
    if not 2 <= len(pedidos) <= 4:
        raise HTTPException(422, "Indica entre 2 y 4 ISIN distintos")
    marcas = {f"i{n}": i for n, i in enumerate(pedidos)}
    filas = legibles(db().consultar(f"SELECT * FROM kid_vigente WHERE isin IN ({', '.join(':' + k for k in marcas)})",
                                    **marcas))
    por_isin = {f.get("isin"): f for f in filas}
    return {"fondos": [por_isin[i] for i in pedidos if i in por_isin],
            "no_encontrados": [i for i in pedidos if i not in por_isin]}


@app.get("/resumen")
def resumen() -> list[dict]:
    """Por gestora: clases, SRI medio y gastos corrientes medios."""
    return legibles(db().consultar(
        "SELECT gestora_fuente, COUNT(*) AS clases, AVG(sri) AS sri_medio, "
        "AVG(gastos_corrientes_pct) AS gastos_corrientes_medios FROM kid_vigente GROUP BY gestora_fuente"))


def calidad_de(filas: list[dict]) -> dict:
    """Cobertura y verificación de las evidencias por campo y por gestora (D-2.4)."""
    por_campo = {c: {"con_valor": 0, "verificados": 0, "revisados": 0} for c in CAMPOS}
    por_gestora: dict[str, dict] = {}
    for f in filas:
        g = por_gestora.setdefault(f.get("gestora_fuente") or "?", {"clases": 0, "kid_verificados": 0,
                                                                     "evidencias_ok": 0, "evidencias": 0})
        g["clases"] += 1
        g["kid_verificados"] += f.get("evidencias_ok") is True
        for e in evidencias_de(f):
            pc = por_campo[e["campo"]]
            pc["con_valor"] += e["valor"] is not None
            if e["verificado"] is not None:
                pc["revisados"] += 1
                pc["verificados"] += e["verificado"]
                g["evidencias"] += 1
                g["evidencias_ok"] += e["verificado"]
    total = sum(g["evidencias"] for g in por_gestora.values())
    ok = sum(g["evidencias_ok"] for g in por_gestora.values())
    modelos = sorted({f.get("modelo") for f in filas if f.get("modelo")})
    return {"clases": len(filas), "modelos": modelos, "evidencias": total, "evidencias_verificadas": ok,
            "kid_verificados": sum(g["kid_verificados"] for g in por_gestora.values()),
            "por_campo": por_campo, "por_gestora": por_gestora}


@app.get("/calidad")
def calidad() -> dict:
    """¿Cuántos datos traen una evidencia que aparece en el KID y cuadra con su valor?"""
    return calidad_de(legibles(db().consultar("SELECT * FROM kid_vigente")))


@lru_cache(maxsize=256)
def _interpretar(pregunta: str, catalogo: tuple[str, ...]) -> tuple[Busqueda, str]:
    """Bedrock si hay modelo configurado; si no, o si falla, las reglas. La misma pregunta no se paga dos veces."""
    modelo = config().modelo_bedrock
    if modelo:
        try:
            return interpretar(bedrock(), pregunta, modelo, list(catalogo)), "bedrock"
        except Exception as e:  # sin permiso, sin cuota o respuesta inválida: el buscador sigue respondiendo
            log.warning("Bedrock no ha interpretado la pregunta (%s: %s); se usan las reglas", type(e).__name__, e)
    return filtros_por_reglas(pregunta, list(catalogo)), "reglas"


@app.get("/buscar")
def buscar(q: str = Query(..., min_length=3, max_length=MAX_PREGUNTA,
                          examples=["renta variable con SRI ≤ 4 y gastos < 1 %"])) -> dict:
    """Buscador en lenguaje natural: un modelo de Bedrock convierte la pregunta en filtros con salida estructurada."""
    catalogo = tuple(sorted({f["nombre_producto"] for f in db().consultar(
        "SELECT DISTINCT nombre_producto FROM kid_vigente") if f.get("nombre_producto")}))
    busqueda, interprete = _interpretar(" ".join(q.split()), catalogo)
    filtros = busqueda.filtros()
    resultado = consultar_fondos(filtros)
    return {"pregunta": q, "interprete": interprete, "modelo": config().modelo_bedrock if interprete == "bedrock"
            else None, "explicacion": busqueda.explicacion,
            "filtros": filtros.model_dump(exclude_none=True, exclude_defaults=True), "total": len(resultado),
            "fondos": resultado}


handler = Mangum(app)
