#!/usr/bin/env bash
set -e

# Mensaje inicial
echo "Iniciando setup del Motor IA (FastAPI + SQLite)..."

# Asegurar pip actualizado
python -m pip install --upgrade pip setuptools wheel

# Instalar dependencias Python
if [ -f requirements.txt ]; then
  echo "Instalando requirements.txt..."
  python -m pip install -r requirements.txt
else
  echo "No se encontró requirements.txt. Asegúrate de haber subido el archivo."
fi

# Ejecutar seed (crea DB y datos iniciales)
echo "Sembrando base de datos..."
python data_seed.py || true

# Puerto por defecto (Replit proporciona $PORT)
PORT="${PORT:-8000}"
HOST="0.0.0.0"

echo "Iniciando uvicorn en ${HOST}:${PORT}..."
# Ejecuta Uvicorn; --reload útil en desarrollo
uvicorn main:app --host ${HOST} --port ${PORT} --reload