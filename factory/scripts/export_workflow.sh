#!/usr/bin/env bash
# Export one n8n workflow from the Docker container into factory/n8n/workflows/.
# Usage: factory/scripts/export_workflow.sh <workflow-id> <file-name.json>
# Example: factory/scripts/export_workflow.sh WcGWbQ4rOyMFPPo3 00-set-state.json
# Strips volatile fields (timestamps, version ids, sharing) so diffs stay readable.
# Credentials are exported as references (id + name) only, never secrets.
set -euo pipefail

ID="$1"
FILE="$2"
CONTAINER="${N8N_CONTAINER:-n8n}"
OUT_DIR="$(cd "$(dirname "$0")/../n8n/workflows" && pwd)"
TMP="/tmp/smedjen-export-$ID.json"

docker exec "$CONTAINER" n8n export:workflow --id="$ID" --output="$TMP" >/dev/null 2>&1
docker exec "$CONTAINER" cat "$TMP" | python3 -c '
import json, sys
data = json.load(sys.stdin)
wf = data[0] if isinstance(data, list) else data
keep = ["id", "name", "nodes", "connections", "settings", "pinData"]
out = {k: wf[k] for k in keep if k in wf}
json.dump(out, sys.stdout, indent=2, ensure_ascii=False)
sys.stdout.write("\n")
' > "$OUT_DIR/$FILE"
docker exec "$CONTAINER" rm -f "$TMP"
echo "Exported $ID -> factory/n8n/workflows/$FILE"
