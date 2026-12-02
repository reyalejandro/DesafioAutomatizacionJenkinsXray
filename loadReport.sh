#!/usr/bin/env bash
# Importa results/Cucumber.json a Xray Cloud (crea la Test Execution del plan de info.json)
# y adjunta results/reporteQA.pdf a ese issue con la API de Jira. Necesita curl y jq.
# Más tarde: corta en el primer error (curl -f, set -e), lee la clave con jq y verifica TLS.
set -euo pipefail
JIRA_URL=${JIRA_URL:-https://tu-sitio.atlassian.net}
token=$(curl -sSf https://xray.cloud.getxray.app/api/v2/authenticate --header 'Content-Type: application/json' --data @cloud_auth.json | tr -d '"')
issueKey=$(curl -sSf https://xray.cloud.getxray.app/api/v2/import/execution/cucumber/multipart --header "Authorization: Bearer $token" --form info=@info.json --form results=@results/Cucumber.json | jq -er .key)
curl -sSf -X POST "$JIRA_URL/rest/api/3/issue/$issueKey/attachments" --header 'X-Atlassian-Token: no-check' --header "Authorization: Basic $(cat jira_token.txt)" --form file=@results/reporteQA.pdf
echo "PDF adjuntado a $issueKey"
