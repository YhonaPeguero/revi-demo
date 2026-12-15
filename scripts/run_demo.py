"""Genera la evidencia de la demo con un solo comando.

    uv run python scripts/run_demo.py

1. Corre la suite de pytest.
2. Envía cada documento de samples/ por HTTP a POST /revisiones de la API real.
3. Escribe evidencia/: reporte.md, las respuestas JSON y el resultado de pytest.

Usa el LLM real si REVI_LLM_MODEL está definido (y la API key del proveedor); si no, modo mock.
Sale con código 1 si falla un test o si una muestra no da el resultado esperado.
"""

import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from revi_demo.api import create_app

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"
OUT = ROOT / "evidencia"


def esperado(nombre: str) -> str | None:
    if nombre.endswith("_no_cumple"):
        return "con_observaciones"
    if nombre.endswith("_cumple"):
        return "sin_observaciones"
    return None


def correr_tests() -> dict:
    junit = OUT / "pytest.xml"
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", f"--junitxml={junit}"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    (OUT / "pytest.txt").write_text(proc.stdout + proc.stderr, encoding="utf-8")
    suite = ET.parse(junit).getroot().find("testsuite")
    total, fallas = int(suite.get("tests")), int(suite.get("failures")) + int(suite.get("errors"))
    return {
        "total": total,
        "fallas": fallas,
        "segundos": float(suite.get("time")),
        "ok": proc.returncode == 0,
    }


def revisar_muestras() -> tuple[str, list[dict]]:
    resultados = []
    with TestClient(create_app()) as client:
        modo = client.get("/salud").json()["modo_llm"]
        for archivo in sorted(SAMPLES.glob("*.md")):
            payload = {
                "expediente": archivo.stem,
                "titulo": archivo.name,
                "contenido": archivo.read_text(encoding="utf-8"),
            }
            resp = client.post("/revisiones", json=payload)
            body = resp.json()
            (OUT / "respuestas" / f"{archivo.stem}.json").write_text(
                json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            obtenido = (
                body["acta"]["resultado"] if resp.status_code == 200 else f"HTTP {resp.status_code}"
            )
            exp = esperado(archivo.stem)
            resultados.append(
                {
                    "muestra": archivo.name,
                    "esperado": exp,
                    "obtenido": obtenido,
                    "ok": exp is None or exp == obtenido,
                    "body": body,
                }
            )
    return modo, resultados


def reporte(tests: dict, modo: str, muestras: list[dict]) -> tuple[str, bool]:
    ok = tests["ok"] and all(m["ok"] for m in muestras)
    fecha = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    lineas = [
        "# Evidencia de la demo",
        "",
        f"- **Resultado general:** {'OK' if ok else 'FALLÓ'}",
        f"- **Fecha:** {fecha}",
        f"- **Modo LLM:** {modo}",
        f"- **Tests:** {tests['total'] - tests['fallas']}/{tests['total']} pasan ({tests['segundos']:.2f} s)",
        "",
        "## Muestras",
        "",
        "| Muestra | Esperado | Obtenido | OK |",
        "|---|---|---|---|",
    ]
    lineas += [
        f"| {m['muestra']} | {m['esperado'] or 'n/a'} | {m['obtenido']} | {'sí' if m['ok'] else 'no'} |"
        for m in muestras
    ]
    for m in muestras:
        acta = m["body"].get("acta")
        if not acta:
            continue
        lineas += ["", f"## {m['muestra']}", ""]
        hallazgos = m["body"]["hallazgos"]
        if hallazgos:
            lineas += [
                "| Recinto | Requisito | Medido (m) | Mínimo (m) | Artículo |",
                "|---|---|---|---|---|",
            ]
            lineas += [
                f"| {h['recinto']} | {h['requisito']} | {h['valor_medido_m']:.2f} | {h['minimo_exigido_m']:.2f} | {h['articulo']} |"
                for h in hallazgos
            ]
            lineas.append("")
        lineas += ["```", acta["texto"], "```"]
    return "\n".join(lineas) + "\n", ok


def main() -> int:
    (OUT / "respuestas").mkdir(parents=True, exist_ok=True)
    tests = correr_tests()
    modo, muestras = revisar_muestras()
    texto, ok = reporte(tests, modo, muestras)
    (OUT / "reporte.md").write_text(texto, encoding="utf-8")
    if summary := os.getenv("GITHUB_STEP_SUMMARY"):
        Path(summary).write_text(texto, encoding="utf-8")
    print(texto)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
