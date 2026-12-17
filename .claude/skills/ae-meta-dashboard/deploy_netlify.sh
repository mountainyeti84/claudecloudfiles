#!/usr/bin/env bash
# usage: deploy_netlify.sh path/to/index.html
# Deploys one index.html to the Absolute Escapes December dashboard site via the Netlify file-digest API.
# The Netlify token is NOT in this script: the session's network proxy adds it for api.netlify.com
# (saved as a network secret on the cloud environment).
set -euo pipefail
SITE=a02dc3af-cb27-4ba6-b700-0a6035cc2096
F=$1
SHA=$(sha1sum "$F" | cut -d' ' -f1)
R=$(curl -sS -X POST -H "Content-Type: application/json" -d "{\"files\":{\"/index.html\":\"$SHA\"}}" "https://api.netlify.com/api/v1/sites/$SITE/deploys")
DID=$(echo "$R" | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d.get("id") or "")')
[ -n "$DID" ] || { echo "deploy create failed: $R" | head -c 400; exit 1; }
if echo "$R" | grep -q "$SHA"; then
  CODE=$(curl -sS -o /dev/null -w "%{http_code}" -X PUT -H "Content-Type: application/octet-stream" --data-binary @"$F" "https://api.netlify.com/api/v1/deploys/$DID/files/index.html")
  [ "$CODE" = 200 ] || { echo "upload failed: HTTP $CODE"; exit 1; }
fi
for i in $(seq 1 20); do
  ST=$(curl -sS "https://api.netlify.com/api/v1/deploys/$DID" | python3 -c 'import sys,json;print(json.load(sys.stdin)["state"])')
  [ "$ST" = ready ] && { echo "deployed: https://absolute-escapes-dec-2026-ads.netlify.app (deploy $DID)"; exit 0; }
  [ "$ST" = error ] && { echo "deploy error"; exit 1; }
  sleep 3
done
echo "deploy still $ST after 60s"; exit 1
