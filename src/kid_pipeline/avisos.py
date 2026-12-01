"""Aviso por correo cuando cambia un KID (D-1.7): Amazon SNS al final de cada captura en AWS.

La captura ya compara con la anterior (D-1.6) y sabe qué KID son nuevos, cuáles han cambiado (mismo ISIN, otro
SHA-256) y cuáles han desaparecido. Aquí solo se redacta el mensaje y se publica en el tema `fund-kid-cambios`, al que
se suscriben los correos del grupo. Sin cambios no se envía nada.
"""

from __future__ import annotations

from .storage import isin_de

MAX_LINEAS = 50  # por apartado: un correo legible aunque cambie una gestora entera


def _linea(r: dict) -> str:
    partes = [r.get("gestora", "?"), isin_de(r) or "sin ISIN", r.get("fondo") or "", r.get("clase") or ""]
    return " · ".join(p for p in partes if p) + f"\n    {r.get('url_pdf', '')}"


def _apartado(titulo: str, lineas: list[str]) -> list[str]:
    if not lineas:
        return []
    extra = [f"  … y {len(lineas) - MAX_LINEAS} más"] if len(lineas) > MAX_LINEAS else []
    return [f"{titulo} ({len(lineas)}):", *[f"  - {x}" for x in lineas[:MAX_LINEAS]], *extra, ""]


def mensaje(cambios: dict) -> tuple[str, str] | None:
    """(asunto, cuerpo) del aviso, o None si no hay nada nuevo, cambiado ni desaparecido."""
    nuevos, cambiados, desaparecidos = (cambios.get(k) or [] for k in ("nuevos", "cambiados", "desaparecidos"))
    if not (nuevos or cambiados or desaparecidos):
        return None
    # SNS exige un asunto ASCII de menos de 100 caracteres y sin saltos de línea
    asunto = f"Fund KID: {len(nuevos)} nuevos, {len(cambiados)} cambiados, {len(desaparecidos)} desaparecidos"
    cuerpo = ["Resultado de la última captura de KID frente a la anterior.", ""]
    cuerpo += _apartado("KID nuevos", [_linea(r) for r in nuevos])
    cuerpo += _apartado("KID cambiados (mismo ISIN, otro documento)",
                        [f"{_linea(ahora)}\n    {antes['sha256'][:12]} -> {ahora['sha256'][:12]}"
                         for antes, ahora in cambiados])
    cuerpo += _apartado("KID que ya no publica la gestora", [_linea(r) for r in desaparecidos])
    cuerpo += [f"Sin cambios: {len(cambios.get('sin_cambios') or [])}.",
               "Los KID nuevos o cambiados se extraen con Bedrock en el mismo lote."]
    return asunto, "\n".join(cuerpo)


def publicar(sns, topic_arn: str, cambios: dict) -> str | None:
    """Publica el aviso si hay cambios. Devuelve el `MessageId` de SNS o None si no había nada que contar."""
    if not (m := mensaje(cambios)):
        return None
    asunto, cuerpo = m
    return sns.publish(TopicArn=topic_arn, Subject=asunto, Message=cuerpo)["MessageId"]
