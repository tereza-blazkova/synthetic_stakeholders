#!/usr/bin/env bash
# UCloud: E3 card replays (analysis/confirmatory_plan.md), approved by Tereza 2026-12-05.
#
#   setsid nohup bash ucloud/schedule_e3.sh > /dev/null 2>&1 &
#
# Pass 1 runs baseline_replay and reversed_order for every E1 cell, pass 2 the other two
# conditions, so the plan's stopping rule (keep baseline_replay and reversed_order) holds if
# time runs out. A cell is replayed only once all 20 of its workshops have finished. Every
# 2 minutes: models of finished streams are unloaded, and the first queue item that fits at
# least 2 servers on the GPU with the most free memory is started (up to 4 servers).
# Log: runs/confirm/_logs/progress.log.
set -uo pipefail
cd "$(dirname "$0")/.."
LOGS=runs/confirm/_logs
CELLS=(gemma_q4 gemma_q8 gemma_16 mistral_q4 mistral_q8 mistral_16 qwen_q4 qwen_q8 qwen_16)
P1=baseline_replay,reversed_order; P2=reservations_fourth,shuffled_per_agent
QUEUE=(); for c in "${CELLS[@]}"; do QUEUE+=("$c|$P1"); done; for c in "${CELLS[@]}"; do QUEUE+=("$c|$P2"); done
# GB per server incl. context memory (measured on this job with /api/ps, rounded up)
declare -A NEED=([gemma_q4]=20 [gemma_q8]=32 [gemma_16]=58 [mistral_q4]=27 [mistral_q8]=38
                 [mistral_16]=63 [qwen_q4]=22 [qwen_q8]=34 [qwen_16]=59)
MIN_SERVERS=2; MAX_SERVERS=4; MARGIN=6; COOLDOWN=600
port=11700
log() { echo "E3SCHED $* $(date -u +%m-%dT%H:%M)" >> "$LOGS/progress.log"; }
model_dir() { .venv-ucloud/bin/python -c "import re,yaml,sys;m=yaml.safe_load(open('config.yaml'))['models_confirm'][sys.argv[1]]['model_id'];print(re.sub(r'[^A-Za-z0-9._/-]','_',m))" "$1"; }

unload_finished() {
  for f in "$LOGS"/ollama_serve_*.log; do
    p=${f##*_}; p=${p%.log}
    pgrep -f "localhost:$p " >/dev/null && continue
    for m in $(curl -s "localhost:$p/api/ps" | .venv-ucloud/bin/python -c "import json,sys;[print(m['name']) for m in json.load(sys.stdin)['models']]" 2>/dev/null); do
      curl -s "localhost:$p/api/generate" -d "{\"model\":\"$m\",\"keep_alive\":0}" >/dev/null && log "unloaded $m port $p"
    done
  done
}

log "start, ${#QUEUE[@]} items"
last=0
while [ ${#QUEUE[@]} -gt 0 ]; do
  unload_finished
  if [ $(( $(date +%s) - last )) -ge $COOLDOWN ]; then
    read -r gpu free < <(nvidia-smi --query-gpu=index,memory.used,memory.total --format=csv,noheader,nounits |
      awk -F', ' '{f=($3-$2)*1.048576/1000; if (f>best) {best=f; g=$1}} END {printf "%d %d\n", g, best}')
    for i in "${!QUEUE[@]}"; do
      key=${QUEUE[$i]%%|*}; conds=${QUEUE[$i]#*|}
      done_n=$(ls runs/confirm/full/"$(model_dir "$key")"/run[0-9]*/run_meta.json 2>/dev/null | wc -l)
      [ "$done_n" -ge 20 ] || continue
      n=$(( (free - MARGIN) / ${NEED[$key]} )); [ $n -gt $MAX_SERVERS ] && n=$MAX_SERVERS
      [ $n -ge $MIN_SERVERS ] || continue
      log "starting $key $conds on GPU $gpu, $n servers, ports $port-$((port + n - 1)) (free ${free} GB)"
      bash ucloud/run_confirm.sh replay "$gpu" "$port" "$key" "$n" "$conds" >> "$LOGS/scheduler_e3.log" 2>&1
      unset "QUEUE[$i]"; QUEUE=("${QUEUE[@]}"); port=$((port + 10)); last=$(date +%s)
      break
    done
  fi
  sleep 120
done
log "all E3 items started"
while pgrep -f "retry 'repla[y]_" >/dev/null; do sleep 300; unload_finished; done
log "all E3 replays finished"
