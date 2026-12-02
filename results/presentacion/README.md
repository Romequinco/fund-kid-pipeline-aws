# Presentación del taller 3

| Fichero | Qué es |
|---|---|
| [`presentacion.pdf`](presentacion.pdf) | 8 diapositivas para 5 minutos con la demo dentro (la última, conclusiones) y 4 anexos para las preguntas. |
| [`guia.pdf`](guia.pdf) | Guía de la exposición en 3 páginas: qué cuenta cada diapositiva en palabras sencillas, glosario y preguntas probables. |

Colores con significado fijo: ámbar = camino de los datos y lo que elegimos; azul, coral y verde = Bestinver, Cobas y
Azvalor; rosa = error. Todas las cifras salen del README, de `docs/DECISIONES.md` y de `data/`.

## Guion (≈ 5 min)

| # | Diapositiva | Quién | Qué se dice | Tiempo |
|---|---|---|---|---|
| 1 | Portada | Óscar | Qué es un KID y qué hemos montado: los 68 KID de 3 gestoras, colocados por su SRI. | 0:20 |
| 2 | Mapa | Óscar | Recorrido de izquierda a derecha. El lote escribe; la web solo lee de la API. Sin claves: OIDC. | 0:40 |
| 3 | Captura | Fernando | Peticiones condicionales y SHA-256: la 3.ª captura no bajó nada. Solo se paga lo nuevo. | 0:35 |
| 4 | Evidencias | Fernando | Kimi cita primero la frase y luego da el valor; se comprueba que la frase está y cuadra. | 0:35 |
| 5 | Precisión | Fernando | 170/170 en los 17 KID revisados a mano; Nova falla 11. Las reglas aciertan porque se escribieron sobre esos KID. | 0:30 |
| 6 | Coste | Daniel | El mismo `dashboard.py` en el navegador: ~0 $ frente a ~80 $ de ECS Express. Coste: ~40 s la primera vez. | 0:30 |
| 7 | Demo | Daniel | Los 4 pasos en la app desplegada. | 1:30 |
| 8 | Conclusiones | Daniel | 68 KID frente a 15 del mínimo, 170/170, ~1-2 $ al mes y 0 claves; lo siguiente. | 0:20 |

## Antes de la demo

- Abrir la aplicación unos minutos antes: la primera carga tarda ~40 s (Pyodide y Aurora en pausa).
- Entrar siempre por la portada. Abrir `/ficha?isin=…` directamente en CloudFront da 403.
- La lista de fondos del buscador puede cambiar entre llamadas (Kimi no admite `temperature`); el filtro de gastos sale igual.

## Regenerar

Desde la raíz del repositorio. Las figuras de precisión y capturas leen `data/`, que no se versiona.

```powershell
.\.venv\Scripts\python.exe results/presentacion/figuras_datos.py   # precisión, capturas y portada
.\.venv\Scripts\python.exe results/presentacion/mapa.py            # mapa y sus variantes, coste, BD, buscador
.\.venv\Scripts\python.exe results/presentacion/build.py results/presentacion
```

`build.py` imprime `presentacion.pdf` con Chrome sin interfaz y deja las miniaturas en `png/` (no se versionan). La guía
usa esas miniaturas, así que se imprime después:

```powershell
& "C:\Program Files\Google\Chrome\Application\chrome.exe" --headless=new --no-pdf-header-footer --allow-file-access-from-files --print-to-pdf="$PWD\results\presentacion\guia.pdf" "$PWD\results\presentacion\guia\guia.html"
```
