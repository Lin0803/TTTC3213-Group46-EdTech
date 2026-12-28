set -eu
if [ ! -s .env ]; then
  umask 077
  for k in PW VIEW SALT; do echo "$k=$(openssl rand -hex 24)"; done > .env
  echo "AIRFLOW_UID=$(id -u)" >> .env
fi
mkdir -p evidence private
chmod 700 private evidence
docker compose build airflow
docker compose up -d
