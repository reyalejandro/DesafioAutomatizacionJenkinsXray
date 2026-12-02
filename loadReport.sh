#!/usr/bin/env bash
# Importa results/Cucumber.json a Xray Cloud (crea la Test Execution del plan de info.json)
# y adjunta results/reporteQA.pdf a ese issue con la API de Jira. Necesita curl y jq.
# Más tarde: corta en el primer error (curl -f, set -e), lee la clave con jq y verifica TLS.
# Los tokens van a curl por stdin (-H @-), nunca como argumentos (se verían con ps).
# jira_token.txt puede venir de un base64 que corta en varias líneas: se le sacan los saltos.
set -euo pipefail
JIRA_URL=${JIRA_URL:-https://tu-sitio.atlassian.net}
token=$(curl -sSf https://xray.cloud.getxray.app/api/v2/authenticate --header 'Content-Type: application/json' --data @cloud_auth.json | tr -d '"')
issueKey=$(printf 'Authorization: Bearer %s\n' "$token" | curl -sSf https://xray.cloud.getxray.app/api/v2/import/execution/cucumber/multipart --header @- --form info=@info.json --form results=@results/Cucumber.json | jq -er .key)
printf 'Authorization: Basic %s\n' "$(tr -d '\n' < jira_token.txt)" | curl -sSf -X POST "$JIRA_URL/rest/api/3/issue/$issueKey/attachments" --header 'X-Atlassian-Token: no-check' --header @- --form file=@results/reporteQA.pdf
echo "PDF adjuntado a $issueKey"
