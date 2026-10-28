#!/usr/bin/env bash
# Long-running benign load via appgw -> db
# Usage: ./benign_generator.sh [duration_sec]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
KEY="$ROOT/keys/id_rsa"
DUR="${1:-3600}"
HOST_PORT="${HOST_PORT:-2222}"
END=$((SECONDS + DUR))
echo "[benign] start duration=${DUR}s"
while (( SECONDS < END )); do
  ssh -i "$KEY" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
    -p "$HOST_PORT" ops_backup@127.0.0.1 \
    "ssh -i /keys/id_rsa -o StrictHostKeyChecking=no ops_backup@172.30.0.12 \
      \"PGPASSWORD=ops_backup psql -h 172.30.0.10 -U ops_backup -d corp -c \\\"SELECT id,note FROM ops_report LIMIT 5;\\\"\"" \
    || true
  ssh -i "$KEY" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
    -p "$HOST_PORT" ops_backup@127.0.0.1 \
    "ssh -i /keys/id_rsa -o StrictHostKeyChecking=no ops_backup@172.30.0.12 \
      \"tar czvf /tmp/report_2026.tgz /var/log/app/ >/dev/null 2>&1 || true\"" \
    || true
  sleep 20
done
echo "[benign] done"
