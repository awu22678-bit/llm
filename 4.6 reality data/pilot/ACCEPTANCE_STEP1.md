# Step1 Acceptance — refreshed after log rotate + session.log

## Triple-hop + correlation
- Command: playbooks.ps1 smoke
- Path: host -> bastion:2222 -> appgw -> db SELECT 1
- Result: ok=1
- L1 `ssh_connection` present in logs/appgw/commands.jsonl

## Gate
- gate_check --step 1 => PASS after log rotate
- unstamped Accepted on bastion/appgw sshd = 0
- session.log written by pilot-exec
- web access.log present
- containers Up; shared UTC clock
