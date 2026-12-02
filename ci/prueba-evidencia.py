"""Prueba ci/evidencia.py con un Cucumber.json armado a mano, sin Gradle ni Chrome.
1) Los tres escenarios fallan en el paso 2 con el motivo documentado: sale 0 y el JSON publicado no lleva fechas.
2) SOLUCIONES falla en el paso 2 pero por otro motivo: tiene que salir 1.
Uso: python3 ci/prueba-evidencia.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile

script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evidencia.py")
MOTIVOS = {
    "@TEST_XRAY1-42": "org.junit.ComparisonFailure: expected:<[]> but was:<[ADN TSOFT]>",
    "@TEST_XRAY1-43": "org.openqa.selenium.TimeoutException: Expected condition failed: waiting for "
                      "presence of element located by: By.xpath: //a[text()='SOLUCIONES']",
    "@TEST_XRAY1-44": "org.junit.ComparisonFailure: expected:<[]> but was:<[EVENTOS]>",
}


def correr(motivos):
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(f"{tmp}/results")
        features = [{"elements": [{"type": "scenario", "name": tag, "tags": [{"name": tag}], "steps": [
            {"result": {"status": "passed"}},
            {"result": {"status": "failed", "error_message": msg + "\n\tat algo"}}]}
            for tag, msg in motivos.items()]}]
        json.dump(features, open(f"{tmp}/results/Cucumber.json", "w", encoding="utf-8"))
        env = {k: v for k, v in os.environ.items() if not k.startswith("GITHUB_")}
        env.update(GRADLE_EXIT="1", RUNNER_OS="prueba")
        code = subprocess.run([sys.executable, script], cwd=tmp, env=env, capture_output=True).returncode
        texto = open(f"{tmp}/results/evidencia-prueba.json", encoding="utf-8").read()
        return code, texto


code, texto = correr(MOTIVOS)
assert code == 0, "con los motivos documentados tendría que salir 0"
assert "date" not in json.loads(texto), "la evidencia publicada no lleva fecha"
assert not re.search(r"\d{4}-\d{2}-\d{2}|\d{2}:\d{2}", texto), "la evidencia publicada no lleva fechas ni horas"

code, _ = correr({**MOTIVOS, "@TEST_XRAY1-43": "java.lang.NullPointerException: driver"})
assert code == 1, "con un motivo de falla distinto del documentado evidencia.py tiene que salir con 1"
print("evidencia.py: OK")
