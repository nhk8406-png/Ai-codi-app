#!/usr/bin/env bash
# 내 비서 설치 스크립트 — Oracle Cloud (Ubuntu 22.04/24.04, ARM 또는 x86) 용
# 사용법:  cd ~/Ai-codi-app/assistant && cp .env.example .env && nano .env && bash setup.sh
# 여러 번 실행해도 안전합니다 (이미 된 단계는 건너뜀).
set -euo pipefail

# OpenJarvis 버전 고정 (이 설정을 검증한 커밋)
OPENJARVIS_REPO="https://github.com/open-jarvis/OpenJarvis.git"
OPENJARVIS_COMMIT="4138ca7802fdf95ce9fd6d84d0d4784fe68c88c0"
BASE_IMAGE="openjarvis-base:${OPENJARVIS_COMMIT:0:7}"

HERE="$(cd "$(dirname "$0")" && pwd)"
SRC_DIR="$HOME/openjarvis-src"
cd "$HERE"

say()  { printf '\n\033[1;36m▶ %s\033[0m\n' "$*"; }
fail() { printf '\n\033[1;31m✖ %s\033[0m\n' "$*" >&2; exit 1; }

# ── 1. .env 확인 ─────────────────────────────────────────────
say "1/6 설정 파일(.env) 확인"
[ -f .env ] || fail ".env 가 없습니다.  cp .env.example .env  후 nano .env 로 값을 채우세요."
set -a; . ./.env; set +a
[ -n "${ANTHROPIC_API_KEY:-}" ]  || fail ".env 에 ANTHROPIC_API_KEY 를 넣으세요."
[ -n "${TELEGRAM_BOT_TOKEN:-}" ] || fail ".env 에 TELEGRAM_BOT_TOKEN 을 넣으세요."
[[ "${TELEGRAM_CHAT_ID:-}" =~ ^-?[0-9]+$ ]] || fail ".env 의 TELEGRAM_CHAT_ID 는 숫자여야 합니다 (@userinfobot 으로 확인)."

if [ -z "${OPENJARVIS_API_KEY:-}" ]; then
  key="$(openssl rand -hex 32)"
  sed -i "s/^OPENJARVIS_API_KEY=.*/OPENJARVIS_API_KEY=${key}/" .env
  echo "  서버 내부 API 비밀번호를 자동 생성했습니다."
fi
chmod 600 .env

# ── 2. 메모리가 작으면 스왑 추가 (빌드 중 멈춤 방지) ───────────
say "2/6 메모리 확인"
mem_mb=$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)
if [ "$mem_mb" -lt 4000 ] && ! swapon --show | grep -q /swapfile; then
  echo "  메모리 ${mem_mb}MB → 4GB 스왑 파일을 만듭니다."
  sudo fallocate -l 4G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
else
  echo "  메모리 ${mem_mb}MB — 충분합니다."
fi

# ── 3. Docker 설치 ───────────────────────────────────────────
say "3/6 Docker 설치"
if ! command -v docker >/dev/null 2>&1; then
  sudo apt-get update
  sudo apt-get install -y docker.io docker-compose-v2 git openssl
  sudo systemctl enable --now docker
fi
DOCKER="docker"
if ! docker info >/dev/null 2>&1; then
  sudo usermod -aG docker "$USER" || true
  DOCKER="sudo docker"
fi
$DOCKER compose version >/dev/null 2>&1 || fail "docker compose 가 없습니다:  sudo apt-get install -y docker-compose-v2"

# ── 4. OpenJarvis 공식 이미지 빌드 (처음 한 번, 10~30분) ───────
say "4/6 OpenJarvis 이미지 빌드"
if ! $DOCKER image inspect "$BASE_IMAGE" >/dev/null 2>&1; then
  if [ ! -d "$SRC_DIR/.git" ]; then
    git clone "$OPENJARVIS_REPO" "$SRC_DIR"
  fi
  git -C "$SRC_DIR" fetch --quiet origin "$OPENJARVIS_COMMIT" || git -C "$SRC_DIR" fetch --quiet origin
  git -C "$SRC_DIR" checkout --quiet "$OPENJARVIS_COMMIT"
  $DOCKER build -f "$SRC_DIR/deploy/docker/Dockerfile" -t "$BASE_IMAGE" "$SRC_DIR"
else
  echo "  이미 있습니다: $BASE_IMAGE"
fi

# ── 5. 비서 설정 파일 준비 ───────────────────────────────────
say "5/6 비서 설정 준비"
mkdir -p data
if [ ! -f data/config.toml ]; then
  sed "s/__MY_TELEGRAM_CHAT_ID__/${TELEGRAM_CHAT_ID}/" config/config.toml > data/config.toml
  echo "  data/config.toml 생성 (내 채팅 ID만 허용)"
else
  echo "  data/config.toml 이 이미 있어 그대로 둡니다."
fi
# 컨테이너는 보안을 위해 일반 사용자(uid 10001)로 실행됩니다.
sudo chown -R 10001:10001 data

# ── 6. 실행 ─────────────────────────────────────────────────
say "6/6 비서 실행"
$DOCKER compose up -d --build

sleep 20
if curl -fsS http://127.0.0.1:8000/health >/dev/null 2>&1; then
  say "완료! 휴대폰 텔레그램에서 내 봇에게 말을 걸어보세요."
else
  say "서버가 아직 준비 중이거나 문제가 있습니다. 아래 명령으로 로그를 확인하세요:"
  echo "  $DOCKER compose logs --tail 50"
fi
echo
echo "자주 쓰는 명령:"
echo "  상태 보기   : $DOCKER compose ps"
echo "  로그 보기   : $DOCKER compose logs -f --tail 50"
echo "  다시 시작   : $DOCKER compose restart"
echo "  멈추기      : $DOCKER compose down"
