#!/usr/bin/env bash
# UCloud: start the remaining E1 cells (Mistral, then Qwen) as GPU memory frees up.
# Approved by Tereza 2026-12-04, after the first Gemma workshops showed enough GPU hours.
#
#   setsid nohup bash ucloud/schedule_confirm.sh > /dev/null 2>&1 &
#
# Every 2 minutes: (1) a server whose stream has finished has its model unloaded, so its
# memory is free; (2) the first cell in the queue that fits at least 2 servers on the GPU with
# the most free memory is started there (up to 3 servers) with `run_confirm.sh cell`. The queue
# is in plan order (Mistral 4/8/16-bit, then Qwen 4/8/16-bit); a cell that does not fit yet is
# passed over for a smaller one, so GPUs do not sit idle. Servers change speed only.
# E3 (card replays) is NOT started here. Log: runs/confirm/_logs/progress.log.
set -uo pipefail
cd "$(dirname "$0")/.."
LOGS=runs/confirm/_logs
QUEUE=(mistral_q4 mistral_q8 mistral_16 qwen_q4 qwen_q8 qwen_16)
# GB per server incl. context memory (pilots and earlier jobs, rounded up)
declare -A NEED=([mistral_q4]=28 [mistral_q8]=38 [mistral_16]=63 [qwen_q4]=22 [qwen_q8]=34 [qwen_16]=58)
MIN_SERVERS=2; MAX_SERVERS=3; MARGIN=6; COOLDOWN=720     # seconds to wait after a start (model load)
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
    read -r gpu free < <(nvidia-smi --query-gpu=index,memory.used,memory.total --format=csv,noheader,nounits |
      awk -F', ' '{f=($3-$2)*1.048576/1000; if (f>best) {best=f; g=$1}} END {printf "%d %d\n", g, best}')   # GB, as /api/ps reports
    for i in "${!QUEUE[@]}"; do
      key=${QUEUE[$i]}; n=$(( (free - MARGIN) / ${NEED[$key]} )); [ $n -gt $MAX_SERVERS ] && n=$MAX_SERVERS
      [ $n -ge $MIN_SERVERS ] || continue
      log "starting $key on GPU $gpu, $n servers, ports $port-$((port + n - 1)) (free ${free} GB, ${NEED[$key]} each)"
      bash ucloud/run_confirm.sh cell "$gpu" "$port" "$key" "$n" >> "$LOGS/scheduler.log" 2>&1
      unset "QUEUE[$i]"; QUEUE=("${QUEUE[@]}"); port=$((port + 10)); last=$(date +%s)
      break
    done
  fi
  sleep 120
done
log "all cells started"
while pgrep -f "retry 'cel[l]_" >/dev/null; do sleep 300; unload_finished; done
log "all E1/E2 cells finished"
