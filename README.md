# Pruebas BDD con Cucumber, Gradle, Jenkins y Xray Cloud

[![CI](https://github.com/reyalejandro/cucumber-gradle-jenkins-xray/actions/workflows/ci.yml/badge.svg)](https://github.com/reyalejandro/cucumber-gradle-jenkins-xray/actions/workflows/ci.yml)
[![Página](https://img.shields.io/badge/página-GitHub%20Pages-blue)](https://reyalejandro.github.io/cucumber-gradle-jenkins-xray/)

> **English summary.** Test automation challenge I delivered at Tsoft in May 2023: UI tests written in Gherkin (Cucumber 7) on top of Selenium 4 with the Page Object pattern, built with Gradle, launched from a parameterized Jenkins pipeline by tag in headless Chrome, with the results imported into Jira Xray Cloud through its REST API and the PDF evidence report attached to the Test Execution through the Jira REST API. I later added a GitHub Actions workflow that compiles the project and runs the quick start on Linux and Windows against the public site; the site changed since 2023, so the scenarios now fail on step 2, and the CI checks that every scenario ends exactly as documented below and publishes that evidence on the project page. Project page (English): https://reyalejandro.github.io/cucumber-gradle-jenkins-xray/

Desafío de automatización de Tsoft (mayo de 2023). Los commits de 2023 conservan su código, con una excepción: más tarde reescribí ese historial para sacar las credenciales, así que ahí faltan `cloud_auth.json` y `jira_token.txt`, falta una cookie `atlassian.xsrf.token` que iba en el `curl` a Jira y la URL de mi sitio de Jira quedó como `tu-sitio.atlassian.net` (ver «Qué salió mal»). Lo que agregué después (CI, página, este README y una versión de dependencia) va en commits nuevos y está marcado.

## Qué resuelve

Un equipo de QA que lleva sus casos y planes de prueba en Jira con Xray necesita que cada corrida automática quede registrada ahí, con evidencia, sin cargar resultados a mano. Este proyecto:

- describe los casos en lenguaje de negocio (Gherkin) y los liga a los issues de Xray con tags (`@TEST_XRAY1-42`, `@TESTPLAN_XRAY1-41`);
- deja elegir desde Jenkins qué correr (un caso o el plan entero) con un parámetro;
- sube el resultado a Xray, que crea la **Test Execution** del plan, y le adjunta el PDF con una captura por paso.

## Flujo

```mermaid
flowchart LR
  P["Jenkins<br/>parámetro tag"] --> G["Gradle<br/>runWithCucumber -P tags"]
  G --> S["Selenium 4 + Cucumber 7<br/>Chrome headless"]
  S --> J["results/Cucumber.json"]
  S --> R["results/reporteQA.pdf<br/>captura por paso"]
  J --> X1["Xray Cloud API<br/>/authenticate"]
  X1 --> X2["/import/execution/cucumber/multipart<br/>Test Execution del plan"]
  X2 --> K["Clave del issue"]
  K --> A["Jira REST API<br/>adjunta el PDF"]
  R --> A
  G -. "después: GitHub Actions" .-> CI["compila + corre escenarios<br/>reporte como artefacto"]
```

## Paso a paso

Para reconstruir el proyecto de 0 a 100 (requisitos, orden de cada archivo, comandos y salidas esperadas), ver [`docs/paso-a-paso.md`](docs/paso-a-paso.md). Resumen de cómo funciona:

1. **Escenarios en Gherkin** ([`TsoftPage.feature`](src/test/resources/features/TsoftPage.feature)): tres escenarios sobre el sitio público de Tsoft. Cada uno lleva la etiqueta de su caso en Xray (`@TEST_XRAY1-42`, `-43`, `-44`) y la de su plan (`@TESTPLAN_XRAY1-41`), así se puede correr un caso o el plan entero.
2. **Page Object** ([`src/test/java/pages`](src/test/java/pages)): una clase por pantalla con sus localizadores; [`SeleniumBase`](src/test/java/baseconfig/SeleniumBase.java) concentra esperas explícitas, clics y lecturas. Los *steps* ([`src/test/java/steps`](src/test/java/steps)) sólo llaman a esas páginas.
3. **Navegador para servidores** ([`DriverManager.java`](src/test/java/baseconfig/DriverManager.java)): WebDriverManager baja el chromedriver que corresponde y Chrome corre headless con `--no-sandbox` y `--disable-dev-shm-usage`, las opciones que necesita dentro de un contenedor o un agente de CI.
4. **Evidencia** ([`Hooks.java`](src/test/java/steps/Hooks.java)): abre y cierra el navegador por escenario y, después de cada paso, adjunta una captura; el adaptador de Extent Reports arma `results/Index.html` (Spark) y `results/reporteQA.pdf` ([`extent.properties`](src/test/resources/extent.properties)).
5. **Ejecución por tag** ([`build.gradle`](build.gradle)): la tarea `runWithCucumber` recibe `-P tags=...`, siempre excluye `@Ignore` y escribe `results/Cucumber.json`.
6. **Jenkins** ([`Jenkinsfile`](Jenkinsfile)): pipeline declarativo con un parámetro `tag`, Gradle 7.6 como herramienta del servidor y tres stages: clonar, correr las pruebas e importar a Xray.
7. **Integración con Xray Cloud por API** (en el Jenkinsfile y en [`loadReport.sh`](loadReport.sh)):
   - se autentica con el client id y el secret de la API (`/api/v2/authenticate`) y obtiene un token;
   - importa `Cucumber.json` junto con [`info.json`](info.json) (proyecto `XRAY1`, plan `XRAY1-41`) y Xray crea la Test Execution;
   - lee la clave del issue creado y adjunta el PDF con la API REST de Jira (`/rest/api/3/issue/{clave}/attachments`).
8. **CI en GitHub Actions** (agregado después, [`.github/workflows/ci.yml`](.github/workflows/ci.yml)): el job `escenarios` corre el comando del inicio rápido con Java 17 en Linux (`gradlew`) y en Windows (`gradlew.bat`) con el Chrome del runner, guarda `results/` (PDF, HTML, JSON y capturas) como artefacto y:
   - [`ci/evidencia.py`](ci/evidencia.py) lee `results/Cucumber.json`, compara cada escenario con lo documentado en «Qué salió mal» (paso en `ESPERADO` y motivo de la falla en `MOTIVO`), escribe la tabla en el resumen de la corrida y `evidencia-<SO>.json`, y pone el CI en rojo si algo no coincide (por ejemplo, si el sitio vuelve a cambiar o si un escenario empieza a pasar);
   - [`ci/prueba-loadReport.sh`](ci/prueba-loadReport.sh) corre `loadReport.sh` con un `curl` falso que responde como Xray: comprueba que el PDF vaya al issue que devuelve Xray aunque sea de otro proyecto, que corte si Xray no devuelve clave, que ninguna llamada use `-k` y que los tokens vayan por stdin y no como argumentos de `curl`;
   - [`ci/prueba-evidencia.py`](ci/prueba-evidencia.py) corre `evidencia.py` con un `Cucumber.json` armado a mano: si un escenario falla en el paso 2 por otro motivo, tiene que salir 1, y la evidencia publicada no lleva fechas.

   En `main`, el job `pagina` publica `site/` en GitHub Pages junto con los `evidencia-*.json` de esa misma corrida. La importación a Xray no corre en CI porque necesita una cuenta de Jira.

## Qué hace cada archivo

| Archivo | Qué hace |
|---|---|
| `src/test/resources/features/TsoftPage.feature` | Los tres escenarios en Gherkin, con sus tags de Xray |
| `src/test/java/steps/*Steps.java` | Implementan cada frase del `.feature` llamando a las páginas |
| `src/test/java/steps/Hooks.java` | Abre y cierra Chrome por escenario y adjunta una captura por paso |
| `src/test/java/pages/*.java` | Page Objects: localizadores y acciones de cada pantalla del sitio |
| `src/test/java/baseconfig/DriverManager.java`, `SeleniumBase.java` | Crean el Chrome headless y concentran esperas, clics y lecturas |
| `src/test/java/runner/BaseRunner.java` | Runner de JUnit 4 alternativo (`runBaseRunner`); el camino principal es `runWithCucumber` |
| `src/test/resources/extent.properties`, `extent-config.xml` | Dónde y cómo Extent escribe el HTML y el PDF |
| `build.gradle`, `settings.gradle` | Dependencias y las tareas `runWithCucumber` (filtra por tags) y `runBaseRunner` |
| `gradlew`, `gradlew.bat`, `gradle/wrapper/` | Gradle Wrapper: bajan y usan Gradle 8.0 sin instalarlo |
| `Jenkinsfile` | Pipeline de Jenkins: clona, corre por tag y llama a `loadReport.sh` |
| `loadReport.sh` | Importa `Cucumber.json` a Xray y adjunta el PDF en Jira |
| `info.json` | Datos de la Test Execution que crea Xray: proyecto, resumen y plan |
| `cloud_auth.example.json` | Plantilla de las credenciales de la API de Xray |
| `.github/workflows/ci.yml` | CI: inicio rápido en Linux y Windows, comparación con el README, prueba de `loadReport.sh`, página |
| `ci/evidencia.py` | Compara cada escenario con lo documentado y escribe la evidencia para el resumen y la página |
| `ci/prueba-loadReport.sh` | Prueba `loadReport.sh` con un `curl` falso, sin cuenta de Jira |
| `ci/prueba-evidencia.py` | Prueba `evidencia.py` con un `Cucumber.json` armado a mano |
| `site/index.html` | Página del proyecto en inglés (GitHub Pages) |
| `docs/paso-a-paso.md` | Cómo armar el proyecto de 0 a 100, paso por paso |

## Inicio rápido

Requisitos: **Java 17** (el wrapper usa Gradle 8.0, que no corre con Java 21) y Google Chrome. Después de clonar:

```bash
./gradlew runWithCucumber -P tags='@TESTPLAN_XRAY1-41'        # Linux, macOS, Git Bash
```

```powershell
.\gradlew.bat runWithCucumber -P tags=@TESTPLAN_XRAY1-41      # Windows: PowerShell o cmd
```

En `cmd` no van comillas simples (se pasarían literales a Gradle); sin comillas funciona en las dos consolas de Windows. El CI corre estos dos comandos en cada push.

Deja el reporte en `results/` (`reporteQA.pdf`, `Index.html`, `Cucumber.json`). Hoy termina con `BUILD FAILED` (código 1): los tres escenarios abren la home y fallan en el segundo paso porque el sitio de Tsoft cambió desde 2023 (ver «Qué salió mal»); la ejecución, las capturas y el PDF se generan igual, y el CI comprueba que el resultado sea exactamente ese. Para sólo compilar: `./gradlew compileTestJava` (en Windows, `.\gradlew.bat compileTestJava`).

Para la parte de Xray hace falta un proyecto de Jira con Xray Cloud y sus credenciales, que no están en el repo, además de `curl` y `jq`:

```bash
cp cloud_auth.example.json cloud_auth.json             # client_id y client_secret de la API de Xray
echo -n 'usuario@dominio:token-de-api' | base64 > jira_token.txt
# en info.json: fields.project.key y fields.project.id (el id numérico del proyecto en Jira) y xrayFields.testPlanKey
JIRA_URL=https://tu-sitio.atlassian.net bash loadReport.sh
```

`loadReport.sh` verifica TLS, corta en la primera llamada que falla (`curl -f`, `set -e`) y lee la clave de la Test Execution con `jq`, así que funciona con cualquier proyecto. El `Jenkinsfile` llama al mismo script.

Los dos archivos de credenciales están en el `.gitignore` hoy (en 2023 estaban versionados).

## Herramientas y metodologías

### Herramientas

| Herramienta | Qué es | Qué hace en este proyecto | Para qué sirve |
|---|---|---|---|
| Java (17 en CI) | Lenguaje y plataforma de la JVM | Código de steps, páginas, hooks y runner | Escribir pruebas tipadas con el ecosistema de Selenium |
| Gradle (wrapper 8.0; 7.6 en Jenkins) | Herramienta de build | Baja dependencias, compila y define las tareas `runWithCucumber` y `runBaseRunner` | Que cualquiera corra el proyecto con un comando y la misma versión |
| Gradle Wrapper (`gradlew`, `gradlew.bat`) | Script que baja y usa la versión de Gradle fijada en `gradle-wrapper.properties` | `gradlew` en Linux/macOS y en CI; `gradlew.bat` en Windows | Correr el proyecto sin instalar Gradle |
| Cucumber 7.11 (`cucumber-java`, `cucumber-junit`) | Framework de BDD | Lee el `.feature`, ejecuta los steps y filtra por tags | Que los casos estén escritos en lenguaje que entiende negocio y se ejecuten |
| Gherkin | Lenguaje `Given/When/Then` | Describe los tres escenarios en `TsoftPage.feature` | Especificación legible que también es prueba |
| PicoContainer (`cucumber-picocontainer`) | Contenedor de inyección de dependencias | Es la fábrica de objetos de Cucumber que instancia steps y hooks | Compartir estado entre clases de steps sin estáticos (acá el driver igual quedó estático) |
| Selenium WebDriver 4.8 | API para manejar navegadores | Navega, espera, hace clic, lee texto y saca capturas | Automatizar pruebas de interfaz web |
| WebDriverManager (5.9.3 hoy) | Librería que resuelve drivers | Baja el chromedriver que coincide con el Chrome instalado | No mantener drivers a mano en cada máquina o agente |
| Google Chrome headless | Navegador sin ventana | Ejecuta las pruebas en servidores sin pantalla | Correr pruebas de UI en CI |
| JUnit 4 (`Assert`, `@RunWith`) | Framework de pruebas | Aserciones de los steps y el runner `BaseRunner` | Marcar el paso como fallido cuando algo no coincide |
| JUnit 5 Jupiter | Framework de pruebas | Declarado en `build.gradle` (`useJUnitPlatform`); no hay pruebas Jupiter | Base para pruebas unitarias; acá no se usa |
| Extent Reports 5 + `extentreports-cucumber7-adapter` | Generador de reportes | Arma el HTML Spark y el PDF con una captura por paso | Evidencia para auditar una corrida |
| Plugins de reporte de Cucumber (`pretty`, `json`, `junit`) | Salidas incluidas en Cucumber | `runWithCucumber` usa `pretty` (consola) y `json:results/Cucumber.json`; `BaseRunner` declara además `json:results/cucumber.json` y `junit:results/cucumber.xml` (JUnit XML) | El JSON es lo que importa Xray; el JUnit XML lo leen Jenkins y otros CI |
| Jenkins (pipeline declarativo) | Servidor de CI/CD | Clona, corre las pruebas con el tag elegido y llama a las APIs | Disparar la regresión desde un botón, con parámetros |
| Xray Cloud (REST API v2) | Gestión de pruebas dentro de Jira | Recibe `Cucumber.json` y crea la Test Execution del plan `XRAY1-41` | Trazabilidad: caso, plan y ejecución en el mismo lugar que los requisitos |
| Jira Cloud (REST API v3) | Gestor de issues de Atlassian | Recibe el PDF como adjunto de la Test Execution | Dejar la evidencia junto al resultado |
| curl | Cliente HTTP de línea de comandos | Hace las tres llamadas a Xray y Jira con `-f` y TLS verificado | Integrar APIs desde un pipeline sin código extra |
| Bash, `jq`, `tr`, `base64` | Shell y utilidades de texto y JSON | `loadReport.sh` (que también usa el stage de Jenkins): token, clave del issue con `jq`, cabecera Basic | Pegar pasos del pipeline |
| JSON | Formato de datos | `info.json`, `cloud_auth.example.json` y el resultado `Cucumber.json` | Intercambio entre Cucumber, Xray y Jira |
| Git y GitHub | Control de versiones y hosting | Historial del proyecto; Jenkins clona desde acá | Versionar código y pipeline juntos |
| GitHub Actions | CI de GitHub | `ci.yml` corre el inicio rápido en Linux y Windows, compara el resultado con este README, prueba `loadReport.sh`, guarda el reporte y publica la página con la evidencia | Verificar el proyecto en cada push sin un Jenkins propio |
| `actions/checkout`, `setup-java`, `upload-artifact`, `download-artifact`, `upload-pages-artifact`, `deploy-pages` | Acciones oficiales de GitHub | Clonar, instalar Java, guardar `results/` y la evidencia, sumarla a `site/` y publicarla | Pasos estándar del workflow, fijados por SHA |
| Eclipse Temurin 17 | Distribución libre del JDK (Adoptium) | Es el Java que instala `setup-java` (`distribution: temurin`) | JDK reproducible en CI |
| Caché de Gradle de `setup-java` (`cache: gradle`) | Caché de dependencias de GitHub Actions | Guarda `~/.gradle` entre corridas, con clave según los archivos de Gradle | Corridas más rápidas y menos descargas de Maven Central |
| Runners `ubuntu-24.04` y `windows-2025` | Máquinas virtuales de GitHub Actions | Corren el inicio rápido con su Chrome: Linux con `gradlew`, Windows con `gradlew.bat` | Probar el proyecto en los dos sistemas del inicio rápido |
| Python 3 | Lenguaje de scripting | `ci/evidencia.py`: compara `Cucumber.json` con este README, escribe la tabla del resumen y `evidencia-<SO>.json` | Ver el resultado sin bajar el artefacto y que el CI avise si la documentación quedó vieja |
| GitHub Pages | Hosting estático | Publica `site/index.html` y los `evidencia-*.json` de la corrida que la desplegó | Página del proyecto en inglés con el resultado real del CI |
| Mermaid | Diagramas como texto | El diagrama de este README | Documentación que se versiona con el código |
| shields.io | Servicio de badges | El badge «Página» al principio de este README | Enlace visible a la página del proyecto |
| HTML, CSS y JavaScript | Tecnologías web | `site/index.html`: diagrama SVG animado con CSS (con versión vertical para pantallas angostas) y un script que muestra los `evidencia-*.json` publicados junto a la página | Página sin frameworks, dependencias ni APIs externas |

### Metodologías y prácticas

| Metodología o práctica | Cómo se aplica en este repo |
|---|---|
| BDD (Behavior-Driven Development) | Los casos se escriben primero en Gherkin, en español de negocio, y cada frase se implementa como un step |
| Page Object Model | Una clase por pantalla (`pages/`) con sus localizadores; los steps no tocan Selenium directamente |
| Trazabilidad caso → plan → ejecución | Los tags `@TEST_XRAY1-42/43/44` y `@TESTPLAN_XRAY1-41` y el `info.json` (`testPlanKey`) atan cada corrida a issues de Xray. El enlace con un requisito no está en el repo: se haría en Jira, ligando cada Test a su historia |
| Pipeline as Code | El `Jenkinsfile` y los workflows de Actions están versionados con el código |
| Ejecución selectiva por tags | `-P tags=...` desde Gradle, Jenkins o `workflow_dispatch` corre un caso o un plan; `@Ignore` se excluye siempre |
| Integración continua | Hoy, cada push a `main`, cada pull request y cada ejecución manual corren el inicio rápido en Linux y Windows y comparan el resultado con este README |
| Evidencia automática (audit trail) | Captura por paso, PDF y HTML generados en cada corrida; en CI quedan como artefacto 14 días |
| Configuración fuera del código | En 2023 los scripts leían las credenciales de `cloud_auth.json` y `jira_token.txt` en vez de tenerlas escritas en el código, pero esos archivos estaban versionados. Hoy están en el `.gitignore` y el repo trae `cloud_auth.example.json`; la mejora propuesta es credenciales de Jenkins o secretos del CI |
| Mínimo privilegio y cadena de suministro | Workflows con `permissions: contents: read` (Pages pide `pages: write` sólo en su job) y acciones fijadas por SHA |
| Pruebas de UI preparadas para CI | Chrome headless, driver automático, tamaño de ventana fijo y esperas explícitas |

## Qué salió mal y cómo lo resolví

- **2023, credenciales en el repo:** `cloud_auth.json` (client id y secret de la API de Xray) y `jira_token.txt` (usuario y token de Jira en Base64) estaban versionados desde el primer commit, y el `curl` a Jira llevaba una cookie `atlassian.xsrf.token`. Más tarde reescribí todo el historial con `git filter-branch`: saqué esos archivos y la cookie de cada commit y cambié la URL de mi sitio de Jira por `tu-sitio.atlassian.net`. Por eso los commits de 2023 ya no son idénticos a lo entregado. Después dejé `cloud_auth.example.json` y agregué los archivos reales al `.gitignore`.
- **Primera corrida en Actions:** Gradle dijo `Could not find` para todas las dependencias de Maven Central (WebDriverManager, JUnit, Cucumber). Era un problema pasajero del repositorio: la misma corrida, relanzada sin cambios, compiló bien.
- **Chromedriver viejo:** con WebDriverManager 5.3.2 los tres escenarios fallaban al abrir el navegador con `This version of ChromeDriver only supports Chrome version 114`: esa versión no conoce los endpoints de *Chrome for Testing*, donde se publican los drivers desde Chrome 115, y el runner trae Chrome 158. Lo subí a 5.9.3 en un commit aparte y ahora levanta ChromeDriver 158.
- **El sitio cambió:** con el navegador andando, los tres escenarios pasan el primer paso (abrir la home) y fallan en el segundo:
  - `SOLUCIONES` ya no está en el menú: timeout esperando `//a[text()='SOLUCIONES']`;
  - `ADN TSOFT` y `EVENTOS` siguen en el HTML, pero el primer `<a>` que encuentra el XPath devuelve texto vacío (`getText()` de Selenium devuelve `""` en elementos no visibles; probablemente sea la copia del menú móvil), así que la aserción falla.
  
  No reescribí las pruebas de 2023 para un sitio que no controlo (el escenario de webinars ya no tiene página a la que ir). Primero el job `escenarios` tenía `continue-on-error`, así que el badge quedaba verde aunque Gradle saliera con 1. Ahora `ci/evidencia.py` compara cada escenario con este estado documentado: el badge verde quiere decir «compila, Chrome arranca, el reporte se genera y los tres escenarios fallan en el paso 2 como dice acá», y se pone rojo si cualquier cosa cambia. El resultado real y el código de salida de Gradle quedan en el resumen de la corrida y en la página.
- **`Hooks.closeDriver` sin control de nulos:** cuando Chrome no arrancaba, el `@After` tiraba `NullPointerException` además del error real. Lo dejo anotado abajo.
- **`gradlew` sin permiso de ejecución:** venía de Windows con modo 644; después le marqué el bit ejecutable en Git para que `./gradlew` funcione en Linux y macOS.

## Qué mejoraría

1. **Credenciales en Jenkins**, no en archivos del workspace (hoy `loadReport.sh` ya usa `curl -f` sin `-k`, `jq` y `set -e`):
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
2. **Localizadores robustos:** el XPath absoluto de `TsoftEventosPage` y el `text()=` exacto se rompen con cualquier cambio de maquetación; usaría atributos estables o `data-testid` acordados con desarrollo, y `assertEquals(esperado, actual)` en ese orden.
3. **`Hooks.java`:** hay un `;` después del `else if`, así que la captura se saca siempre aunque `-Devidence` diga otra cosa; y `closeDriver` debería controlar que el driver exista.
4. **`BaseRunner`** tiene mal escrito el adaptador de Extent (`ExtenerCucumberAdapter`); se usa la tarea de Gradle, pero lo arreglaría o lo borraría.
5. **Actualizar Gradle y Selenium** (Gradle 8.0 no corre con Java 21; la tarea usa `main =`, que Gradle 9 ya no acepta) y correr Chrome en un contenedor o Selenium Grid para no depender del agente.
6. **El `Jenkinsfile`** todavía clona la URL vieja del repo (`DesafioAutomatizacionJenkinsXray`); GitHub redirige, pero la cambiaría.
