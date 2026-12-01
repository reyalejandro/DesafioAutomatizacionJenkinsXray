# Pruebas BDD con Cucumber, Gradle, Jenkins y Xray Cloud

[![CI](https://github.com/reyalejandro/cucumber-gradle-jenkins-xray/actions/workflows/ci.yml/badge.svg)](https://github.com/reyalejandro/cucumber-gradle-jenkins-xray/actions/workflows/ci.yml)
[![Página](https://img.shields.io/badge/página-GitHub%20Pages-blue)](https://reyalejandro.github.io/cucumber-gradle-jenkins-xray/)

> **English summary.** Test automation challenge I delivered at Tsoft in May 2023: UI tests written in Gherkin (Cucumber 7) on top of Selenium 4 with the Page Object pattern, built with Gradle, launched from a parameterized Jenkins pipeline by tag in headless Chrome, with the results imported into Jira Xray Cloud through its REST API and the PDF evidence report attached to the Test Execution through the Jira REST API. In December 2026 I added a GitHub Actions workflow that compiles the project and runs the scenarios against the public site; the site changed since 2023, so the scenarios now fail and that is documented below. Project page (English): https://reyalejandro.github.io/cucumber-gradle-jenkins-xray/

Desafío de automatización de Tsoft (mayo de 2023). El código de 2023 está como lo entregué; lo que agregué en diciembre de 2026 (CI, página, este README y una versión de dependencia) va en commits nuevos y está marcado.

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
  G -. "2026: GitHub Actions" .-> CI["compila + corre escenarios<br/>reporte como artefacto"]
```

## Paso a paso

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
8. **CI en GitHub Actions** (2026, [`.github/workflows/ci.yml`](.github/workflows/ci.yml)): un job compila con el wrapper de Gradle y Java 17; otro corre los escenarios en el Chrome del runner, escribe una tabla por escenario en el resumen de la corrida y guarda `results/` (PDF, HTML, JSON y capturas) como artefacto. La importación a Xray no corre en CI porque necesita una cuenta de Jira.

## Inicio rápido

Requisitos: **Java 17** (el wrapper usa Gradle 8.0, que no corre con Java 21) y Google Chrome. Después de clonar:

```bash
./gradlew runWithCucumber -P tags='@TESTPLAN_XRAY1-41'
```

Deja el reporte en `results/` (`reporteQA.pdf`, `Index.html`, `Cucumber.json`). Hoy los tres escenarios fallan en el segundo paso porque el sitio de Tsoft cambió desde 2023 (ver «Qué salió mal»); la ejecución, las capturas y el PDF se generan igual. Para sólo compilar: `./gradlew compileTestJava`.

Para la parte de Xray hace falta un proyecto de Jira con Xray Cloud y sus credenciales, que no están en el repo:

```bash
cp cloud_auth.example.json cloud_auth.json             # client_id y client_secret de la API de Xray
echo -n 'usuario@dominio:token-de-api' | base64 > jira_token.txt
# cambiar tu-sitio.atlassian.net y el proyecto/plan de info.json por los tuyos
bash loadReport.sh
```

Los dos archivos de credenciales están en el `.gitignore`.

## Herramientas y metodologías

### Herramientas

| Herramienta | Qué es | Qué hace en este proyecto | Para qué sirve |
|---|---|---|---|
| Java (17 en CI) | Lenguaje y plataforma de la JVM | Código de steps, páginas, hooks y runner | Escribir pruebas tipadas con el ecosistema de Selenium |
| Gradle (wrapper 8.0; 7.6 en Jenkins) | Herramienta de build | Baja dependencias, compila y define las tareas `runWithCucumber` y `runBaseRunner` | Que cualquiera corra el proyecto con un comando y la misma versión |
| Cucumber 7.11 (`cucumber-java`, `cucumber-junit`) | Framework de BDD | Lee el `.feature`, ejecuta los steps y filtra por tags | Que los casos estén escritos en lenguaje que entiende negocio y se ejecuten |
| Gherkin | Lenguaje `Given/When/Then` | Describe los tres escenarios en `TsoftPage.feature` | Especificación legible que también es prueba |
| PicoContainer (`cucumber-picocontainer`) | Contenedor de inyección de dependencias | Es la fábrica de objetos de Cucumber que instancia steps y hooks | Compartir estado entre clases de steps sin estáticos (acá el driver igual quedó estático) |
| Selenium WebDriver 4.8 | API para manejar navegadores | Navega, espera, hace clic, lee texto y saca capturas | Automatizar pruebas de interfaz web |
| WebDriverManager (5.9.3 desde 2026) | Librería que resuelve drivers | Baja el chromedriver que coincide con el Chrome instalado | No mantener drivers a mano en cada máquina o agente |
| Google Chrome headless | Navegador sin ventana | Ejecuta las pruebas en servidores sin pantalla | Correr pruebas de UI en CI |
| JUnit 4 (`Assert`, `@RunWith`) | Framework de pruebas | Aserciones de los steps y el runner `BaseRunner` | Marcar el paso como fallido cuando algo no coincide |
| JUnit 5 Jupiter | Framework de pruebas | Declarado en `build.gradle` (`useJUnitPlatform`); no hay pruebas Jupiter | Base para pruebas unitarias; acá no se usa |
| Extent Reports 5 + `extentreports-cucumber7-adapter` | Generador de reportes | Arma el HTML Spark y el PDF con una captura por paso | Evidencia para auditar una corrida |
| Jenkins (pipeline declarativo) | Servidor de CI/CD | Clona, corre las pruebas con el tag elegido y llama a las APIs | Disparar la regresión desde un botón, con parámetros |
| Xray Cloud (REST API v2) | Gestión de pruebas dentro de Jira | Recibe `Cucumber.json` y crea la Test Execution del plan `XRAY1-41` | Trazabilidad: caso, plan y ejecución en el mismo lugar que los requisitos |
| Jira Cloud (REST API v3) | Gestor de issues de Atlassian | Recibe el PDF como adjunto de la Test Execution | Dejar la evidencia junto al resultado |
| curl | Cliente HTTP de línea de comandos | Hace las tres llamadas a Xray y Jira | Integrar APIs desde un pipeline sin código extra |
| Bash, `grep`, `cut`, `tr`, `base64` | Shell y utilidades de texto | `loadReport.sh` y el stage de Jenkins: token, clave del issue, cabecera Basic | Pegar pasos del pipeline |
| JSON | Formato de datos | `info.json`, `cloud_auth.example.json` y el resultado `Cucumber.json` | Intercambio entre Cucumber, Xray y Jira |
| Git y GitHub | Control de versiones y hosting | Historial del proyecto; Jenkins clona desde acá | Versionar código y pipeline juntos |
| GitHub Actions | CI de GitHub | `ci.yml` compila, corre escenarios y guarda el reporte; `pages.yml` publica la página | Verificar el proyecto en cada push sin un Jenkins propio |
| `actions/checkout`, `setup-java`, `upload-artifact`, `configure-pages`, `upload-pages-artifact`, `deploy-pages` | Acciones oficiales de GitHub | Clonar, instalar Temurin 17 con caché de Gradle, guardar `results/`, publicar `site/` | Pasos estándar del workflow, fijados por SHA |
| Python 3 | Lenguaje de scripting | Convierte `Cucumber.json` en una tabla en el resumen de la corrida | Ver el resultado sin bajar el artefacto |
| GitHub Pages | Hosting estático | Publica `site/index.html` | Página del proyecto en inglés |
| Mermaid | Diagramas como texto | El diagrama de este README | Documentación que se versiona con el código |

### Metodologías y prácticas

| Metodología o práctica | Cómo se aplica en este repo |
|---|---|
| BDD (Behavior-Driven Development) | Los casos se escriben primero en Gherkin, en español de negocio, y cada frase se implementa como un step |
| Page Object Model | Una clase por pantalla (`pages/`) con sus localizadores; los steps no tocan Selenium directamente |
| Trazabilidad requisito → caso → plan → ejecución | Los tags `@TEST_XRAY1-4x` y `@TESTPLAN_XRAY1-41` y el `info.json` atan cada corrida a issues de Xray |
| Pipeline as Code | El `Jenkinsfile` y los workflows de Actions están versionados con el código |
| Ejecución selectiva por tags | `-P tags=...` desde Gradle, Jenkins o `workflow_dispatch` corre un caso o un plan; `@Ignore` se excluye siempre |
| Integración continua | En 2026, cada push a `main` compila y corre los escenarios en GitHub Actions |
| Evidencia automática (audit trail) | Captura por paso, PDF y HTML generados en cada corrida; en CI quedan como artefacto 14 días |
| Configuración fuera del código | Las credenciales van en archivos ignorados por Git (2023); la mejora propuesta es credenciales de Jenkins o secretos del CI |
| Mínimo privilegio y cadena de suministro | Workflows con `permissions: contents: read` (Pages pide `pages: write` sólo en su job) y acciones fijadas por SHA |
| Pruebas de UI preparadas para CI | Chrome headless, driver automático, tamaño de ventana fijo y esperas explícitas |

## Qué salió mal y cómo lo resolví

- **2023, credenciales en el repo:** el archivo con el client id y secret de Xray estaba versionado. En diciembre de 2026 limpié el historial, dejé `cloud_auth.example.json` y agregué los archivos reales al `.gitignore`.
- **2026, primera corrida en Actions:** Gradle dijo `Could not find` para todas las dependencias de Maven Central (WebDriverManager, JUnit, Cucumber). Era un problema pasajero del repositorio: la misma corrida, relanzada sin cambios, compiló bien.
- **2026, chromedriver viejo:** con WebDriverManager 5.3.2 los tres escenarios fallaban al abrir el navegador con `This version of ChromeDriver only supports Chrome version 114`: esa versión no conoce los endpoints de *Chrome for Testing*, donde se publican los drivers desde Chrome 115, y el runner trae Chrome 158. Lo subí a 5.9.3 en un commit aparte y ahora levanta ChromeDriver 158.
- **2026, el sitio cambió:** con el navegador andando, los tres escenarios pasan el primer paso (abrir la home) y fallan en el segundo:
  - `SOLUCIONES` ya no está en el menú: timeout esperando `//a[text()='SOLUCIONES']`;
  - `ADN TSOFT` y `EVENTOS` siguen en el HTML, pero el primer `<a>` que encuentra el XPath devuelve texto vacío (`getText()` de Selenium devuelve `""` en elementos no visibles; probablemente sea la copia del menú móvil), así que la aserción falla.
  
  No reescribí las pruebas de 2023 para un sitio que no controlo: el job `escenarios` tiene `continue-on-error`, el badge refleja la compilación y el resultado real de cada escenario queda en el resumen de la corrida y en el PDF del artefacto.
- **`Hooks.closeDriver` sin control de nulos:** cuando Chrome no arrancaba, el `@After` tiraba `NullPointerException` además del error real. Lo dejo anotado abajo.
- **`gradlew` sin permiso de ejecución:** venía de Windows con modo 644; en 2026 le marqué el bit ejecutable en Git para que `./gradlew` funcione en Linux y macOS.

## Qué mejoraría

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
3. **Localizadores robustos:** el XPath absoluto de `TsoftEventosPage` y el `text()=` exacto se rompen con cualquier cambio de maquetación; usaría atributos estables o `data-testid` acordados con desarrollo, y `assertEquals(esperado, actual)` en ese orden.
4. **`Hooks.java`:** hay un `;` después del `else if`, así que la captura se saca siempre aunque `-Devidence` diga otra cosa; y `closeDriver` debería controlar que el driver exista.
5. **`BaseRunner`** tiene mal escrito el adaptador de Extent (`ExtenerCucumberAdapter`); se usa la tarea de Gradle, pero lo arreglaría o lo borraría.
6. **Actualizar Gradle y Selenium** (Gradle 8.0 no corre con Java 21; la tarea usa `main =`, que Gradle 9 ya no acepta) y correr Chrome en un contenedor o Selenium Grid para no depender del agente.
7. **El `Jenkinsfile`** todavía clona la URL vieja del repo (`DesafioAutomatizacionJenkinsXray`); GitHub redirige, pero la cambiaría.
