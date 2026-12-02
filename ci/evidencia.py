"""Compara el resultado de cada escenario (results/Cucumber.json) con el que documenta el README.

Escribe la tabla en el resumen de la corrida y results/evidencia-<SO>.json, que el job de Pages
publica para que la página muestre la última corrida real. Sale con 1 si no hay resultados, si
algún escenario no coincide con ESPERADO o si el código de salida de Gradle no es coherente.
Corre en el job «sitio-en-vivo», que es una observación: su falla no pone main en rojo.
Uso: GRADLE_EXIT=<código> python3 ci/evidencia.py
"""
import json
import os
import sys

# Lo que dice el README en «Qué salió mal»: el sitio de Tsoft cambió desde el código original y los tres
# escenarios abren la home (paso 1) y fallan en el paso 2: SOLUCIONES por timeout y ADN TSOFT y
# EVENTOS porque el link se lee vacío. Si cambia el paso o el motivo, el job «sitio-en-vivo» falla
# (y la página lo muestra) hasta actualizar el README, la página y estas tablas.
ESPERADO = {
    "@TEST_XRAY1-42": "failed at step 2",
    "@TEST_XRAY1-43": "failed at step 2",
    "@TEST_XRAY1-44": "failed at step 2",
}
MOTIVO = {  # fragmento de la primera línea del error
    "@TEST_XRAY1-42": "expected:<[]> but was:<[ADN TSOFT]>",
    "@TEST_XRAY1-43": "TimeoutException: Expected condition failed: waiting for presence of element "
                      "located by: By.xpath: //a[text()='SOLUCIONES']",
    "@TEST_XRAY1-44": "expected:<[]> but was:<[EVENTOS]>",
}

env = os.environ.get
gradle_exit = int(env("GRADLE_EXIT", "-1"))
try:
    features = json.load(open("results/Cucumber.json", encoding="utf-8"))
except (FileNotFoundError, json.JSONDecodeError):
    features = []

scenarios = []
for feature in features:
    for e in feature.get("elements", []):
        if e.get("type") != "scenario":
            continue
        tag = next((t["name"] for t in e.get("tags", []) if t["name"].startswith("@TEST_")), "")
        bad = next(((i, s["result"]) for i, s in enumerate(e.get("steps", []), 1)
                    if s["result"]["status"] != "passed"), None)
        result = "passed" if bad is None else f"{bad[1]['status']} at step {bad[0]}"
        error = ((bad[1].get("error_message") or "").splitlines() or [""])[0][:240] if bad else ""
        scenarios.append({"tag": tag, "scenario": e["name"], "result": result,
                          "expected": ESPERADO.get(tag, "not documented"), "error": error})

problems = []
if not scenarios:
    problems.append("results/Cucumber.json missing or empty (build failed or no scenario matched the tags)")
problems += [f"{s['tag']}: got '{s['result']}', README documents '{s['expected']}'"
             for s in scenarios if s["result"] != s["expected"]]
problems += [f"{s['tag']}: error '{s['error']}' lacks the documented reason '{MOTIVO[s['tag']]}'"
             for s in scenarios if s["tag"] in MOTIVO and MOTIVO[s["tag"]] not in s["error"]]
if scenarios and (gradle_exit == 0) != all(s["result"] == "passed" for s in scenarios):
    problems.append(f"Gradle exit code {gradle_exit} does not match the scenario results")

osname = env("RUNNER_OS", "local")
evidence = {
    "os": osname,
    "run_number": env("GITHUB_RUN_NUMBER", ""),
    "run_url": f"{env('GITHUB_SERVER_URL', '')}/{env('GITHUB_REPOSITORY', '')}/actions/runs/{env('GITHUB_RUN_ID', '')}",
    "commit": env("GITHUB_SHA", "")[:7],
    "tags": env("TAGS", ""),
    "gradle_exit": gradle_exit,
    "passed": sum(s["result"] == "passed" for s in scenarios),
    "total": len(scenarios),
    "matches_readme": not problems,
    "problems": problems,
    "scenarios": scenarios,
}
os.makedirs("results", exist_ok=True)
with open(f"results/evidencia-{osname}.json", "w", encoding="utf-8") as f:
    json.dump(evidence, f, ensure_ascii=False, indent=1)

cell = lambda v: str(v).replace("|", "\\|")
lines = [f"### Escenarios ({osname}): {evidence['passed']}/{evidence['total']} pasan, Gradle salió con {gradle_exit}",
         "", "| Tag Xray | Escenario | Resultado | Documentado | Error |", "|---|---|---|---|---|"]
lines += [f"| {s['tag']} | {cell(s['scenario'])} | {s['result']} | {s['expected']} | {cell(s['error'])} |" for s in scenarios]
lines += ["", "Coincide con el README." if not problems else "**No coincide con el README:** " + "; ".join(problems)]
summary = env("GITHUB_STEP_SUMMARY")
print("\n".join(lines), file=open(summary, "a", encoding="utf-8") if summary else sys.stdout)
sys.exit(1 if problems else 0)
