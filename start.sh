set -eu
if [ ! -s .env ]; then
  umask 077
  for k in PW VIEW SALT; do echo "$k=$(openssl rand -hex 24)"; done > .env
  echo "AIRFLOW_UID=$(id -u)" >> .env
fi
mkdir -p evidence private
chmod 700 private evidence
docker compose build airflow
docker compose run --rm --no-deps --user 0:0 --entrypoint chown airflow "$(id -u):0" /opt/airflow/state
docker compose up -d
