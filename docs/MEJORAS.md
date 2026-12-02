# Mejoras

Extras propuestos el 26/11/2026, por orden de valor para la nota y la demo, y su estado a 02/12/2026. Cuando se hace
uno, se anota su decisión en [DECISIONES.md](DECISIONES.md) y se marca aquí.

## Pendiente antes de dar el proyecto por cerrado

- [x] **Lote semanal: esperar más a Aurora.** El lote del 30/11/2026 falló porque Aurora tardó en despertar más de los
  ~30 s que reintentaba `db.py`. Hecho el 02/12/2026: el lote la despierta al empezar y espera hasta 5 minutos, y la API
  hasta 60 s (D-3.1).
- [ ] **Aviso por correo con destinatarios reales.** El tema de SNS está desplegado, pero falta la variable de
  repositorio `ALERTAS_EMAILS`, confirmar las suscripciones y probarlo con `avisar-prueba` (D-1.7).
- [ ] **Confirmar la referencia entre los tres** (`revisado_por` en `data/referencia.json`, D-2.5).

## Coste (urgente: presupuesto de 14 $ al mes)

- [x] **Apagar el cuadro de mando cuando no se use.** Hecho con D-4.3. ECS Express cobra las 24 horas, entre o no alguien: unos
  2,7 $ al día (unos 80 $ al mes). Se apaga con `desplegar_dashboard=false` y se enciende el día antes de la
  exposición y mientras el profesor corrija. Ver el desglose en [Costes](#costes-estimados-con-precios-de-parís).
- [x] **Alternativa barata para tenerlo siempre encendido:** elegido stlite en S3 + CloudFront (~0 $), D-4.3. Opción descartada: Streamlit en una EC2 `t4g.micro` con systemd, como en la
  lección 11b del curso, por unos 11 $ al mes en lugar de 80. El enunciado lo permite («otra forma de despliegue»).
- [x] **Política de ciclo de vida en ECR:** conservar solo las últimas 3 imágenes. Cada push añade unos 650 MB
  (0,10 $/GB al mes).

## Extras para la nota (ampliaciones del enunciado)

1. [x] **Interfaz de Streamlit cuidada**, en varias páginas. Hecho con D-4.5 (01/12/2026):
   - **Explorador:** filtros por gestora, SRI, gastos y periodo; tabla ordenable y gráfico de gastos frente a riesgo.
   - **Ficha de cada fondo:** los 10 campos del KID, cada uno con su evidencia literal y su marca de verificado, y el
     enlace al PDF original de la gestora.
   - **Comparador:** de 2 a 4 clases lado a lado.
   - **Calidad de la extracción:** Kimi frente a Nova frente a las reglas, y las evidencias verificadas.
   - **Además:** tema visual propio y portada con las cifras clave.
2. [x] **Buscador en lenguaje natural** (ampliación del enunciado). Hecho con D-4.4 (01/12/2026), con respaldo por
   reglas, y comprobado en AWS el 02/12/2026. Por ejemplo, «los fondos de Cobas más baratos»: Kimi lo convierte en
   filtros con salida estructurada y la API los aplica. Cuesta céntimos por pregunta.
3. [x] **Alertas por correo cuando cambia un KID** (ampliación del enunciado). Hecho con D-1.7 (01/12/2026): al final
   de cada captura en AWS se publica en SNS lo nuevo, cambiado y desaparecido que detecta D-1.6. Falta darle
   destinatarios (arriba).
4. [x] **Mejoras de la API**, lo que necesiten 1 y 2. Hecho con D-4.4 (01/12/2026):
   - Filtros por gastos y periodo, ordenación y paginación.
   - `/comparar?isin=…`, `/fondos/{isin}/evidencias` y `/buscar`.
   - Ejemplos en `/docs`.
5. [ ] **Permisos mínimos del rol de GitHub** (D-5.3): el curso lo pide «para nota». Hay que probarlo bien para no
   romper el despliegue.
6. [ ] **Orquestar el lote dentro de AWS**, como la solución de referencia del profesor (commit del 26/11/2026):
   - **Cómo:** una Lambda con imagen por etapa (captura, Markdown y extracción), encadenadas con Step Functions (o
     Lambda Destinations) y programadas con EventBridge Scheduler (`cron(0 6 * * ? *)`, Europe/Madrid). La salida de cada
     etapa es la entrada de la siguiente (`claves`).
   - **Qué aporta:** es la «arquitectura por eventos» del enunciado, con reintentos y trazas por ejecución en la consola.
   - **Ojo:** el límite de 15 minutos de Lambda. La captura de las tres gestoras dura ~3-5 min, con pausas de 2 s.
   - **Variante más simple:** extracción disparada por S3 (`s3:ObjectCreated` → Lambda).
7. [x] ~~Playwright~~: descartado. Las tres webs sirven el enlace al KID en el HTML, sin JavaScript (06 §3.5).

## Compartir con el grupo

- [x] **GitHub:** los dos compañeros son colaboradores del repositorio con permiso de escritura. Pueden hacer push, y el
  despliegue funciona igual para ellos: entra en AWS por OIDC y no necesitan credenciales.
- [ ] **AWS:** un usuario IAM por compañero, con consola y MFA, en un grupo `equipo`. Pueden ver S3, la base de datos y
  Bedrock y ejecutar `aws login` en su ordenador.
- [ ] **Datos locales que no están en Git** (`data/`: referencia revisada, extracciones, Markdown):
  - Subirlos al bucket con un prefijo `compartido/`.
  - Cada compañero los baja con `aws s3 sync s3://fund-kid-orq-documentos/compartido data/` tras `aws login`.
  - Los PDF y los manifiestos ya están en el bucket.

## Costes estimados (con precios de París)

Precios oficiales de la API de precios de AWS, consultados el 26/11/2026. Cost Explorer tarda unas 24 horas en
mostrarlos.

| Recurso | Cálculo | Al día | Al mes |
|---|---|---:|---:|
| Contenedor del cuadro de mando (Fargate, 1 vCPU y 2 GB) | ~0,048 $/vCPU-h + 0,0053 $/GB-h, las 24 h | ~1,40 $ | ~42 $ |
| Balanceador HTTPS (ALB) | 0,0265 $/h + LCU | ~0,80 $ | ~24 $ |
| IP públicas (4: 3 del balanceador y 1 de la tarea) | 0,005 $/h cada una | 0,48 $ | ~14 $ |
| **Subtotal: cuadro de mando encendido** | | **~2,7 $** | **~80 $** |
| Aurora Serverless v2 | Se pausa sola sin uso; solo cobra minutos de ACU al consultar, más el almacenamiento | céntimos | < 1 $ |
| Secreto de la base de datos (Secrets Manager) | 0,40 $/mes | 0,01 $ | 0,40 $ |
| ECR (imágenes) | ~1,9 GB hoy, creciendo con cada push | 0,01 $ | ~0,20 $ y subiendo |
| Lambda (API), S3 y lote semanal | Por uso; minutos de Actions gratis en un repositorio público | ~0 $ | < 0,50 $ |
| Bedrock (Kimi) | Solo al extraer KID nuevos (~0,05 $ por KID) | 0 $ | según novedades |
| **Total con el cuadro de mando apagado** | | **~0,03 $** | **~1-2 $** |

Gasto puntual ya hecho: unos 3,5 $ de Kimi al extraer los 68 KID el 26/11/2026.
