#!/usr/bin/env bash
# Prueba loadReport.sh sin cuenta de Jira: un curl falso responde como Xray y anota cada llamada.
# 1) Xray devuelve la clave de un proyecto que no es XRAY1: el PDF tiene que ir a /issue/PROJ-7/attachments.
# Además, ninguna llamada puede desactivar la verificación TLS (-k/--insecure) y los tokens van por stdin,
# nunca como argumentos de curl (se verían con ps).
# 2) Xray devuelve un error sin clave: el script tiene que cortar sin llamar a Jira.
# 3) jira_token.txt hecho con base64 sin -w0 (un token real de ~192 caracteres sale en varias líneas):
#    la cabecera Basic tiene que llegar en una sola línea.
set -euo pipefail
raiz=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/bin" "$tmp/results"
cat > "$tmp/bin/curl" <<'FALSO'
#!/usr/bin/env bash
echo "$*" >> "$CURL_LOG"
case "$*" in *@-*) cat >> "$CURL_LOG.stdin" ;; esac
case "$*" in
  *authenticate*) echo '"token-falso"' ;;
  *import*) cat "$RESPUESTA_IMPORT" ;;
esac
FALSO
chmod +x "$tmp/bin/curl"
cd "$tmp"
echo '{}' > cloud_auth.json; echo 'dXN1YXJpbzp0b2tlbg==' > jira_token.txt; echo '{}' > info.json

echo '{"id":"10500","key":"PROJ-7","self":"https://x/rest/api/2/issue/10500"}' > import.json
CURL_LOG=$tmp/log1 RESPUESTA_IMPORT=$tmp/import.json PATH="$tmp/bin:$PATH" bash "$raiz/loadReport.sh"
grep -q '/rest/api/3/issue/PROJ-7/attachments' "$tmp/log1" || { echo "FALLA: el PDF no fue a PROJ-7"; cat "$tmp/log1"; exit 1; }
! grep -qE -- '(^| )(-k|--insecure)( |$)' "$tmp/log1" || { echo "FALLA: curl sin verificar TLS"; exit 1; }
! grep -qE 'token-falso|dXN1YXJpbzp0b2tlbg==' "$tmp/log1" || { echo "FALLA: token en los argumentos de curl"; exit 1; }
grep -q 'Authorization: Bearer token-falso' "$tmp/log1.stdin" && grep -q 'Authorization: Basic dXN1YXJpbzp0b2tlbg==' "$tmp/log1.stdin"   || { echo "FALLA: los tokens no llegaron a curl por stdin"; exit 1; }

echo '{"error":"Error retrieving Project from Jira"}' > import.json
if CURL_LOG=$tmp/log2 RESPUESTA_IMPORT=$tmp/import.json PATH="$tmp/bin:$PATH" bash "$raiz/loadReport.sh"; then
  echo "FALLA: siguió sin clave de issue"; exit 1
fi
! grep -q attachments "$tmp/log2" || { echo "FALLA: llamó a Jira sin clave"; cat "$tmp/log2"; exit 1; }

echo '{"key":"PROJ-7"}' > import.json
largo=$(printf 'usuario@dominio:%0192d' 0 | base64 | tr -d '\n')
printf 'usuario@dominio:%0192d' 0 | base64 > jira_token.txt
CURL_LOG=$tmp/log3 RESPUESTA_IMPORT=$tmp/import.json PATH="$tmp/bin:$PATH" bash "$raiz/loadReport.sh"
grep -qx "Authorization: Basic $largo" "$tmp/log3.stdin" || { echo "FALLA: el token largo no llegó en una sola línea"; exit 1; }
echo "loadReport.sh: OK"
