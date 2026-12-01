# Pruebas automatizadas con Cucumber, Jenkins y Xray Cloud

Desafío de automatización de Tsoft (mayo de 2023). Pruebas de interfaz con Selenium y Cucumber sobre el sitio público de Tsoft, ejecutadas desde Jenkins por tag, con los resultados cargados en Jira Xray Cloud por API y el reporte PDF adjunto a la ejecución.

> **English summary.** Test automation challenge (May 2023): Selenium 4 + Cucumber 7 (Gherkin, Page Object) built with Gradle, run from a parameterized Jenkins pipeline by tag in headless Chrome, with results imported into Jira Xray Cloud through its REST API and the PDF evidence report attached to the test execution.

## Flujo

```mermaid
flowchart LR
  P["Jenkins<br/>parámetro tag"] --> G["Gradle 7.6<br/>runWithCucumber -P tags"]
  G --> S["Selenium 4 + Cucumber 7<br/>Chrome headless"]
  S --> J["results/Cucumber.json"]
  S --> R["reporteQA.pdf<br/>captura por paso"]
  J --> X1["Xray Cloud API<br/>/authenticate"]
  X1 --> X2["/import/execution/cucumber/multipart<br/>Test Execution del plan"]
  X2 --> K["Clave del issue"]
  K --> A["Jira REST API<br/>adjunta el PDF"]
  R --> A
```

## Paso a paso

1. **Escenarios en Gherkin** ([`TsoftPage.feature`](src/test/resources/features/TsoftPage.feature)): cada uno lleva la etiqueta de su caso de prueba en Xray (`@TEST_XRAY1-42`) y la de su plan (`@TESTPLAN_XRAY1-41`), así se puede correr un caso o un plan entero.
2. **Page Object** ([`src/test/java/pages`](src/test/java/pages)) para cada pantalla y *steps* que las usan ([`src/test/java/steps`](src/test/java/steps)).
3. **Navegador para servidores** ([`DriverManager.java`](src/test/java/baseconfig/DriverManager.java)): WebDriverManager baja el driver y Chrome corre headless con `--no-sandbox` y `--disable-dev-shm-usage`, las opciones que necesita dentro de un contenedor o un agente de CI.
4. **Evidencia** ([`Hooks.java`](src/test/java/steps/Hooks.java)): después de cada paso se adjunta una captura al reporte; Extent Reports arma el PDF.
5. **Ejecución por tag** ([`build.gradle`](build.gradle)): la tarea `runWithCucumber` recibe `-P tags=...` y siempre excluye `@Ignore`; escribe `results/Cucumber.json`.
6. **Jenkins** ([`Jenkinsfile`](Jenkinsfile)): pipeline con un parámetro `tag`, Gradle 7.6 como herramienta configurada y tres stages: código, pruebas e importación a Xray.
7. **Integración con Xray Cloud por API** (también en [`loadReport.sh`](loadReport.sh)):
   - se autentica con el client id y el secret de la API (`/api/v2/authenticate`) y obtiene un token;
   - importa el `Cucumber.json` junto con [`info.json`](info.json), que indica el proyecto y el plan de pruebas, y Xray crea la **Test Execution**;
   - lee la clave del issue creado y adjunta el PDF con la API REST de Jira (`/rest/api/3/issue/{clave}/attachments`).

## Configuración

Las credenciales no están en el repo. Para correrlo:

```bash
cp cloud_auth.example.json cloud_auth.json   # client_id y client_secret de la API de Xray
echo -n 'usuario@dominio:token-de-api' | base64 > jira_token.txt
gradle runWithCucumber -P tags='@TESTPLAN_XRAY1-41'
```

Los dos archivos están en el `.gitignore`. En Jenkins conviene no usar archivos: ver abajo.

## Qué conocimientos DevOps muestra

- **Pipeline parametrizado:** quien lo lanza elige qué correr sin tocar el código.
- **Integración por API** de la CI con la herramienta de gestión de pruebas, encadenando dos APIs (Xray y Jira) con autenticación distinta.
- **Trazabilidad:** cada corrida queda en Jira como ejecución del plan, con su evidencia: lo que pide un banco para auditar un pase.
- **Pruebas preparadas para correr en CI:** navegador headless, driver automático y tags.
- **Build con Gradle** y tareas propias.

## Qué cambiaría hoy

Lo dejo como lo entregué en 2023. Con lo que sé hoy:

1. **Credenciales en Jenkins**, no en archivos del workspace, y sin `-k`/`--insecure` en `curl`:
   ```groovy
   withCredentials([usernamePassword(credentialsId: 'xray-api', usernameVariable: 'XRAY_ID', passwordVariable: 'XRAY_SECRET'),
                    string(credentialsId: 'jira-basic', variable: 'JIRA_BASIC')]) {
     sh '''
       token=$(curl -sf https://xray.cloud.getxray.app/api/v2/authenticate -H 'Content-Type: application/json' \
         -d "{\\"client_id\\":\\"$XRAY_ID\\",\\"client_secret\\":\\"$XRAY_SECRET\\"}" | tr -d '"')
       clave=$(curl -sf https://xray.cloud.getxray.app/api/v2/import/execution/cucumber/multipart \
         -H "Authorization: Bearer $token" -F info=@info.json -F results=@results/Cucumber.json | jq -r .key)
       curl -sf -X POST "https://tu-sitio.atlassian.net/rest/api/3/issue/$clave/attachments" \
         -H 'X-Atlassian-Token: no-check' -H "Authorization: Basic $JIRA_BASIC" -F file=@results/reporteQA.pdf
     '''
   }
   ```
2. **Leer el JSON con `jq`**, no con `grep` y `cut`, y cortar si alguna llamada falla (`curl -f`).
3. **Un error de `Hooks.java`:** hay un `;` después del `else if`, así que la captura se saca siempre, aunque la propiedad `evidence` diga lo contrario. Lo corregiría y lo cubriría con una prueba.
4. **`BaseRunner`** tiene mal escrito el nombre del adaptador de Extent (`ExtenerCucumberAdapter`); se usa la tarea de Gradle, pero lo arreglaría o lo borraría.
5. **Correr las pruebas en un contenedor** con Chrome, para no depender de lo que tenga instalado el agente, y guardar el PDF como artefacto del build.
