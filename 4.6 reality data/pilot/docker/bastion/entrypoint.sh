#!/bin/bash
set -euo pipefail
mkdir -p /var/log/pilot /var/run/sshd
for u in ext_contractor dev_int ops_backup app_pool; do
  id -u "$u" >/dev/null 2>&1 || useradd -m -s /bin/bash "$u"
  mkdir -p "/home/$u/.ssh"
  if [ -f /keys/id_rsa.pub ]; then
    cat /keys/id_rsa.pub > "/home/$u/.ssh/authorized_keys"
  fi
  if [ -f /keys/id_rsa ]; then
    cp /keys/id_rsa "/home/$u/.ssh/id_rsa"
    chmod 600 "/home/$u/.ssh/id_rsa"
  fi
  chown -R "$u:$u" "/home/$u"
  chmod 700 "/home/$u/.ssh"
  chmod 600 "/home/$u/.ssh/authorized_keys" 2>/dev/null || true
  echo "export PROMPT_COMMAND='history -a'" >> "/home/$u/.bashrc"
  touch "/home/$u/.bash_history"
  chown "$u:$u" "/home/$u/.bash_history"
done
sed -i 's/#PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config
sed -i 's/#PubkeyAuthentication yes/PubkeyAuthentication yes/' /etc/ssh/sshd_config
grep -q '^LogLevel VERBOSE' /etc/ssh/sshd_config || echo 'LogLevel VERBOSE' >> /etc/ssh/sshd_config
touch /var/log/pilot/session.log /var/log/pilot/sshd.log /var/log/pilot/auth.log
# Timestamped sshd log -> sshd.log and auth.log (closes empty auth.log gap)
/usr/sbin/sshd -D -e 2>&1 | while IFS= read -r line; do
  ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
  printf '%s %s\n' "$ts" "$line" | tee -a /var/log/pilot/sshd.log >> /var/log/pilot/auth.log
done
