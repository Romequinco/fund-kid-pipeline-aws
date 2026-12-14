<div align="center">

# Fund KID Pipeline AWS

**Del KID en PDF al navegador: los datos fundamentales de 68 clases de fondos, extraídos con Amazon Bedrock y
servidos desde AWS**

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-S3%20·%20Bedrock%20·%20Aurora%20·%20Lambda%20·%20CloudFront-FF9900?logo=amazonwebservices&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-IaC-7B42BC?logo=terraform&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-OIDC-2088FF?logo=githubactions&logoColor=white)
![Tests](https://img.shields.io/badge/tests-134-2F9E6E)

Máster MIAX · Módulo Cloud · Práctica B7 · Entrega del 2 de diciembre de 2026<br>
Óscar Romero Quincoces · Fernando Dapena Tauste · Daniel García López

**[Despliegue retirado](#despliegue-retirado)** ·
**[Presentación](results/presentacion/presentacion.pdf)** ·
**[Decisiones](docs/DECISIONES.md)**

<img src="docs/img/app_portada.png" alt="Portada de la aplicación: 68 clases, 3 gestoras y 680/680 evidencias verificadas" width="860">

</div>

---

## Contenido

- [Despliegue retirado](#despliegue-retirado)
- [Resultados](#resultados)
- [El problema](#el-problema)
- [Arquitectura](#arquitectura)
- [Cómo funciona, etapa a etapa](#cómo-funciona-etapa-a-etapa)
- [Coste](#coste)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Puesta en marcha](#puesta-en-marcha)
- [Principios del código](#principios-del-código)
- [Limitaciones conocidas](#limitaciones-conocidas)
- [Ampliaciones](#ampliaciones)
- [Documentación](#documentación)
- [Estado](#estado)

## Despliegue retirado

La infraestructura de AWS se retiró el **14/12/2026**, después de la exposición del taller 3, para dejar el gasto en
0 $. Las URL de la aplicación y de la API ya no responden; las capturas de este README muestran cómo funcionaban.

| | Mientras estuvo desplegado (26/11 – 14/12/2026) |
|---|---|
| Aplicación (Streamlit en el navegador, S3 + CloudFront) | `https://d3ch9nn1c2vunf.cloudfront.net` |
| API (FastAPI en Lambda, documentación interactiva) | `https://mozsktwrxdyadipvsc3vsvaxni0hawvo.lambda-url.eu-west-3.on.aws/docs` |

Se borró todo lo que tiene coste (Aurora, Lambda, CloudFront, S3, ECR, SNS y Secrets Manager) y también el bootstrap
(bucket del estado de Terraform y rol OIDC de GitHub). La variable de repositorio `DESPLEGAR` vale `false`, así que
`deploy.yml` no hace nada y solo corre la CI.

Para volver a levantarlo basta con seguir [Puesta en marcha › En AWS](#en-aws) y cargar la extracción guardada en
local (`pipeline.py init-db` y `pipeline.py cargar`), sin volver a pagar Bedrock.

## Resultados

| | Mínimo del enunciado | Esta solución |
|---|---|---|
| Fuentes y documentos | 2 fuentes y 15 KID | **3 gestoras y 68 KID** (Bestinver 41, Cobas 22, Azvalor 5), con origen y fecha de cada uno |
| Extracción | Bedrock con salida estructurada | Kimi K3.1 con **herramienta en modo estricto** y **evidencia literal por campo** |
| Calidad medida | — | **170/170** campos correctos en 17 KID revisados a mano y **680/680** evidencias que aparecen en el KID y cuadran con su valor |
| Base de datos | PostgreSQL sin duplicados | Aurora Serverless v2 con Data API; la identidad de cada documento es el SHA-256 del PDF |
| API y aplicación | Una de cada | FastAPI en Lambda con 8 rutas, y Streamlit en seis páginas ejecutado en el navegador |
| Infraestructura | Terraform y GitHub Actions | Dos raíces de Terraform, OIDC sin claves, despliegue en cada push y lote semanal |
| Coste | — | **~1-2 $ al mes** con todo desplegado; ~3,5 $ una vez por extraer los 68 KID |

Todas las decisiones, con su porqué y su evidencia, están en [`docs/DECISIONES.md`](docs/DECISIONES.md).

## El problema

Todo fondo que se vende a inversores minoristas en la UE publica un **KID** (*Key Information Document*, reglamento
PRIIPs): unas tres páginas con el ISIN, la gestora, el indicador de riesgo (SRI, de 1 a 7), el periodo de mantenimiento
recomendado y los costes. La información es pública, pero está repartida en PDF por la web de cada gestora, cada una con
su formato.

Este repositorio la saca de ahí: **captura** los KID de tres gestoras, los guarda en **S3**, extrae sus campos con un
modelo de **Amazon Bedrock con salida estructurada**, los carga en **PostgreSQL** sin duplicados y los sirve con una
**API** y una **aplicación web**. Toda la infraestructura se define con **Terraform** y se despliega desde
**GitHub Actions**.

<details>
<summary><b>Enunciado de la práctica (resumen)</b></summary>

| Fase | Mínimo exigido |
|---|---|
| Captura | KID de al menos **2 fuentes** y **15 documentos**, con origen y fecha de descarga de cada uno |
| Almacenamiento | PDF en Amazon S3 |
| Extracción con IA | Campos del Anexo A con un modelo de Bedrock y **salidas estructuradas** (no "devuelve JSON" y parsear) |
| Base de datos | PostgreSQL en AWS, **sin duplicados** si un documento se procesa dos veces |
| API | API HTTP sobre los datos |
| Visualización | Aplicación web para explorarlos |
| Infraestructura | Terraform desplegado desde GitHub Actions |

**Campos del Anexo A:** `isin`, `nombre_producto`, `nombre_clase`, `gestora`, `fecha_documento`, `sri`,
`periodo_mantenimiento_anios`, `gastos_corrientes_pct`, `costes_entrada_pct` y `costes_salida_pct`. Si un campo no
aparece en el KID queda a `null`: el modelo no lo inventa.

**Fuentes de los talleres:** Bestinver (dificultad baja), Azvalor (media) y Cobas AM (media-alta).

**Reglas:** sin credenciales en el repositorio, y los datos y documentos solo se exponen a través de la API y la
aplicación.

**Entrega:** el 2/12/2026, con un README de arquitectura, decisiones y despliegue, las URL de la aplicación y de la API
y los nombres del grupo. Exposición en el taller 3 con demo en directo.

</details>

## Arquitectura

<img src="docs/img/arquitectura.png" alt="Mapa de la arquitectura: webs de las gestoras, GitHub Actions, S3, Bedrock, Aurora, Lambda, SNS, CloudFront y el navegador" width="100%">

Los datos van de izquierda a derecha (líneas ámbar). El **lote** (GitHub Actions) es el único que escribe: captura,
guarda en S3, extrae con Bedrock y carga en Aurora. La **aplicación** solo lee, y siempre a través de la API. Ninguna
pieza guarda claves: GitHub entra en AWS con un token OIDC de corta duración y la contraseña de la base de datos vive en
Secrets Manager.

| Capa | Solución de referencia de los talleres | Esta solución | Por qué |
|---|---|---|---|
| Captura | `requests` + BeautifulSoup | Igual, con robots.txt (RFC 9309), pausa por servidor, reintentos y peticiones condicionales | [D-1.1](docs/DECISIONES.md#d-11--captura-responsable), [D-1.6](docs/DECISIONES.md#d-16--capturas-incrementales-y-aviso-de-cambios) |
| Almacenamiento | S3 por fecha | S3 por **SHA-256** del PDF, con manifiesto JSONL por ejecución | Idempotencia e histórico, [D-1.2](docs/DECISIONES.md#d-12--identidad-del-documento-e-idempotencia) |
| Texto | `pymupdf4llm` con OCR | `pymupdf4llm` sin OCR, **solo las 3 páginas del KID** | Los 68 tienen texto; Cobas añade un anexo, [D-2.3](docs/DECISIONES.md#d-23--el-modelo-lee-el-markdown-de-las-páginas-del-kid) |
| Extracción | LangChain, `json_schema`, Kimi K3.1 | boto3 Converse, **herramienta estricta**, Kimi K3.1 | [D-2.1](docs/DECISIONES.md#d-21--forma-de-la-salida-estructurada-en-bedrock), [D-2.2](docs/DECISIONES.md#d-22--modelo-de-bedrock) |
| Control de calidad | Evidencias por campo | Evidencias **verificadas** contra el documento, reglas y 17 KID de referencia | [D-2.4](docs/DECISIONES.md#d-24--evidencias-literales-por-campo), [D-2.5](docs/DECISIONES.md#d-25--extractor-por-reglas-y-conjunto-de-referencia) |
| Base de datos | Aurora Serverless v2 con Data API | Igual, con upsert por SHA-256 y vista `kid_vigente` | [D-3.1](docs/DECISIONES.md#d-31--motor-de-base-de-datos) |
| API | FastAPI en Lambda con Function URL | Igual, con imagen de contenedor y Mangum | [D-4.2](docs/DECISIONES.md#d-42--fastapi-en-lambda-con-mangum-e-imagen-de-contenedor) |
| Visualización | Streamlit en ECS Express | El mismo Streamlit, **ejecutado en el navegador** (stlite) desde S3 + CloudFront: ~0 $ frente a ~80 $ al mes | [D-4.3](docs/DECISIONES.md#d-43--la-aplicación-se-ejecuta-en-el-navegador-streamlit-con-stlite-en-s3--cloudfront) |
| Despliegue | Terraform + Actions (OIDC, estado en S3) | Dos raíces (bootstrap local y principal desde Actions), con interruptor de coste | [D-5.1](docs/DECISIONES.md#d-51--terraform-en-dos-raíces), [D-5.2](docs/DECISIONES.md#d-52--coste-de-los-servicios-con-precio-por-hora) |

## Cómo funciona, etapa a etapa

### 1. Captura

La captura recorre las webs de las tres gestoras como lo haría una persona educada: lee el `robots.txt`, se identifica
con su `User-Agent`, espera entre peticiones al mismo servidor y reintenta los errores temporales.

- **Encuentra el KID por su rótulo**, con las variantes que usan las gestoras («Datos fundamentales», «DFI», «KID»,
  «PRIIP», «DFP», con o sin tildes) y, si el enlace es un icono, por el nombre del fichero. Sigue la ficha de cada
  clase (Bestinver tiene una página por clase) y asigna a cada KID su ISIN y su clase solo si no hay duda.
- **Lee cada PDF al descargarlo** y guarda en el manifiesto lo que dice de sí mismo (ISIN, páginas, tipo de documento).
  Rechaza lo que no es un KID: otro documento con el mismo rótulo, o uno de más de 12 páginas.
- **Solo baja lo nuevo.** Pide cada PDF conocido con `If-None-Match` / `If-Modified-Since` y compara con la captura
  anterior: KID nuevos, cambiados (mismo ISIN, otro SHA-256) y desaparecidos.

<img src="docs/img/capturas.png" alt="Tres capturas del 19/11/2026: 49 KID descargados, después 19 nuevos y por último 68 respuestas 304" width="100%">

Las tres capturas del 19/11/2026: la primera bajó 49 KID, la segunda encontró las 19 clases de Bestinver que faltaban y
la tercera recibió 68 respuestas 304 («sin cambios») y no descargó nada.

| Gestora | Fichas | KID | ISIN de la web en el PDF | ISIN solo en el PDF | Con clase |
|---|---:|---:|---:|---:|---:|
| Bestinver | 42 | 41 | 16 | 25 | 27 |
| Azvalor | 5 | 5 | 5 | 0 | 0 |
| Cobas | 7 | 22 | 22 | 0 | 20 |
| **Total** | **54** | **68** | **43** | **25** | **47** |

Los 68 son KID PRIIPs, sin errores ni duplicados. Cada PDF se guarda en S3 como `kid/<gestora>/<sha256>.pdf`, con su URL
de origen y su fecha de descarga como metadatos, y cada ejecución deja un manifiesto en `manifest/*.jsonl`.

### 2. Extracción con Bedrock

El PDF se convierte a Markdown (`pymupdf4llm`, solo las tres páginas del KID) y se envía a **Kimi K3.1** con la Converse
API. La respuesta no es texto: el modelo está obligado a llamar a una herramienta en **modo estricto**, cuyo esquema
sale de la clase `Kid` de Pydantic. Para cada campo devuelve primero la **frase literal del KID** de la que lo saca y
después el valor.

Después se comprueba cada evidencia: que la frase aparece en el documento y que contiene el valor extraído. Una
evidencia que no cuadra se registra, no se corrige; es la lista de KID que habría que revisar a mano.

<img src="docs/img/precision.png" alt="Precisión sobre 17 KID revisados a mano: Kimi 170/170, reglas 170/170 y Nova 2 Lite 159/170" width="640">

Resultado sobre los 17 KID revisados a mano (170 campos), 26/11/2026:

| | Kimi K3.1 (modo estricto) | Nova 2 Lite (sin modo estricto) | Reglas |
|---|---|---|---|
| Campos correctos | **170/170** | 159/170 | 170/170 |
| Evidencias que aparecen y cuadran | **680/680** | 443/670 | — |
| Tiempo medio por KID | 7,4 s | 4,0 s | < 0,1 s |
| Coste de los 68 KID | ~3,5 $ | céntimos | 0 |

Nova deja vacío un KID entero (Bonos Institucional clase B) y lee un SRI 7 donde el KID dice 5 (Consumo Global). Las
reglas también aciertan 170/170, pero es una línea base **sobreajustada**: se escribieron estudiando esos mismos KID. La
cuenta del máster no permite modelos de Anthropic, OpenAI ni xAI, y Nova y Mistral no admiten el modo estricto; Kimi es
el único que cumple la regla del enunciado ([D-2.2](docs/DECISIONES.md#d-22--modelo-de-bedrock)). La extracción es
incremental: un KID ya extraído no se vuelve a pagar, y cada KID nuevo cuesta unos 0,05 $.

<img src="docs/img/kid_por_sri.png" alt="Los 68 KID colocados según su indicador de riesgo y coloreados por gestora" width="100%">

Los 68 KID según el SRI que Kimi leyó en cada uno. Ninguna clase pasa de SRI 5.

### 3. Base de datos

**Aurora PostgreSQL Serverless v2** con la **Data API**: se consulta por HTTPS con permisos de IAM, así que ni el lote ni
la Lambda necesitan estar dentro de la VPC. Se pausa sola a los 10 minutos sin uso (`min_capacity = 0`), y la primera
consulta después tiene que esperar a que despierte: unos 15 s de costumbre, más si llevaba días en pausa. La API
reintenta hasta 60 s; el lote despierta la base de datos nada más empezar y espera hasta 5 minutos
([D-3.1](docs/DECISIONES.md#d-31--motor-de-base-de-datos)).

- `documentos`: un registro por PDF, con el **SHA-256 como clave**. Procesar dos veces el mismo PDF no duplica nada.
- `kid`: los 10 campos extraídos, el modelo que los extrajo y las evidencias (JSONB), con `evidencias_ok` como resumen.
- `kid_vigente`: vista con la versión más reciente de cada clase; las anteriores se conservan como histórico.

### 4. API

FastAPI empaquetada como imagen de contenedor en **Lambda**, expuesta con una **Function URL** pública y solo de
lectura. Los ejemplos de cada ruta estaban en su página `/docs`.

| Ruta | Qué devuelve |
|---|---|
| `GET /fondos` | Clases vigentes, con filtros por gestora, SRI, gastos, periodo, sin comisión de entrada y texto; orden y paginación (total en la cabecera `X-Total-Count`) |
| `GET /fondos/{isin}` | Histórico de una clase: todas las versiones de su KID |
| `GET /fondos/{isin}/evidencias` | La frase del KID de la que sale cada dato y si se pudo verificar |
| `GET /comparar?isin=…&isin=…` | De 2 a 4 clases lado a lado |
| `GET /buscar?q=…` | Buscador en lenguaje natural: Kimi convierte la pregunta en filtros con la herramienta estricta, con respaldo por reglas |
| `GET /resumen` | Clases, SRI medio y gastos medios por gestora |
| `GET /calidad` | Evidencias verificadas por campo y por gestora |
| `GET /health` | Comprobación de que la API responde |

### 5. Aplicación

El mismo `dashboard.py` de Streamlit se ejecuta **en el navegador** con [stlite](https://github.com/whitphx/stlite)
(Python compilado a WebAssembly): S3 sirve `index.html` y `dashboard.py`, y CloudFront los entrega por HTTPS. No hay
servidor encendido, por eso cuesta ~0 $ al mes frente a los ~80 $ de ECS Express, que queda en Terraform como
alternativa apagada ([D-4.3](docs/DECISIONES.md#d-43--la-aplicación-se-ejecuta-en-el-navegador-streamlit-con-stlite-en-s3--cloudfront)).
La aplicación tiene seis páginas: portada, explorador, ficha del fondo, comparador, buscador y calidad.

<table>
  <tr>
    <td width="50%"><img src="docs/img/app_explorador.png" alt="Explorador con filtros y tabla de clases"><br><b>Explorador.</b> Filtros de la API, tabla ordenable, descarga en CSV y gastos frente a riesgo.</td>
    <td width="50%"><img src="docs/img/app_ficha.png" alt="Ficha de un fondo con la evidencia de cada dato"><br><b>Ficha del fondo.</b> Los 10 campos, cada uno con su frase del KID, y el enlace al PDF original.</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/img/app_buscador.png" alt="Buscador en lenguaje natural"><br><b>Buscador.</b> La pregunta, cómo la interpretó Kimi y las clases que cumplen los filtros.</td>
    <td width="50%"><img src="docs/img/app_calidad.png" alt="Página de calidad de la extracción"><br><b>Calidad.</b> Evidencias verificadas por campo y por gestora, y la comparación de modelos.</td>
  </tr>
</table>

### 6. Infraestructura y despliegue

Todo está en Terraform, repartido en dos raíces ([D-5.1](docs/DECISIONES.md#d-51--terraform-en-dos-raíces)):

- **`infra/bootstrap/`**, una sola vez y desde local: el bucket del estado de Terraform, el proveedor OIDC de GitHub y
  el rol que asume Actions. No puede crearse desde Actions porque es lo que le da acceso.
- **`infra/`**, desde GitHub Actions: S3, Aurora, Lambda, ECR, CloudFront, SNS y la alternativa de ECS Express.

| Workflow | Cuándo | Qué hace |
|---|---|---|
| `ci.yml` | Cada push y cada pull request | `ruff`, 134 tests sin AWS, construcción de las dos imágenes y `terraform validate` |
| `deploy.yml` · `deploy` | Push a `main` que toque `src/`, `infra/` o `pyproject.toml` | Sube las imágenes a ECR, etiquetadas con el commit, y aplica `infra/` |
| `deploy.yml` · `lote` | Lunes a las 6:00 UTC, o a mano | `capture` y `extract`: solo descarga y paga lo nuevo, y avisa por SNS de lo que cambió |

Mientras la variable de repositorio `DESPLEGAR` no valga `true`, `deploy.yml` no hace nada y solo corre la CI
([D-5.2](docs/DECISIONES.md#d-52--coste-de-los-servicios-con-precio-por-hora)).

**Aviso de cambios.** Al final de cada captura en AWS, el lote publica en el tema de SNS `fund-kid-cambios` los KID
nuevos, cambiados y desaparecidos, con la URL de cada PDF. Sin cambios no se envía nada
([D-1.7](docs/DECISIONES.md#d-17--aviso-por-correo-cuando-cambia-un-kid)).

## Coste

Precios de París (eu-west-3), consultados el 26/11/2026. Detalle en [`docs/MEJORAS.md`](docs/MEJORAS.md#costes-estimados-con-precios-de-parís).

| Recurso | Al mes |
|---|---:|
| Aurora Serverless v2 (se pausa sola sin uso) | < 1 $ |
| Secreto de la base de datos (Secrets Manager) | 0,40 $ |
| ECR (imágenes; se conservan las 3 últimas) | ~0,20 $ |
| Lambda, S3, CloudFront y el lote semanal | < 0,50 $ |
| Bedrock (Kimi) | ~0,05 $ por KID nuevo |
| **Total** | **~1-2 $** |
| *Alternativa apagada: Streamlit en ECS Express (Fargate 42 $, balanceador 24 $ e IP públicas 14 $)* | *~80 $* |

El presupuesto del máster es de 14 $ al mes. Gasto puntual ya hecho: ~3,5 $ de Kimi por extraer los 68 KID.

## Estructura del repositorio

```
├── src/                          código
│   ├── kid_pipeline/             lógica común: única fuente de verdad
│   │   ├── schema.py             campos del Anexo A (Pydantic), esquema estricto para Bedrock, ISIN
│   │   ├── capture.py            sesión educada (User-Agent, robots.txt, pausa) y una fuente por gestora
│   │   ├── storage.py            S3: kid/<gestora>/<sha256>.pdf con metadatos de origen, y manifiesto JSONL
│   │   ├── texto.py              PDF -> Markdown de las 3 páginas del KID (pymupdf4llm)
│   │   ├── extract.py            Bedrock: herramienta estricta y evidencia literal por campo
│   │   ├── reglas.py             extractor por reglas: línea base para evaluar Bedrock
│   │   ├── buscador.py           filtros comunes de la API y buscador en lenguaje natural
│   │   ├── avisos.py             aviso por SNS cuando cambia un KID
│   │   ├── db.py  schema.sql     Data API: upsert idempotente; tablas documentos y kid, vista kid_vigente
│   │   └── __init__.py           configuración por variables de entorno
│   ├── pipeline.py               lote: init-db · capture · markdown · extract · evaluar · cargar · verificar · avisar-prueba
│   ├── api.py                    FastAPI + Mangum en Lambda
│   ├── dashboard.py              Streamlit en seis páginas; solo lee de la API
│   ├── index.html                carga stlite y monta dashboard.py (S3 + CloudFront)
│   └── test_pipeline.py          134 tests sin AWS (clientes falsos)
├── infra/                        Terraform
│   ├── main.tf  datos.tf  servicios.tf    proveedor y variables · S3, Aurora y SNS · Lambda, ECR, CloudFront y ECS Express
│   ├── api.Dockerfile  dashboard.Dockerfile
│   └── bootstrap/main.tf         una vez y en local: estado de Terraform, OIDC y rol de GitHub
├── docs/
│   ├── DECISIONES.md             registro de decisiones D-X.n
│   ├── MEJORAS.md                mejoras hechas y pendientes, y costes
│   ├── img/                      capturas de la aplicación y figuras de este README
│   └── teoria/                   síntesis del material de clase
├── results/presentacion/         presentación del taller 3 y guía de la exposición, con sus fuentes
└── .github/workflows/            ci.yml · deploy.yml
```

## Puesta en marcha

### En local, sin AWS

En Windows (PowerShell), desde la carpeta del proyecto:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest                            # 134 tests sin AWS
```

Captura y extracción en local. Los PDF, el Markdown y las extracciones van a `data/`, que no se versiona.

```powershell
.\.venv\Scripts\python.exe src/pipeline.py capture --local      # las tres gestoras (--gestora cobas para una; --dry-run solo lista)
.\.venv\Scripts\python.exe src/pipeline.py verificar            # integridad de lo capturado: cada PDF es un KID y cuadra con la web
.\.venv\Scripts\python.exe src/pipeline.py markdown             # PDF -> Markdown del KID en data/markdown/
.\.venv\Scripts\python.exe src/pipeline.py evaluar              # extractor por reglas frente a los 17 KID de referencia
.\.venv\Scripts\python.exe -m pytest -m red                     # parseo contra las webs reales
```

Con Bedrock, tras `aws login`:

```powershell
.\.venv\Scripts\python.exe src/pipeline.py extract --local --modelo global.moonshotai.kimi-k3.1
.\.venv\Scripts\python.exe src/pipeline.py evaluar --predicciones data/extraccion/global.moonshotai.kimi-k3.1.jsonl
```

`evaluar` compara campo a campo con `data/referencia.json` (17 KID revisados a mano): exactitud por campo, nulls
acertados y valores inventados u omitidos. En los 68 KID compara además el ISIN y la clase con el manifiesto.

Para subir a AWS lo capturado y extraído en local, sin volver a descargar ni a pagar Bedrock, se exportan las salidas de
Terraform como variables de entorno (ver [`.env.example`](.env.example)) y se ejecuta:

```powershell
.\.venv\Scripts\python.exe src/pipeline.py init-db
.\.venv\Scripts\python.exe src/pipeline.py cargar --extraccion data/extraccion/global.moonshotai.kimi-k3.1.jsonl
```

### En AWS

1. **Bootstrap, una vez y en local** (tras `aws login`):
   ```powershell
   terraform -chdir=infra/bootstrap init
   terraform -chdir=infra/bootstrap apply -var="alias=<iniciales>"
   ```
2. **Variables del repositorio** (Settings > Secrets and variables > Actions > Variables): `AWS_ROLE_ARN` y
   `TF_STATE_BUCKET` (salidas del bootstrap), `AWS_REGION`, `ALIAS`, `BEDROCK_MODEL_ID` y `DESPLEGAR=true`. No son
   secretos: con OIDC no hay claves que guardar. Opcional: `ALERTAS_EMAILS`, correos separados por comas para el aviso de
   cambios; cada destinatario confirma la suscripción desde el correo que le envía AWS.
3. **Push a `main`.** `deploy.yml` sube las imágenes y aplica `infra/`. Después, en Actions > AWS > Run workflow, la
   fase `init-db` la primera vez y `capture-extract` para el primer lote. A partir de ahí corre solo cada lunes.
   `avisar-prueba` envía un aviso de ejemplo para comprobar las suscripciones.

## Principios del código

- **Un único esquema.** Los campos salen de `schema.Kid`, que da el esquema de Bedrock, la validación y las columnas de
  `kid`. Añadir un campo es tocar `Kid`, `schema.sql` y `UPSERT_KID`.
- **Cada dato trae su prueba.** Cada campo extraído lleva el fragmento literal del KID del que sale, y se comprueba que
  ese fragmento está en el documento y cuadra con el valor ([D-2.4](docs/DECISIONES.md#d-24--evidencias-literales-por-campo)).
- **Null antes que inventar.** Todo campo es opcional en la extracción. Los obligatorios del Anexo A se comprueban
  después y se registran, no se rellenan.
- **El SHA-256 del PDF es la identidad** del documento en S3 y en la base de datos. Procesar dos veces no duplica.
- **La lógica no depende de AWS.** Las funciones reciben el cliente de boto3 como argumento, y los tests usan clientes
  falsos.
- **Sin secretos en Git.** Configuración por variables de entorno, OIDC en Actions y contraseña de la base de datos en
  Secrets Manager.
- **Terraform es el único dueño de la infraestructura**, incluida la versión de cada imagen (la etiqueta es el commit).
  Nada se cambia a mano en la consola.

## Limitaciones conocidas

- **La primera visita tras un rato sin uso es lenta.** Aurora tiene que despertar de su pausa. Si tarda más de 60 s,
  la API devuelve un error y basta con recargar. El lote espera hasta 5 minutos: el del 30/11/2026 falló porque
  entonces solo esperaba 30 s ([D-3.1](docs/DECISIONES.md#d-31--motor-de-base-de-datos)).
- **El aviso por correo está desplegado pero sin destinatarios.** El tema de SNS existe, pero la variable
  `ALERTAS_EMAILS` no está configurada, así que todavía no se ha recibido ningún correo real
  ([D-1.7](docs/DECISIONES.md#d-17--aviso-por-correo-cuando-cambia-un-kid)).
- **El buscador no es determinista.** Kimi no admite `temperature`, así que la misma pregunta puede interpretarse algo
  distinto entre llamadas. Con preguntas ambiguas («renta variable») puede incluir clases de otro tipo.
- **Los datos pueden salir de la UE.** El perfil de inferencia `global.` de Kimi puede procesar en otras regiones. Son
  documentos públicos, pero un perfil `eu.` lo evitaría si la cuenta lo permitiera.
- **La referencia la anotó una sola persona.** Falta que el grupo confirme los casos dudosos
  ([D-2.5](docs/DECISIONES.md#d-25--extractor-por-reglas-y-conjunto-de-referencia)).
- **Permisos amplios del rol de GitHub** (`PowerUserAccess` + `IAMFullAccess`), limitado a este repositorio pero no a
  sus recursos ([D-5.3](docs/DECISIONES.md#d-53--permisos-del-rol-de-github)).

## Ampliaciones

**Hechas** (las que propone el enunciado van marcadas con ★):

| Ampliación | Dónde |
|---|---|
| ★ Comparar la calidad de varios modelos: Kimi K3.1 frente a Nova 2 Lite frente a reglas | [D-2.2](docs/DECISIONES.md#d-22--modelo-de-bedrock) |
| ★ Medir la precisión con KID revisados a mano: 17 KID, 170 campos | [D-2.5](docs/DECISIONES.md#d-25--extractor-por-reglas-y-conjunto-de-referencia) |
| ★ Tests y validaciones en GitHub: 134 tests, ruff, `terraform validate` y las imágenes | [`ci.yml`](.github/workflows/ci.yml) |
| ★ Alertas cuando cambia un KID: nuevos, cambiados o desaparecidos, con aviso por SNS | [D-1.6](docs/DECISIONES.md#d-16--capturas-incrementales-y-aviso-de-cambios), [D-1.7](docs/DECISIONES.md#d-17--aviso-por-correo-cuando-cambia-un-kid) |
| ★ Buscador en lenguaje natural con salida estructurada estricta y respaldo por reglas | [D-4.4](docs/DECISIONES.md#d-44--mejoras-de-la-api-y-buscador-en-lenguaje-natural) |
| API ampliada: filtros, orden, paginación, `/comparar`, `/evidencias` y `/calidad` | [D-4.4](docs/DECISIONES.md#d-44--mejoras-de-la-api-y-buscador-en-lenguaje-natural) |
| Interfaz en seis páginas, con la evidencia de cada dato en la ficha | [D-4.5](docs/DECISIONES.md#d-45--interfaz-en-varias-páginas) |
| Evidencia literal por campo, verificada contra el documento | [D-2.4](docs/DECISIONES.md#d-24--evidencias-literales-por-campo) |
| Tres fuentes y una clase por KID: 68 documentos frente a los 15 del mínimo | [D-1.4](docs/DECISIONES.md#d-14--qué-se-captura-de-cada-gestora) |
| Aplicación a ~0 $ al mes con Streamlit en el navegador | [D-4.3](docs/DECISIONES.md#d-43--la-aplicación-se-ejecuta-en-el-navegador-streamlit-con-stlite-en-s3--cloudfront) |

**Posibles**, por orden de valor (detalle en [`docs/MEJORAS.md`](docs/MEJORAS.md)):

| Mejora | Qué aporta | Esfuerzo | Coste |
|---|---|---|---|
| ★ Orquestar el lote dentro de AWS: una Lambda por etapa, Step Functions y EventBridge Scheduler | Arquitectura por eventos, con reintentos y trazas por ejecución | Medio-alto | ~0 $ |
| Permisos mínimos del rol de GitHub, limitados a los recursos `fund-kid-*` | Lo que el curso pide «para nota» | Medio | 0 $ |
| Más gestoras, o el registro de la CNMV como fuente | Más cobertura | Medio por fuente | Céntimos de Bedrock |

## Documentación

| Documento | Contenido |
|---|---|
| [`docs/DECISIONES.md`](docs/DECISIONES.md) | Registro de decisiones del proyecto, con su contexto, alternativas y evidencia |
| [`docs/MEJORAS.md`](docs/MEJORAS.md) | Mejoras hechas y pendientes, y desglose de costes |
| [`results/presentacion/`](results/presentacion/) | Presentación del taller 3 (PDF), guía de la exposición en 3 páginas y guion |
| [`docs/teoria/`](docs/teoria/) | Síntesis del material de clase, con la fuente de cada concepto. Se empieza por [`practica_partida.md`](docs/teoria/practica_partida.md) |

<details>
<summary><b>Índice de la teoría</b></summary>

| Documento | Contenido |
|---|---|
| [`00_fundamentos_aws.md`](docs/teoria/00_fundamentos_aws.md) | Regiones, modelos de servicio, cuenta y costes, IAM, CLI, boto3 y VPC |
| [`01_ec2_y_desarrollo_remoto.md`](docs/teoria/01_ec2_y_desarrollo_remoto.md) | EC2, SSH y SCP, VS Code remoto, cron, variables de entorno y FastAPI en EC2 |
| [`02_s3_y_streamlit.md`](docs/teoria/02_s3_y_streamlit.md) | S3 y aplicaciones de datos con Streamlit |
| [`03_lambda_y_contenedores.md`](docs/teoria/03_lambda_y_contenedores.md) | Lambda, disparadores, Docker, ECR y ECS Express Mode |
| [`04_devops_y_terraform.md`](docs/teoria/04_devops_y_terraform.md) | Tests, GitHub Actions, despliegue con OIDC y Terraform |
| [`05_datos_y_documentos.md`](docs/teoria/05_datos_y_documentos.md) | DynamoDB, Athena, Textract y el proyecto final del curso |
| [`06_piezas_de_la_practica.md`](docs/teoria/06_piezas_de_la_practica.md) | Lo que el curso no cubre: KID y PRIIPs, scraping, Bedrock y Aurora con Data API |
| [`07_glosario.md`](docs/teoria/07_glosario.md) · [`COBERTURA.md`](docs/teoria/COBERTURA.md) | Términos, y qué tramo de cada fuente está en qué documento |

</details>

El material de clase no se versiona: quien lo necesite lo copia en `docs/raw/`.

## Estado

- [x] Estructura: paquete común, API, aplicación, Terraform, workflows y tests
- [x] Taller 1: captura de las tres gestoras (68 KID), cuenta de AWS, bootstrap y variables del repositorio
- [x] Extracción con Bedrock (Kimi K3.1): 170/170 en la referencia y 680/680 evidencias
- [x] Taller 2: despliegue en AWS con los 68 KID cargados, API en Lambda y aplicación en S3 + CloudFront
- [x] Mejoras (01/12/2026): API ampliada, buscador en lenguaje natural, interfaz en seis páginas y aviso por SNS
- [x] Presentación y guía de la exposición ([`results/presentacion/`](results/presentacion/))
- [x] Taller 3: exposición con demo en directo
- [x] Lote semanal: despierta Aurora al empezar y espera hasta 5 minutos (arreglo del fallo del 30/11/2026)
- [ ] Aviso por correo: el tema de SNS funcionaba, pero `ALERTAS_EMAILS` no llegó a configurarse
- [x] Infraestructura de AWS retirada el 14/12/2026: gasto 0 $ ([Despliegue retirado](#despliegue-retirado))

## Licencia

[MIT](LICENSE).
