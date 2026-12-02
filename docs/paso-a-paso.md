# Paso a paso: cómo se arma este proyecto de 0 a 100

Guía para reconstruir el proyecto desde una carpeta vacía, en el mismo orden lógico en que se armó. Cada paso dice qué archivo se crea, por qué, qué comando se corre y qué salida esperar.

Hay dos partes:

- **Parte 1, lo original (Tsoft, mayo de 2023):** proyecto Gradle, escenarios Cucumber, Selenium con Page Object, reportes, `Jenkinsfile` e importación a Xray. Son los commits de 2023 del historial.
- **Parte 2, lo agregado más tarde:** credenciales fuera del repo, README, CI en GitHub Actions, `loadReport.sh` endurecido con su prueba y la página. Son los commits posteriores; en el código están marcados con «Más tarde».

## Requisitos

| Qué instalar | Para qué |
|---|---|
| **JDK 17** (en CI, Eclipse Temurin 17) | Compilar y correr las pruebas. El wrapper usa Gradle 8.0, que no corre con Java 21 |
| **Google Chrome** | El navegador que maneja Selenium. No hace falta bajar chromedriver: lo resuelve WebDriverManager |
| **Git** | Clonar y versionar |
| Gradle | **No hace falta instalarlo:** `gradlew` / `gradlew.bat` bajan Gradle 8.0. Sólo el Jenkins de 2023 usaba un Gradle 7.6 instalado como herramienta |
| Para Xray (opcional) | Un sitio de Jira Cloud con Xray Cloud, un *client id* y *client secret* de la API de Xray, un token de API de Jira, y `bash`, `curl`, `jq` y `base64` |
| Para Jenkins (opcional) | Un Jenkins con el plugin de Pipeline y una herramienta Gradle llamada exactamente `gradle-7.6` (la pide el `Jenkinsfile`) |
| Para el CI y la página | Un repo en GitHub con Actions y Pages |

---

## Parte 1: lo original (mayo de 2023)

### Paso 1. Proyecto Gradle vacío

Archivos: `settings.gradle`, `build.gradle` (con `plugins { id 'java' }` y `repositories { mavenCentral() }`), `gradlew`, `gradlew.bat`, `gradle/wrapper/` y `.gitignore`.

- **Por qué primero:** todo lo demás (dependencias, tareas, CI) cuelga de Gradle. El wrapper fija la versión (`gradle-wrapper.properties` apunta a `gradle-8.0-bin.zip`) para que cualquiera corra lo mismo sin instalar Gradle.
- **`.gitignore`:** `.idea`, `build/`, `.gradle/`, `results/` (reportes de cada corrida), `test-output/` y `log.txt` (ahí escribía el pipeline la respuesta de Xray, ver paso 11).
- **Comando para reconstruirlo** con un Gradle instalado: `gradle wrapper --gradle-version 8.0`. Después:
  ```bash
  ./gradlew --version        # Windows: .\gradlew.bat --version
  ```
  Salida esperada: la primera vez baja la distribución y muestra `Gradle 8.0`.

### Paso 2. Dependencias

En `build.gradle`:

| Dependencia | Para qué |
|---|---|
| `cucumber-java`, `cucumber-junit`, `cucumber-picocontainer` 7.11.2 | Ejecutar Gherkin, el runner JUnit 4 y la fábrica de objetos de steps y hooks |
| `selenium-java` 4.8.0 | Manejar Chrome |
| `webdrivermanager` | Bajar el chromedriver que corresponde al Chrome instalado. En 2023 era la 5.3.2; más tarde se subió a 5.9.3 (ver «Errores en el camino») |
| `extentreports` 5.0.9 + `extentreports-cucumber7-adapter` 1.9.2 | Reporte HTML y PDF con capturas |
| `junit-jupiter` 5.8.1 | Declarado con `useJUnitPlatform()`; no hay pruebas Jupiter |

```bash
./gradlew compileTestJava
```
Salida esperada (cuando ya haya código en `src/test/java`): `BUILD SUCCESSFUL`.

### Paso 3. Los escenarios en Gherkin (primero el comportamiento)

Archivo: `src/test/resources/features/TsoftPage.feature`.

- **Por qué antes que el código:** es BDD. Se escribe qué hace el usuario en el sitio público de Tsoft y después se implementa cada frase.
- Tres escenarios: ADN TSOFT (abrir y cerrar un video), SOLUCIONES → Business System Teams → Development Assessment, y EVENTOS → webinar «DevOps de alta performance» → volver.
- **Tags:** cada escenario lleva la clave de su Test en Xray (`@TEST_XRAY1-42`, `-43`, `-44`) y la del Test Plan (`@TESTPLAN_XRAY1-41`). Para reconstruirlo hay que crear antes esos issues en el proyecto de Jira con Xray y usar sus claves.
- Los tres `Given` dicen «TSOFT», «TSOFT2» y «TSOFT3» porque cada clase de steps define el suyo y Cucumber no acepta dos definiciones con el mismo texto.
- En 2023 el segundo escenario se llamaba primero «Colapsar lista en apartado "SOLUCIONES"» y se cambió a «Clickear seccion "SOLUCIONES"».

### Paso 4. El navegador: `DriverManager`

Archivo: `src/test/java/baseconfig/DriverManager.java`.

- `WebDriverManager.chromedriver().setup()` resuelve el driver; Chrome arranca con `--headless`, `--no-sandbox`, `--disable-dev-shm-usage`, `--disable-gpu`, `--remote-allow-origins=*`, `--ignore-ssl-errors=yes` y `--window-size=1920,1200`, más una espera implícita de 5 segundos.
- **Por qué así:** headless y esas opciones son las que necesita un servidor sin pantalla (el agente de Jenkins). El tamaño de ventana fijo hace que el sitio muestre el menú de escritorio.
- El driver es un `static` que heredan las clases de steps.
- En el historial de 2023 se ve la prueba y error: primero headless sólo si el sistema era Linux, después headless siempre, y se agregó el `--window-size`.

### Paso 5. Acciones comunes: `SeleniumBase`

Archivo: `src/test/java/baseconfig/SeleniumBase.java`.

Esperas explícitas (`presenceOfElementLocated`, `elementToBeClickable`), `clickear` (espera, hace clic y falla con `assertTrue` si no pudo), `obtenerTexto` y `clickearSeccion`, que comprueba que el texto del enlace sea el esperado antes de hacer clic. **Por qué:** que los Page Objects no repitan esperas ni manejo de errores.

### Paso 6. Page Objects

Archivos en `src/test/java/pages/`: `TsoftHomePage` (URL de la home y los enlaces del menú), `TsoftADNTsoftPage`, `TsoftSolucionesPage` (agregada en un commit posterior de 2023), `TsoftSolucionesBusinessPage`, `TsoftEventosPage` y `TsoftWebinarPage`.

**Por qué:** una clase por pantalla con sus localizadores (XPath) y acciones; si el sitio cambia, se toca una sola clase.

### Paso 7. Steps

Archivos: `src/test/java/steps/TsoftADNVideoSteps.java`, `SolucionesClickDevelopmentAssessmentSteps.java`, `EventosClickDevopsSteps.java`.

Cada clase hereda de `DriverManager`, crea sus páginas en el `Given` e implementa las frases del `.feature` llamando a esas páginas. Además comprueba la URL después de entrar a cada sección (`assertEquals` contra `https://www.tsoftglobal.com/...`).

### Paso 8. Hooks y evidencia

Archivos: `src/test/java/steps/Hooks.java`, `src/test/resources/extent.properties`, `src/test/resources/extent-config.xml`.

- `@Before` abre Chrome, `@After` lo cierra y `@AfterStep` adjunta una captura después de cada paso.
- `extent.properties` activa el reporte Spark en `results/` y el PDF en `results/reporteQA.pdf`, con capturas en `results/screenshots/`; `extent-config.xml` da tema y título al HTML.
- **Por qué:** cada corrida deja evidencia auditable, y el PDF es lo que después se adjunta en Jira.

### Paso 9. Tareas de Gradle para correr por tag

En `build.gradle`:

- `runWithCucumber` (`JavaExec` sobre `io.cucumber.core.cli.Main`): toma `-P tags=...`, le suma siempre `and not @Ignore`, usa los plugins `pretty`, el adaptador de Extent y `json:results/Cucumber.json`.
- `runBaseRunner`: corre `runner.BaseRunner` (JUnit 4 con `@CucumberOptions`). Es una alternativa; el camino principal es `runWithCucumber`.

```bash
./gradlew runWithCucumber -P tags='@TESTPLAN_XRAY1-41'      # todo el plan
./gradlew runWithCucumber -P tags='@TEST_XRAY1-42'          # un solo caso
```
```powershell
.\gradlew.bat runWithCucumber -P tags=@TESTPLAN_XRAY1-41    # Windows (sin comillas simples)
```

Salida esperada **hoy** (es la que registra el CI): Chrome arranca (`Starting ChromeDriver ...`), y al final
```
3 Scenarios (3 failed)
12 Steps (3 failed, 6 skipped, 3 passed)
BUILD FAILED
```
con código de salida 1: los tres escenarios abren la home y fallan en el paso 2 porque el sitio de Tsoft cambió desde 2023. Igual quedan `results/Cucumber.json`, `results/reporteQA.pdf`, el HTML y las capturas.

### Paso 10. Datos de la Test Execution: `info.json`

Proyecto de Jira (`fields.project.key` `XRAY1` y su `id` numérico), resumen, tipo `Test Execution` y `xrayFields.testPlanKey`. En 2023 empezó apuntando a `XRAY1-11` y se cambió a `XRAY1-41`. **Por qué:** con esto Xray crea la ejecución dentro del plan correcto.

### Paso 11. Importar a Xray y adjuntar el PDF (versión de 2023)

Archivos: `loadReport.sh` y el tercer stage del `Jenkinsfile`, que tenía los mismos comandos copiados.

1. `POST https://xray.cloud.getxray.app/api/v2/authenticate` con `cloud_auth.json` → devuelve el token entre comillas (se sacan con `tr -d '"'`).
2. `POST .../api/v2/import/execution/cucumber/multipart` con `info.json` y `results/Cucumber.json` → Xray crea la Test Execution y responde un JSON con su `key`; se guardaba en `log.txt`.
3. La clave se sacaba con `grep "XRAY1-" log.txt | cut -d '"' -f 8`.
4. `POST <sitio>/rest/api/3/issue/<clave>/attachments` con `X-Atlassian-Token: no-check`, autenticación Basic leída de `jira_token.txt` y el PDF.

Las debilidades de esa versión (credenciales versionadas, `curl -k`/`--insecure`, clave atada a `XRAY1-` y sin cortar ante errores) se corrigieron más tarde: pasos 13 y 16.

### Paso 12. Pipeline de Jenkins

Archivo: `Jenkinsfile` (declarativo).

- Parámetro `tag`, herramienta `gradle 'gradle-7.6'` y tres stages: `git` (clona `main`), `gradle` (`gradle runWithCucumber -P tags=${tag}`) e importación a Xray.
- **En Jenkins:** crear un job de tipo Pipeline con este `Jenkinsfile`, configurar la herramienta Gradle `gradle-7.6` y lanzarlo con «Build with Parameters», por ejemplo `tag` = `@TESTPLAN_XRAY1-41`.
- En 2023 la URL del `git` apuntó primero a otro repo (`AutomatizacionGradleJenkins`), la rama pasó de `main` a `master` y volvió a `main`, y al final quedó en `DesafioAutomatizacionJenkinsXray`, el nombre anterior de este repo (GitHub redirige).
- Hoy las credenciales no están en el repo, así que el stage de Xray necesita `cloud_auth.json` y `jira_token.txt` en el workspace; la mejora propuesta es `withCredentials` (ver «Qué mejoraría» en el README).

---

## Parte 2: lo agregado más tarde

### Paso 13. Credenciales fuera del repo

- En 2023 `cloud_auth.json` y `jira_token.txt` estaban versionados y el `curl` a Jira llevaba una cookie. Más tarde se reescribió el historial con `git filter-branch` para sacarlos de cada commit y cambiar la URL del sitio de Jira por `tu-sitio.atlassian.net`. Reescribir el historial no vuelve secreto lo que ya se publicó: esas credenciales se dan por expuestas y ya se avisó a Tsoft para que las rote.
- Se agregaron `cloud_auth.json` y `jira_token.txt` al `.gitignore` y una plantilla, `cloud_auth.example.json`.
- Para usarlo:
  ```bash
  cp cloud_auth.example.json cloud_auth.json          # completar client_id y client_secret
  echo -n 'usuario@dominio:token-de-api' | base64 > jira_token.txt
  ```

### Paso 14. README

`README.md` con el flujo (Mermaid), qué hace cada archivo, inicio rápido, herramientas, qué salió mal y qué mejoraría.

### Paso 15. CI en GitHub Actions

Archivo: `.github/workflows/ci.yml`. Se armó en varias vueltas:

1. Un job que compila con Gradle y corre los escenarios headless con Java 17 (`actions/setup-java`, `cache: gradle`) y guarda `results/` como artefacto.
2. Subir WebDriverManager a 5.9.3 para que el runner consiga chromedriver (ver errores).
3. Marcar `gradlew` como ejecutable en Git (por ejemplo, `git update-index --chmod=+x gradlew`) para que `./gradlew` funcione en Linux.
4. Matriz `ubuntu-24.04` / `windows-2025`: corre el comando exacto del inicio rápido (`gradlew` y `gradlew.bat`) y guarda el código de salida de Gradle en `GRADLE_EXIT`.
5. `ci/evidencia.py`: lee `results/Cucumber.json`, compara cada escenario con la tabla `ESPERADO` (hoy, «failed at step 2» en los tres) y el error con la tabla `MOTIVO` (timeout en SOLUCIONES, texto vacío en ADN TSOFT y EVENTOS), escribe la tabla en el resumen de la corrida y `results/evidencia-<SO>.json`, y sale con 1 si algo no coincide. Así el verde significa «terminó exactamente como dice el README».

Además: `permissions: contents: read`, acciones fijadas por SHA, `gradle-wrapper.jar` validado con `gradle/actions/wrapper-validation` y `distributionSha256Sum` en `gradle-wrapper.properties`, `persist-credentials: false` y `workflow_dispatch` con un input `tags` para correr otro caso a mano.

Cómo se prueba: hacer push a `main` y mirar la corrida.
```bash
gh run list -L 1
gh run watch <id> --exit-status
```
Salida esperada: los dos jobs de `escenarios` y `pagina` en verde, y en el resumen «Coincide con el README.»

### Paso 16. `loadReport.sh` endurecido y probado sin Jira

- `loadReport.sh` pasó a `set -euo pipefail`, `curl -sSf` sin `-k` (TLS verificado), la clave se lee con `jq -er .key` (sirve para cualquier proyecto) y la URL de Jira viene de `JIRA_URL`. El `Jenkinsfile` ahora sólo llama a `bash loadReport.sh`.
  ```bash
  JIRA_URL=https://tu-sitio.atlassian.net bash loadReport.sh
  ```
  Salida esperada con una cuenta real: `PDF adjuntado a <clave>`.
- `ci/prueba-loadReport.sh` lo prueba con un `curl` falso que responde como Xray: el PDF tiene que ir a la clave devuelta aunque sea de otro proyecto (`PROJ-7`), ninguna llamada puede usar `-k`, los tokens tienen que ir por stdin (`curl -H @-`) y no como argumentos y, si Xray no devuelve clave, el script tiene que cortar sin llamar a Jira.
  ```bash
  bash ci/prueba-loadReport.sh
  ```
  Salida esperada: `loadReport.sh: OK`. Corre en el job de Linux.

### Paso 17. Página del proyecto

- Archivo: `site/index.html`, en inglés, sin frameworks: diagrama SVG del flujo y un script que muestra los `evidencia-*.json` publicados al lado.
- Primero se publicó con un workflow aparte (`pages.yml`); después se reemplazó por el job `pagina` de `ci.yml`, que corre sólo en `main`, baja los `evidencia-*` de esa misma corrida, los suma a `site/` y publica con `upload-pages-artifact` y `deploy-pages` (con `pages: write` e `id-token: write` sólo en ese job).
- En GitHub: Settings → Pages → Source: **GitHub Actions**.
- Cómo se prueba:
  ```bash
  curl -s -o /dev/null -w '%{http_code}
' https://reyalejandro.github.io/cucumber-gradle-jenkins-xray/
  ```
  Salida esperada: `200`.

---

## Errores en el camino

Tomados de «Qué salió mal» del README:

| Síntoma | Causa | Arreglo |
|---|---|---|
| Credenciales en el repo (2023) | `cloud_auth.json`, `jira_token.txt` y una cookie versionados | Historial reescrito, `.gitignore` y plantilla (paso 13) |
| Primera corrida en Actions: `Could not find` en todas las dependencias | Problema pasajero de Maven Central | Relanzar la misma corrida, sin cambios |
| `This version of ChromeDriver only supports Chrome version 114` | WebDriverManager 5.3.2 no conoce *Chrome for Testing*, donde se publican los drivers desde Chrome 115 | WebDriverManager 5.9.3 |
| Los tres escenarios fallan en el paso 2 | El sitio cambió: `SOLUCIONES` ya no está en el menú (timeout) y en `ADN TSOFT` y `EVENTOS` el primer `<a>` del XPath devuelve texto vacío | No se reescribieron las pruebas de 2023; `ci/evidencia.py` verifica que fallen exactamente así |
| Badge verde aunque Gradle saliera con 1 | El job tenía `continue-on-error` | Se sacó y se compara con lo documentado (paso 15) |
| `NullPointerException` en `@After` cuando Chrome no arrancaba | `closeDriver` no controla que el driver exista | Anotado en «Qué mejoraría» |
| `./gradlew` no se podía ejecutar en Linux y macOS | `gradlew` venía de Windows con modo 644 | Bit ejecutable en Git |

## Resumen en una línea por paso

1. Proyecto Gradle con wrapper 8.0 y `.gitignore`.
2. Dependencias: Cucumber, Selenium, WebDriverManager, Extent, JUnit.
3. Escenarios en Gherkin con tags de Xray.
4. `DriverManager`: Chrome headless listo para servidores.
5. `SeleniumBase`: esperas, clics y lecturas comunes.
6. Page Objects, una clase por pantalla.
7. Steps que llaman a las páginas y comprueban URLs.
8. Hooks y Extent: captura por paso, HTML y PDF.
9. Tareas `runWithCucumber` (por tag) y `runBaseRunner`.
10. `info.json` con proyecto y Test Plan.
11. Importación a Xray y adjunto del PDF en Jira (versión de 2023).
12. `Jenkinsfile` con parámetro `tag`.
13. Más tarde: credenciales fuera del repo y plantilla.
14. Más tarde: README.
15. Más tarde: CI en Linux y Windows comparado con el README.
16. Más tarde: `loadReport.sh` endurecido y su prueba con `curl` falso.
17. Más tarde: página en GitHub Pages con la evidencia del CI.
