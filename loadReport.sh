#!/usr/bin/env bash
export token
token=$(curl --location 'https://xray.cloud.getxray.app/api/v2/authenticate' --header 'Content-Type: application/json' --data @"cloud_auth.json" | tr -d '"')
curl --location 'https://xray.cloud.getxray.app/api/v2/import/execution/cucumber/multipart' --header "Authorization: Bearer $token" --form 'info=@"info.json"' --form 'results=@"results/Cucumber.json"' > log.txt
export issueKey
issueKey=$(grep "XRAY1-" log.txt | cut -d '"' -f 8)
export url
url=https://tu-sitio.atlassian.net/rest/api/3/issue/$issueKey/attachments
export jiraToken
jiraToken=$(cat jira_token.txt)
curl --insecure -X POST "$url" --header 'X-Atlassian-Token: no-check' --header "Authorization: Basic $jiraToken" --form 'file=@"results/reporteQA.pdf"'