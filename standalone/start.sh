#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
if [ ! -e .env ]; then
  db_key=$(openssl rand -hex 32)
  jwt_key=$(openssl rand -hex 32)
  (set -C; printf 'LOCAL_DB_KEY=%s\nLOCAL_JWT_KEY=%s\n' "$db_key" "$jwt_key" > .env)
fi
docker compose --env-file .env up -d --build --wait
curl -fsS http://localhost:18080/api/ready
printf '\nSkillFit  http://localhost:18080\nLocal inbox  http://localhost:18025\n'
