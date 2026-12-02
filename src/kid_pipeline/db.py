"""PostgreSQL con RDS Data API: sin driver ni VPC, una llamada HTTP por sentencia (D-3.1).

Las cargas son idempotentes: `ON CONFLICT` sobre el SHA-256 del documento (D-1.2).
"""

from __future__ import annotations

import json
import logging
import time
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from .capture import Documento
from .schema import Kid

SQL_ESQUEMA = Path(__file__).with_name("schema.sql")

log = logging.getLogger(__name__)

# Cuánto se espera, como mucho, a que Aurora despierte de la pausa automática (D-3.1).
ESPERA_API = 60  # s: la Lambda de la API tiene 120 s y /buscar llama además a Bedrock
ESPERA_LOTE = 300  # s: el lote no tiene prisa, y tras días en pausa Aurora puede tardar más de 30 s (30/11/2026)

UPSERT_DOCUMENTO = """
INSERT INTO documentos (sha256, gestora_fuente, url_pdf, url_ficha, s3_key, bytes, descargado_en)
VALUES (:sha256, :gestora_fuente, :url_pdf, :url_ficha, :s3_key, :bytes, :descargado_en)
ON CONFLICT (sha256) DO NOTHING
"""

UPSERT_KID = """
INSERT INTO kid (documento_sha256, isin, nombre_producto, nombre_clase, gestora, fecha_documento, sri,
                 periodo_mantenimiento_anios, gastos_corrientes_pct, costes_entrada_pct, costes_salida_pct, modelo,
                 evidencias, evidencias_ok)
VALUES (:documento_sha256, :isin, :nombre_producto, :nombre_clase, :gestora, :fecha_documento, :sri,
        :periodo_mantenimiento_anios, :gastos_corrientes_pct, :costes_entrada_pct, :costes_salida_pct, :modelo,
        CAST(:evidencias AS JSONB), :evidencias_ok)
ON CONFLICT (documento_sha256) DO UPDATE SET
    isin = EXCLUDED.isin, nombre_producto = EXCLUDED.nombre_producto, nombre_clase = EXCLUDED.nombre_clase,
    gestora = EXCLUDED.gestora, fecha_documento = EXCLUDED.fecha_documento, sri = EXCLUDED.sri,
    periodo_mantenimiento_anios = EXCLUDED.periodo_mantenimiento_anios,
    gastos_corrientes_pct = EXCLUDED.gastos_corrientes_pct, costes_entrada_pct = EXCLUDED.costes_entrada_pct,
    costes_salida_pct = EXCLUDED.costes_salida_pct, modelo = EXCLUDED.modelo, evidencias = EXCLUDED.evidencias,
    evidencias_ok = EXCLUDED.evidencias_ok, extraido_en = now()
"""


def parametro(nombre: str, valor) -> dict:
    """Un valor de Python como parámetro de la Data API (con `typeHint` para fechas y decimales)."""
    if valor is None:
        return {"name": nombre, "value": {"isNull": True}}
    if isinstance(valor, bool):
        return {"name": nombre, "value": {"booleanValue": valor}}
    if isinstance(valor, int):
        return {"name": nombre, "value": {"longValue": valor}}
    if isinstance(valor, float | Decimal):
        return {"name": nombre, "value": {"stringValue": str(valor)}, "typeHint": "DECIMAL"}
    if isinstance(valor, datetime):
        return {"name": nombre, "value": {"stringValue": valor.strftime("%Y-%m-%d %H:%M:%S")}, "typeHint": "TIMESTAMP"}
    if isinstance(valor, date):
        return {"name": nombre, "value": {"stringValue": valor.isoformat()}, "typeHint": "DATE"}
    if isinstance(valor, dict | list):
        return {"name": nombre, "value": {"stringValue": json.dumps(valor, ensure_ascii=False)}, "typeHint": "JSON"}
    return {"name": nombre, "value": {"stringValue": str(valor)}}


def esperas(maximo: float):
    """Esperas crecientes (1, 2, 3, 5, 8, 13 y después 15 s cada una) que suman exactamente `maximo` segundos."""
    a, b, total = 1, 2, 0.0
    while total < maximo:
        paso = min(a, 15, maximo - total)
        yield paso
        total += paso
        a, b = b, a + b


class BaseDatos:
    def __init__(self, rds_data, cluster_arn: str, secret_arn: str, database: str,
                 espera_max: float = ESPERA_API) -> None:
        self.rds, self.destino = rds_data, {"resourceArn": cluster_arn, "secretArn": secret_arn, "database": database}
        self.espera_max = espera_max

    def _llamar(self, **kw) -> dict:
        """`execute_statement` con reintentos mientras Aurora despierta de la pausa automática (D-3.1).

        Con `min_capacity = 0`, la primera consulta tras un rato sin uso recibe `DatabaseResumingException` hasta que
        Aurora arranca: unos 15 s de costumbre, más si llevaba días en pausa. Se reintenta con espera creciente durante
        `espera_max` segundos: `ESPERA_API` en la Lambda y `ESPERA_LOTE` en el lote.
        """
        for i, espera in enumerate((*esperas(self.espera_max), 0)):
            try:
                return self.rds.execute_statement(**kw, **self.destino)
            except Exception as e:  # botocore.errorfactory.DatabaseResumingException (cliente generado)
                if type(e).__name__ != "DatabaseResumingException" or not espera:
                    raise
                if i == 0:
                    log.info("Aurora está despertando de la pausa; se reintenta hasta %d s", self.espera_max)
                time.sleep(espera)
        raise AssertionError("inalcanzable")

    def despertar(self) -> None:
        """Una consulta trivial al empezar: si Aurora está en pausa, se espera aquí y no a mitad del trabajo."""
        self.consultar("SELECT 1 AS ok")

    def ejecutar(self, sql: str, **valores) -> dict:
        params = [parametro(k, v) for k, v in valores.items()]
        return self._llamar(sql=sql, parameters=params)

    def consultar(self, sql: str, **valores) -> list[dict]:
        params = [parametro(k, v) for k, v in valores.items()]
        r = self._llamar(sql=sql, parameters=params, formatRecordsAs="JSON")
        return json.loads(r.get("formattedRecords", "[]"))

    def crear_esquema(self) -> None:
        """La Data API ejecuta una sentencia por llamada: se quitan los comentarios y se trocea por `;`."""
        lineas = [ln for ln in SQL_ESQUEMA.read_text(encoding="utf-8").splitlines() if not ln.lstrip().startswith("--")]
        for sentencia in "\n".join(lineas).split(";"):
            if sentencia.strip():
                self.ejecutar(sentencia)

    def guardar_documento(self, doc: Documento, s3_key: str) -> None:
        e = doc.enlace
        self.ejecutar(UPSERT_DOCUMENTO, sha256=doc.sha256, gestora_fuente=e.gestora, url_pdf=e.url_pdf,
                      url_ficha=e.url_ficha, s3_key=s3_key, bytes=len(doc.contenido),
                      descargado_en=doc.descargado_en)

    def guardar_kid(self, sha256: str, kid: Kid, modelo: str, revision: dict[str, dict] | None = None) -> None:
        """Upsert de la extracción con sus evidencias (D-2.4).

        `revision` es `extract.revisar(kid, markdown)`: por campo, la evidencia y si aparece en el texto y cuadra con
        su valor; `evidencias_ok` dice si todo cuadra. Sin ella se guardan solo los fragmentos y `evidencias_ok` a null.
        """
        evidencias = revision or {c: {"evidencia": ev} for c, ev in kid.evidencias.items()}
        ok = all(r["aparece"] and r["coherente"] for r in revision.values()) if revision else None
        self.ejecutar(UPSERT_KID, documento_sha256=sha256, modelo=modelo, evidencias=evidencias, evidencias_ok=ok,
                      **kid.valores())
