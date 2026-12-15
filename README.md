# Revi demo: revisor de expedientes contra la OGUC

[![CI](https://github.com/YhonaPeguero/revi-demo/actions/workflows/ci.yml/badge.svg)](https://github.com/YhonaPeguero/revi-demo/actions/workflows/ci.yml)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/YhonaPeguero/revi-demo/blob/main/demo.ipynb)

Un agente pequeño, en Python, que lee un documento de un expediente de edificación, verifica una norma concreta de la OGUC y devuelve observaciones estructuradas más un borrador de acta, en el estilo de lo que hace Norman en Revi para las DOM.

Stack: **FastAPI**, **LangGraph**, **Pydantic v2**, **pytest**. Corre sin API key (modo offline) y acepta cualquier LLM soportado por LangChain cambiando una variable de entorno.

## Qué verifica

**Artículo 4.1.1 de la OGUC**, altura mínima de los locales habitables:

- Altura de piso a cielo, en obra terminada: **2,30 m** mínimo.
- Altura libre bajo vigas o instalaciones horizontales: **2,00 m** mínimo.
- Excepción: áreas menores bajo techumbres inclinadas. El agente no la resuelve solo; la deja como punto a verificar por el revisor.

Fuentes: texto del artículo y su historia en el [Decreto 28 de 2015 (BCN)](https://www.bcn.cl/leychile/navegar?idNorma=1078876), que confirma que la cifra vigente es 2,30 m desde el DS 217 de 2002; los 2,00 m bajo vigas, en la cartilla de Informe Favorable del MINVU (sección 4.1, Condiciones de habitabilidad).

Elegí esta norma porque se puede verificar solo con datos del documento (el cuadro de recintos de las EETT) y porque es una observación típica en un acta real.

## Por qué se relaciona con Revi

Norman marca incumplimientos contra la norma y redacta el acta de observaciones. Esta demo reproduce ese flujo a escala mínima, con una decisión de diseño que me parece central para un producto así:

> **El modelo extrae los datos de los recintos.** La regla compara las alturas y una plantilla genera el incumplimiento, el fundamento y la corrección a partir de cada hallazgo. El artículo y las medidas del acta se pueden contrastar con el JSON sin otra llamada al modelo.

Una extracción errónea puede producir un hallazgo incorrecto. El revisor debe contrastar los datos con el expediente original. Las pruebas verifican los dos tipos de altura y fallan si el grafo intenta delegar la redacción al modelo.

## Arquitectura

```mermaid
graph TD
    START([inicio]) --> extraer
    extraer["extraer<br/>cuadro de recintos (LLM o parser)"] --> verificar
    verificar["verificar<br/>regla Art. 4.1.1 (determinista)"] -.->|hay hallazgos| redactar
    verificar -.->|sin hallazgos| acta
    redactar["redactar<br/>plantilla por hallazgo"] --> acta
    acta["acta<br/>borrador del acta (determinista)"] --> END([fin])
```

```
src/revi_demo/
  models.py           Modelos Pydantic del dominio (Recinto, Hallazgo, Observacion, Acta)
  rules/oguc_4_1_1.py Regla determinista, con el texto de la norma y sus fuentes
  extraction.py       Parser del cuadro de recintos (modo offline)
  llm.py              Puerto LLMBackend y dos adaptadores: MockLLM y LangChainLLM
  redaccion.py        Plantillas deterministas para las observaciones
  graph.py            Grafo LangGraph de 4 nodos con salto condicional
  api.py              FastAPI: POST /revisiones, GET /salud
  config.py           Configuración por variables de entorno
samples/              Una EETT que cumple y una que no
scripts/run_demo.py   Genera la evidencia (tests + revisión de las muestras)
tests/                Pruebas de regla, extracción, grafo y API
```

Cada regla nueva es un módulo en `rules/` con una función `evaluar(recintos) -> ResultadoRegla`. El grafo no cambia.

## Cómo correrlo

Con [uv](https://docs.astral.sh/uv/):

```bash
uv sync
uv run pytest -q
uv run uvicorn revi_demo.api:app --reload
```

Con pip:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e . pytest httpx
pytest -q
uvicorn revi_demo.api:app --reload
```

La documentación interactiva queda en `http://localhost:8000/docs`.

### Evidencia automática

Un solo comando corre los tests, envía cada documento de `samples/` a `POST /revisiones` y compara el resultado con el esperado (`*_cumple` sin observaciones, `*_no_cumple` con observaciones):

```bash
uv run python scripts/run_demo.py
```

Deja en `evidencia/` un `reporte.md` (fecha, modo LLM, tests, veredicto por muestra, tabla de hallazgos y texto del acta), las respuestas JSON y el resultado de pytest. Termina con código 1 si algo falla. Si `REVI_LLM_MODEL` y la API key del proveedor están definidas, usa el LLM real; si no, el modo mock.

En cada push, GitHub Actions corre el mismo script, muestra el reporte en el resumen del job y sube `evidencia/` como artifact.

Sin instalar nada: el notebook `demo.ipynb` (botón **Open in Colab**) clona el repo, corre el mismo script y muestra el reporte. Si agregas `GOOGLE_API_KEY` en los Secretos de Colab, usa Gemini en lugar del modo mock.

Corrida histórica con LLM real, anterior al cambio de redacción (14/12/2026, `google_genai:gemini-3.6-flash`): 16/16 tests y las 2 muestras con el resultado esperado. Detectó el Dormitorio 2 a 2,25 m y el estar-comedor bajo viga a 1,95 m, y dejó el altillo bajo techumbre inclinada como punto a verificar.

### Con un LLM real

Por defecto corre en modo `mock`, sin API key. Para usar un modelo real:

```bash
uv sync --extra llm
uv pip install langchain-anthropic        # o langchain-openai, etc.
export ANTHROPIC_API_KEY=...
export REVI_LLM_MODEL="anthropic:<nombre-del-modelo>"
uv run uvicorn revi_demo.api:app
```

`REVI_LLM_MODEL` acepta el formato `proveedor:modelo` de `init_chat_model` de LangChain. En ese modo la extracción acepta texto libre, no solo tablas.

## Ejemplo

```bash
jq -Rs '{expediente: "DOM-2026-0142", titulo: "EETT Vivienda Los Aromos", contenido: .}' \
  samples/eett_no_cumple.md \
  | curl -s -X POST localhost:8000/revisiones -H 'Content-Type: application/json' -d @-
```

Respuesta en modo mock, sin API key (resumida):

```json
{
  "modo_llm": "mock",
  "hallazgos": [
    {"recinto": "Estar-comedor", "requisito": "altura_bajo_viga",
     "valor_medido_m": 1.95, "minimo_exigido_m": 2.0, "articulo": "Art. 4.1.1 OGUC"},
    {"recinto": "Dormitorio 2", "requisito": "altura_piso_cielo",
     "valor_medido_m": 2.25, "minimo_exigido_m": 2.3, "articulo": "Art. 4.1.1 OGUC"}
  ],
  "acta": {
    "resultado": "con_observaciones",
    "observaciones": [
      {
        "numero": 2,
        "recinto": "Dormitorio 2",
        "articulo": "Art. 4.1.1 OGUC",
        "incumplimiento": "El recinto Dormitorio 2 declara una altura de piso a cielo de 2,25 m, inferior al mínimo de 2,30 m.",
        "fundamento": "El Art. 4.1.1 OGUC exige para locales habitables una altura de piso a cielo mínima de 2,30 m.",
        "correccion": "Ajustar el proyecto para que la altura de piso a cielo del recinto Dormitorio 2 sea igual o superior a 2,30 m, o justificar su clasificación como local no habitable, y actualizar planos y EETT."
      }
    ],
    "advertencias": [
      "Estudio altillo: se declara bajo techumbre inclinada (excepción del Art. 4.1.1 OGUC). Verificar en planos que se trate de un área menor del recinto."
    ]
  }
}
```

El campo `acta.texto` trae el borrador listo para copiar:

```
ACTA DE OBSERVACIONES (borrador)
Expediente: DOM-2026-0142
Documento revisado: EETT Vivienda Los Aromos
Norma verificada: Art. 4.1.1 OGUC

1. Estar-comedor (Art. 4.1.1 OGUC)
   Incumplimiento: ... 1,95 m, inferior al mínimo de 2,00 m.
2. Dormitorio 2 (Art. 4.1.1 OGUC)
   Incumplimiento: ... 2,25 m, inferior al mínimo de 2,30 m.

Puntos a verificar por el revisor:
- Estudio altillo: se declara bajo techumbre inclinada ...
```

## Qué haría después

1. **OGUC completa en ChromaDB.** Indexar la OGUC y las circulares DDU por artículo, para que el nodo `redactar` cite el texto exacto recuperado y no una constante.
2. **Más reglas.** Las del Título 4 que se verifican con datos del expediente: superficies mínimas, anchos de escaleras y pasillos, carga de ocupación. Cada una como un módulo en `rules/`.
3. **Evals.** Un set de expedientes reales anonimizados con las observaciones que hizo la DOM, para medir precisión y cobertura de la extracción y de las reglas en cada cambio de prompt o de modelo.
4. **Revisión humana en el grafo.** Un `interrupt` de LangGraph antes de emitir el acta, para que el revisor apruebe o edite cada observación, con un checkpointer persistente.
5. **Observabilidad.** Trazas por nodo y eventos de producto (por ejemplo en PostHog) para saber qué observaciones acepta el revisor y cuáles descarta.

## Validación de entradas

En modo offline, usa una tabla como la de `samples/`. Indica el tipo de recinto (`habitable` o `no habitable`) y las alturas positivas en metros, con punto o coma decimal. Si no hay viga, deja la celda vacía o escribe `-`.

- Una fila incompleta o una altura inválida devuelve HTTP 422 con el número de fila de datos. Así se evita emitir un acta parcial.
- Si todos los recintos habitables requieren revisar la techumbre inclinada, el resultado es `no_evaluable`. El acta indica qué revisar.
- Si algunos recintos sí se pudieron evaluar, consulta también las advertencias del acta.

## Límites

- El modo offline solo lee el cuadro de recintos en formato tabla Markdown.
- Los tests y el CI corren en modo mock. El adaptador `LangChainLLM` está probado con Gemini 3.6 Flash desde Colab, no con otros proveedores.
- Los documentos de `samples/` son ficticios.
