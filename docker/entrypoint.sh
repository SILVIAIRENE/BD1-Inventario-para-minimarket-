#!/bin/sh
set -eu

echo "Esperando a la base minimarket..."
intentos=0
while [ "$intentos" -lt 30 ]; do
  if python -c "import os, psycopg; psycopg.connect(dbname=os.environ.get('POSTGRES_DB', 'minimarket'), user=os.environ.get('POSTGRES_USER', 'postgres'), password=os.environ.get('POSTGRES_PASSWORD', ''), host=os.environ.get('POSTGRES_HOST', 'db'), port=os.environ.get('POSTGRES_PORT', '5432'), connect_timeout=3).close()"; then
    break
  fi
  intentos=$((intentos + 1))
  sleep 2
done

if [ "$intentos" -ge 30 ]; then
  echo "La base no respondió."
  exit 1
fi

python manage.py migrate --noinput
python manage.py poblar
python manage.py semana
exec python manage.py runserver 0.0.0.0:8000
