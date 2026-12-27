#!/usr/bin/env bash
# MYELIN Hub 실행 자동화 — BE(FastAPI, myelin-hub) + FE(Vite dev server)
#
#   ./run_myelin.sh [start|stop|restart|status|logs] [옵션]     (기본: start)
#
#   --vault <path>    Vault 경로 (기본: $MYELIN_VAULT → ~/Vaults 아래 Vault 가 하나뿐이면 그것)
#   --be-port <n>     BE 포트 고정 (기본: 8787 부터 빈 포트 자동 선택)
#   --fe-port <n>     FE 포트 고정 (기본: 5173 부터 빈 포트 자동 선택)
#   --open            기동 후 브라우저 열기
#   -h, --help        도움말
#
# 두 서버 모두 127.0.0.1 에만 바인딩한다(Personal 모드). 백그라운드로 실행되며
# PID·로그는 .local/run/ 에 둔다. stop 은 이 스크립트가 띄운 프로세스만 종료한다.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WEB="$REPO/packages/myelin-hub/web"
RUN="${MYELIN_RUN_DIR:-$REPO/.local/run}"
HOST=127.0.0.1
WAIT_SECS=60

say() { echo "▸ $*"; }
die() { echo "✗ $*" >&2; exit 1; }
usage() { sed -n '2,13p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }

CMD=start; VAULT="${MYELIN_VAULT:-}"; BE_PORT=""; FE_PORT=""; OPEN=0
case "${1:-}" in start|stop|restart|status|logs) CMD="$1"; shift;; esac
while [[ $# -gt 0 ]]; do
  case "$1" in
    --vault|--be-port|--fe-port)
      [[ -n "${2:-}" ]] || die "$1 에 값이 필요합니다"
      case "$1" in --vault) VAULT="$2";; --be-port) BE_PORT="$2";; --fe-port) FE_PORT="$2";; esac
      shift 2;;
    --open) OPEN=1; shift;;
    -h|--help) usage; exit 0;;
    *) echo "✗ 알 수 없는 인자: $1" >&2; usage >&2; exit 2;;
  esac
done

# ── 프로세스 관리 ────────────────────────────────────────────────────────────
# <name>.pid 내용: "<pid> <커널 시작시각> <port>". 시작시각을 대조해 PID 재사용 오인 종료를 막는다.
start_time() { sed 's/^.*) //' "/proc/$1/stat" 2>/dev/null | awk '{print $20}'; }

read_pid() {  # → PID, PORT (살아 있는 우리 프로세스일 때만 성공)
  local started
  PID=""; PORT=""
  [[ -f "$RUN/$1.pid" ]] || return 1
  read -r PID started PORT < "$RUN/$1.pid" || return 1
  [[ "$PID" =~ ^[0-9]+$ && -n "$started" && "$(start_time "$PID")" == "$started" ]]
}

launch() {  # name port command...
  local name="$1" port="$2" pid; shift 2
  # setsid: 독립 프로세스 그룹 → 자식(esbuild 등)까지 함께 종료할 수 있다. 9>&-: 잠금 fd 상속 방지.
  setsid "$@" > "$RUN/$name.log" 2>&1 < /dev/null 9>&- &
  pid=$!
  echo "$pid $(start_time "$pid") $port" > "$RUN/$name.pid"
}

stop_one() {
  if ! read_pid "$1"; then rm -f "$RUN/$1.pid"; say "$1: 실행 중 아님"; return 0; fi  # 0 명시: EXIT trap 안의 빈 return 은 직전 실패 코드를 돌려준다
  kill -TERM -- "-$PID" 2>/dev/null || true
  for _ in {1..50}; do read_pid "$1" || break; sleep 0.1; done
  if read_pid "$1"; then kill -KILL -- "-$PID" 2>/dev/null || true; fi
  rm -f "$RUN/$1.pid"
  say "$1: 종료"
}
stop_all() { stop_one fe; stop_one be; }

wait_ready() {  # name url
  for ((i = 0; i < WAIT_SECS * 2; i++)); do
    read_pid "$1" || break
    if curl -fsS --noproxy '*' --max-time 2 -o /dev/null "$2" 2>/dev/null; then return 0; fi
    sleep 0.5
  done
  echo "✗ $1 기동 실패 — $RUN/$1.log 마지막 20줄:" >&2
  tail -n 20 "$RUN/$1.log" >&2 || true
  return 1
}

# ── 준비 ─────────────────────────────────────────────────────────────────────
port_busy() { [[ -n "$(ss -ltnH "sport = :$1")" ]]; }

pick_port() {  # requested default → stdout
  local p
  if [[ -n "$1" ]]; then
    [[ "$1" =~ ^[1-9][0-9]{0,4}$ ]] && (($1 <= 65535)) || die "잘못된 포트: $1"
    if port_busy "$1"; then die "포트 $1 은(는) 이미 사용 중입니다"; fi
    echo "$1"; return
  fi
  for ((p = $2; p < $2 + 100; p++)); do
    if ! port_busy "$p"; then echo "$p"; return; fi
  done
  die "$2 부터 100개 안에 빈 포트가 없습니다"
}

resolve_vault() {
  if [[ -z "$VAULT" ]]; then
    local found=() f
    for f in "$HOME"/Vaults/*/myelin.yaml; do
      if [[ -f "$f" ]]; then found+=("$(dirname "$f")"); fi
    done
    [[ ${#found[@]} -eq 1 ]] || die "Vault 를 정할 수 없습니다(~/Vaults 에서 ${#found[@]}개 발견) — --vault <path> 를 지정하세요"
    VAULT="${found[0]}"
  fi
  [[ -d "$VAULT" ]] || die "Vault 폴더가 없습니다: $VAULT"
  VAULT="$(cd "$VAULT" && pwd)"
  if [[ ! -f "$VAULT/myelin.yaml" ]]; then say "myelin.yaml 없음 → Hub 가 온보딩 화면으로 시작합니다"; fi
}

prepare() {
  local c
  for c in uv node npm curl ss setsid; do
    command -v "$c" >/dev/null || die "필요한 명령이 없습니다: $c"
  done
  # Makefile 과 동일: pyenv 3.12.11 혼합 설치는 asyncio 에서 segfault → 시스템 CPython 우선
  if [[ -z "${UV_PYTHON:-}" && -x /usr/bin/python3.12 ]]; then export UV_PYTHON=/usr/bin/python3.12; fi
  if [[ ! -x "$REPO/.venv/bin/myelin-hub" || "$REPO/uv.lock" -nt "$RUN/be.synced" ]]; then
    say "BE 의존성 동기화 (uv sync)"
    (cd "$REPO" && uv sync --all-packages --group dev)
    touch "$RUN/be.synced"
  fi
  if [[ ! -f "$WEB/node_modules/vite/bin/vite.js" || "$WEB/package-lock.json" -nt "$WEB/node_modules/.package-lock.json" ]]; then
    say "FE 의존성 설치 (npm ci)"
    (cd "$WEB" && npm ci --no-audit --no-fund)
  fi
}

# ── 명령 ─────────────────────────────────────────────────────────────────────
show_status() {  # 둘 다 실행 중이면 0, 아니면 1
  local rc=0 n
  for n in be fe; do
    if read_pid "$n"; then say "${n^^}: 실행 중  http://$HOST:$PORT  (pid $PID, 로그 $RUN/$n.log)"
    else say "${n^^}: 중지"; rc=1; fi
  done
  return $rc
}

cmd_start() {
  local be=0 fe=0
  if read_pid be; then be=1; fi
  if read_pid fe; then fe=1; fi
  if ((be && fe)); then say "이미 실행 중입니다 (설정을 바꾸려면 restart)"; show_status; return; fi
  resolve_vault
  prepare
  if ((be || fe)); then say "한쪽만 실행 중 → 정리 후 다시 시작"; stop_all; fi
  BE_PORT="$(pick_port "$BE_PORT" 8787)"
  FE_PORT="$(pick_port "$FE_PORT" 5173)"
  [[ "$BE_PORT" != "$FE_PORT" ]] || die "BE 와 FE 포트가 같습니다: $BE_PORT"

  trap 'stop_all >&2' EXIT          # 기동 도중 실패·Ctrl+C 시 반쪽 상태를 남기지 않는다
  trap 'exit 130' INT TERM
  say "Vault: $VAULT"
  say "BE 기동 (:$BE_PORT)"
  launch be "$BE_PORT" "$REPO/.venv/bin/myelin-hub" --vault "$VAULT" --host "$HOST" --port "$BE_PORT" --no-web
  wait_ready be "http://$HOST:$BE_PORT/api/health" || exit 1
  say "FE 기동 (:$FE_PORT → BE :$BE_PORT)"
  # -C: Tailwind 가 설정·content 경로를 현재 디렉터리 기준으로 찾는다
  launch fe "$FE_PORT" env -C "$WEB" MYELIN_HUB_PORT="$BE_PORT" \
    node node_modules/vite/bin/vite.js \
    --host "$HOST" --port "$FE_PORT" --strictPort
  # FE 프록시를 거쳐 BE 까지 닿는지 확인한다
  wait_ready fe "http://$HOST:$FE_PORT/api/health" || exit 1
  trap - EXIT INT TERM

  show_status
  say "접속: http://$HOST:$FE_PORT   종료: ./run_myelin.sh stop"
  if ((OPEN)); then xdg-open "http://$HOST:$FE_PORT" >/dev/null 2>&1 9>&- & fi
}

mkdir -p "$RUN"
case "$CMD" in
  start|stop|restart)
    exec 9> "$RUN/lock"
    flock -n 9 || die "다른 run_myelin.sh 가 실행 중입니다";;
esac
case "$CMD" in
  start) cmd_start;;
  stop) stop_all;;
  restart) resolve_vault; stop_all; cmd_start;;
  status) show_status;;
  logs) touch "$RUN/be.log" "$RUN/fe.log"; exec tail -n 40 -F "$RUN/be.log" "$RUN/fe.log";;
esac
