#!/usr/bin/env bash
set -euo pipefail

MODEL="${1:-llama3}"

echo "[1/3] Docker Compose ayağa kaldırılıyor..."
docker compose up -d --build

echo "[2/3] Healthcheck bekleniyor..."

# Ollama
for i in {1..60}; do
  if curl -fsS http://localhost:11434/api/version >/dev/null 2>&1; then
    echo "  - Ollama OK"
    break
  fi
  sleep 2
  if [ "$i" -eq 60 ]; then
    echo "Ollama healthcheck FAIL"
    exit 1
  fi
done

# Gateway
for i in {1..60}; do
  if curl -fsS http://localhost:8000/health >/dev/null 2>&1; then
    echo "  - Gateway OK"
    break
  fi
  sleep 2
  if [ "$i" -eq 60 ]; then
    echo "Gateway healthcheck FAIL"
    exit 1
  fi
done

# Open WebUI
for i in {1..60}; do
  if curl -fsS http://localhost:3000 >/dev/null 2>&1; then
    echo "  - Open WebUI OK"
    break
  fi
  sleep 2
  if [ "$i" -eq 60 ]; then
    echo "Open WebUI healthcheck FAIL"
    exit 1
  fi
done

echo "[3/3] Model indiriliyor: ${MODEL}"
docker exec -it ironclad-ollama ollama pull "${MODEL}"

echo "Sistem Hazır! Erişim adresi: http://localhost:3000"
echo "Gateway (OpenAI uyumlu): http://localhost:8000/v1/chat/completions"
