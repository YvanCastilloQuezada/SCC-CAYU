#!/bin/bash
set -e

echo "========================================"
echo "🚀 BENCHMARK AUTOMATIZADO CON INICIO DE SERVIDOR"
echo "========================================"

MODEL_PATH="/home/arki/ARE-AI-MODEL-LAB-C5.1-GIT/models/GEMMA-Q6/GEMMA-12B-AGENTIC-V2-Q6/gemma4-v2-Q6_K.gguf"
PORT=11800

echo "1. Limpiando procesos previos..."
pkill -9 -f "llama-server" 2>/dev/null || true
sleep 2

echo "2. Iniciando servidor RTX 3060 (Puerto $PORT)..."
/home/arki/ik_llama.cpp/build-ik-cuda86/bin/llama-server \
  --model "$MODEL_PATH" \
  --host 127.0.0.1 --port $PORT --device CUDA0 --gpu-layers 99 \
  --ctx-size 4096 --parallel 1 --batch-size 256 --ubatch-size 128 \
  --flash-attn on --jinja --reasoning off --predict 1024 --temp 0.0 \
  > /tmp/llama-benchmark.log 2>&1 &

SERVER_PID=$!
disown $SERVER_PID
echo "   ✅ Servidor iniciado (PID: $SERVER_PID) y desvinculado del terminal."

echo "3. Esperando a que el modelo cargue en VRAM (máx 45 segundos)..."
for i in {1..45}; do
    if curl -s --max-time 2 http://127.0.0.1:$PORT/health | grep -q '"status":"ok"'; then
        echo "   ✅ ¡Servidor saludable y listo!"
        break
    fi
    echo -n "."
    sleep 2
done
echo ""

echo "4. Obteniendo nombre del modelo desde la API..."
MODEL_NAME=$(curl -s http://127.0.0.1:$PORT/v1/models | python3 -c "import sys, json; print(json.load(sys.stdin)['data'][0]['id'])" 2>/dev/null || echo "local-model")
echo "   📌 Modelo detectado: $MODEL_NAME"

echo "5. Ejecutando Benchmark..."
echo "----------------------------------------"
# Exportamos las variables para que el script de Python las use
export IK_LLAMA_BASE_URL="http://127.0.0.1:$PORT/v1"
export CAYU_MODEL="$MODEL_NAME"

cayu-app/.venv/bin/python scripts/model_benchmark.py

echo "----------------------------------------"
echo "6. Limpieza: Deteniendo el servidor local..."
pkill -f "llama-server.*$PORT" || true
echo "✅ Proceso finalizado."
