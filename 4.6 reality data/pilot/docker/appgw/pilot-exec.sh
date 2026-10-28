#!/bin/bash
# log then exec — L1 command audit + session.log
set -euo pipefail
TS=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
USER_NAME=$(id -un)
SSH_CONN="${SSH_CONNECTION:-}"
mkdir -p /var/log/pilot

if [[ $# -ge 2 && "$1" == "bash" && -f "$2" ]]; then
  CMD=$(cat "$2" | tr '\n' ';')
elif [[ $# -ge 1 ]]; then
  CMD="$*"
else
  CMD=$(cat)
fi
ESC=$(printf '%s' "$CMD" | sed 's/\\/\\\\/g; s/"/\\"/g')
printf '{"ts":"%s","user":"%s","pid":%s,"ssh_connection":"%s","command":"%s"}\n' \
  "$TS" "$USER_NAME" "$$" "$SSH_CONN" "$ESC" >> /var/log/pilot/commands.jsonl
printf '%s user=%s ssh_connection=%s cmd=%s\n' "$TS" "$USER_NAME" "$SSH_CONN" "$ESC" >> /var/log/pilot/session.log

if [[ $# -ge 2 && "$1" == "bash" && -f "$2" ]]; then
  exec bash "$2"
elif [[ $# -ge 1 ]]; then
  exec bash -lc "$*"
else
  exec bash -s
fi
