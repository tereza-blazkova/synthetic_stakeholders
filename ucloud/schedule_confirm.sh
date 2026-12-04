#!/usr/bin/env bash
# UCloud: start the remaining E1 cells (Mistral, then Qwen) as GPU memory frees up.
# Approved by Tereza 2026-12-04, after the first Gemma workshops showed enough GPU hours.
#
#   setsid nohup bash ucloud/schedule_confirm.sh > /dev/null 2>&1 &
#
# Every 2 minutes: (1) a server whose stream has finished has its model unloaded, so its
# memory is free; (2) if the GPU with the most free memory fits the next cell in the queue
# (2 servers), that cell is started there with `run_confirm.sh cell`. Cells start in plan
# order (Mistral 4/8/16-bit, then Qwen 4/8/16-bit); the number of servers changes speed only.
# E3 (card replays) is NOT started here. Log: runs/confirm/_logs/progress.log.
set -uo pipefail
cd "$(dirname "$0")/.."
LOGS=runs/confirm/_logs
QUEUE=(mistral_q4 mistral_q8 mistral_16 qwen_q4 qwen_q8 qwen_16)
# GB per server incl. context memory (pilots and earlier jobs, rounded up)
declare -A NEED=([mistral_q4]=28 [mistral_q8]=38 [mistral_16]=63 [qwen_q4]=22 [qwen_q8]=34 [qwen_16]=58)
SERVERS=2; MARGIN=6; COOLDOWN=720     # seconds to wait after a start (model load)
port=11600
log() { echo "SCHED $* $(date -u +%m-%dT%H:%M)" >> "$LOGS/progress.log"; }

unload_finished() {   # unload the model of every server whose stream is no longer running
  for f in "$LOGS"/ollama_serve_*.log; do
    p=${f##*_}; p=${p%.log}
    pgrep -f "localhost:$p " >/dev/null && continue
    for m in $(curl -s "localhost:$p/api/ps" | .venv-ucloud/bin/python -c "import json,sys;[print(m['name']) for m in json.load(sys.stdin)['models']]" 2>/dev/null); do
      curl -s "localhost:$p/api/generate" -d "{\"model\":\"$m\",\"keep_alive\":0}" >/dev/null && log "unloaded $m port $p"
    done
  done
}

log "start, queue: ${QUEUE[*]}"
last=0
while [ ${#QUEUE[@]} -gt 0 ]; do
  unload_finished
  if [ $(( $(date +%s) - last )) -ge $COOLDOWN ]; then
    key=${QUEUE[0]}; need=$(( ${NEED[$key]} * SERVERS + MARGIN ))
    read -r gpu free < <(nvidia-smi --query-gpu=index,memory.used,memory.total --format=csv,noheader,nounits |
      awk -F', ' '{f=($3-$2)*1.048576/1000; if (f>best) {best=f; g=$1}} END {printf "%d %d\n", g, best}')   # GB, as /api/ps reports
    if [ "$free" -ge "$need" ]; then
      log "starting $key on GPU $gpu ports $port-$((port + SERVERS - 1)) (free ${free} GB, need ${need})"
      bash ucloud/run_confirm.sh cell "$gpu" "$port" "$key" "$SERVERS" >> "$LOGS/scheduler.log" 2>&1
      QUEUE=("${QUEUE[@]:1}"); port=$((port + 10)); last=$(date +%s)
    fi
  fi
  sleep 120
done
log "all cells started"
while pgrep -f "retry 'cel[l]_" >/dev/null; do sleep 300; unload_finished; done
log "all E1/E2 cells finished"
