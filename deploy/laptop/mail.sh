#!/usr/bin/env bash
set -euo pipefail
NS=jobbot
read -rp "SMTP host (Enter for smtp.gmail.com): " smtp
read -rp "IMAP host (Enter for imap.gmail.com): " imap
read -rp "Mailbox login (the address you send from): " user
read -rsp "Mailbox app password: " password; echo
read -rp "Your name as it should appear in the From line: " name
read -rp "Postal address for the footer (a PO box works; the law requires one): " address
kubectl -n "$NS" delete secret jobbot-mail --ignore-not-found > /dev/null
kubectl -n "$NS" create secret generic jobbot-mail \
  --from-literal=SMTP_HOST="${smtp:-smtp.gmail.com}" --from-literal=IMAP_HOST="${imap:-imap.gmail.com}" \
  --from-literal=MAIL_USER="$user" --from-literal=FROM_EMAIL="$user" --from-literal=MAIL_PASSWORD="$password" \
  --from-literal=FROM_NAME="$name" --from-literal=POSTAL_ADDRESS="$address" > /dev/null
unset password
echo "saved jobbot-mail (never printed)"
