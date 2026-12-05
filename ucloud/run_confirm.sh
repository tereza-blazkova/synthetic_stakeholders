#!/usr/bin/env bash
# UCloud (NVIDIA B200): confirmatory study E1-E3 (analysis/confirmatory_plan.md).
# Run from the project root inside the job, after `bash ucloud/run_ucloud.sh setup`
# (installs the pinned Ollama 0.30.11 into ~/ollama/bin and the Python environment).
#
#   bash ucloud/run_confirm.sh pull <key> ...                  # pull models_confirm models, print digests
#   bash ucloud/run_confirm.sh pilot <gpu> <port> <key>        # one pilot workshop (seed 100), not scored
#   bash ucloud/run_confirm.sh cell <gpu> <port> <key> <n>     # E1/E2: runs 21-40 over n servers
#   bash ucloud/run_confirm.sh replay <gpu> <port> <key> <n> [conds]   # E3: card replays of that cell's runs 21-40
#                                                       (conds: comma-separated, default all four)
#   bash ucloud/run_confirm.sh status | stop
#
# <key> is a key under models_confirm in config.yaml (e.g. gemma_q8). `cell` and `replay`
# start n Ollama servers on ports port..port+n-1 of one GPU; stream i runs 21+i, 21+i+n, ...
# Every server holds ONE model and serves ONE request at a time (OLLAMA_NUM_PARALLEL=1; the
# exploratory reference runs used 2): the number of servers changes speed only, never batching.
# Several servers share a GPU through CUDA MPS. Every command can be re-run: finished
# folders are skipped and interrupted workshops are redone. No API keys or personal data.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
export PYTHONDONTWRITEBYTECODE=1
export OLLAMA_MODELS="$ROOT/ollama_models"
export OLLAMA_NUM_PARALLEL=1             # one request at a time per server (fixed by the plan)
export OLLAMA_MAX_LOADED_MODELS=1        # one model per server
export OLLAMA_KEEP_ALIVE=48h
export PATH="$HOME/ollama/bin:$PATH"
LOGS="$ROOT/runs/confirm/_logs"; mkdir -p "$LOGS"
PY="$ROOT/.venv-ucloud/bin/python"
E3_CONDITIONS=baseline_replay,reversed_order,reservations_fourth,shuffled_per_agent
progress() { echo "$* $(date -u +%m-%dT%H:%M)" >> "$LOGS/progress.log"; }

mps() {
  export CUDA_MPS_PIPE_DIRECTORY=/tmp/mps-pipe CUDA_MPS_LOG_DIRECTORY=/tmp/mps-log
  mkdir -p "$CUDA_MPS_PIPE_DIRECTORY" "$CUDA_MPS_LOG_DIRECTORY"
  pgrep -x nvidia-cuda-mps >/dev/null || { nvidia-cuda-mps-control -d && echo "MPS on"; }
}

serve() {   # serve <gpu> <port>: one Ollama 0.30.11 server pinned to one GPU
  local gpu=$1 port=$2
  [ "$(ollama --version 2>&1 | grep -o '0\.30\.11' | head -1)" = "0.30.11" ] || { echo "need ollama 0.30.11 in ~/ollama/bin (run_ucloud.sh setup)"; exit 1; }
  if ! curl -s "localhost:$port/api/version" >/dev/null 2>&1; then
    CUDA_VISIBLE_DEVICES=$gpu OLLAMA_HOST="127.0.0.1:$port" setsid nohup ollama serve \
      > "$LOGS/ollama_serve_$port.log" 2>&1 < /dev/null &
    for _ in $(seq 1 60); do curl -s "localhost:$port/api/version" >/dev/null 2>&1 && break; sleep 1; done
  fi
  echo "ollama on GPU $gpu port $port: $(curl -s "localhost:$port/api/version")"
}

retry() {   # retry <name> <cmd...>: re-run until exit 0 (finished folders are skipped), at most 5 times
  local name="$1"; shift
  for i in 1 2 3 4 5; do
    if "$@" >> "$LOGS/$name.log" 2>&1; then progress "DONE $name"; return 0; fi
    progress "RETRY $name ($i)"; sleep 60
  done
  progress "GAVE_UP $name"
}

bg() { setsid nohup "$@" > /dev/null 2>&1 < /dev/null & }

streams() {   # streams <n> <i>: run numbers of stream i (0-based) out of n
  local n=$1 i=$2 k
  for ((k = 21 + i; k <= 40; k += n)); do echo "$k"; done
}

case "${1:-}" in
pull)
  shift; serve 0 11434
  for key in "$@"; do
    m=$("$PY" -c "import yaml,sys;print(yaml.safe_load(open('config.yaml'))['models_confirm'][sys.argv[1]]['model_id'])" "$key")
    echo "pulling $m"; OLLAMA_HOST=127.0.0.1:11434 ollama pull "$m"
  done
  curl -s localhost:11434/api/tags | "$PY" -c "import json,sys;[print(m['name'],m['digest']) for m in json.load(sys.stdin)['models']]" \
    | tee ucloud/digests_confirm.txt
  ;;
pilot)
  gpu=${2:?gpu}; port=${3:?port}; key=${4:?key}; mps; serve "$gpu" "$port"
  retry "pilot_${key}" env OLLAMA_URL="http://localhost:$port" "$PY" -u -m src.run --tier confirm \
    --protocol full --family "$key" --run pilot
  ;;
cell)
  gpu=${2:?gpu}; port=${3:?port}; key=${4:?key}; n=${5:?n}; mps
  for ((i = 0; i < n; i++)); do
    p=$((port + i)); serve "$gpu" "$p"
    bg bash -c "$(declare -f retry progress); LOGS='$LOGS'; for k in $(streams "$n" "$i" | tr '\n' ' '); do
      retry 'cell_${key}_s$i' env OLLAMA_URL=http://localhost:$p '$PY' -u -m src.run --tier confirm \
        --protocol full --family '$key' --run \$k; done"
  done
  ;;
replay)
  gpu=${2:?gpu}; port=${3:?port}; key=${4:?key}; n=${5:?n}; conds=${6:-$E3_CONDITIONS}; mps
  tag=$(echo "$conds" | tr ',' '\n' | cut -c1-3 | paste -sd- -)
  for ((i = 0; i < n; i++)); do
    p=$((port + i)); serve "$gpu" "$p"
    bg bash -c "$(declare -f retry progress); LOGS='$LOGS'; for k in $(streams "$n" "$i" | tr '\n' ' '); do
      retry 'replay_${key}_${tag}_s$i' env OLLAMA_URL=http://localhost:$p '$PY' -u -m src.replay_assessment \
        --tier confirm --family '$key' --runs \$k --conditions '$conds'; done"
  done
  ;;
stop)
  pkill -f "python -u -m src[.](run|replay_assessment) --tier confirm" || true; sleep 3
  pkill -f "retry 'cel[l]_|retry 'repla[y]_" || true
  pkill -f "olla[m]a serve" || true; sleep 8
  nvidia-smi --query-gpu=memory.used --format=csv,noheader
  ;;
status)
  tail -n 15 "$LOGS/progress.log" 2>/dev/null || echo "no progress yet"
  for d in runs/confirm/full/*/; do [ -d "$d" ] && echo "$d $(ls "$d"run[0-9]*/run_meta.json 2>/dev/null | wc -l)/20 finished"; done
  echo "E3 done: $(find runs/confirm/card -name assessment.json 2>/dev/null | wc -l) condition folders"
  nvidia-smi --query-gpu=index,utilization.gpu,memory.used,memory.total --format=csv,noheader
  for f in "$LOGS"/ollama_serve_*.log; do
    [ -e "$f" ] || continue; port=${f##*_}; port=${port%.log}
    curl -s "localhost:$port/api/ps" | "$PY" -c "import json,sys;[print('$port',m['name'],round(m['size_vram']/1e9,1),'GB vram') for m in json.load(sys.stdin)['models']]" 2>/dev/null || true
  done
  ;;
*)
  sed -n '2,17p' "$0"; exit 1 ;;
esac
