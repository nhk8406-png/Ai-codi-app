#!/usr/bin/env bash
# 아침 브리핑 설치 — Oracle Cloud Ubuntu 서버용. 여러 번 실행해도 안전합니다.
# 사용법:  cd ~/Ai-codi-app/briefing && bash setup.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"

say()  { printf '\n\033[1;36m▶ %s\033[0m\n' "$*"; }
fail() { printf '\n\033[1;31m✖ %s\033[0m\n' "$*" >&2; exit 1; }

say "1/4 기본 확인"
command -v python3 >/dev/null || { sudo apt-get update && sudo apt-get install -y python3; }
python3 -c 'import sys; assert sys.version_info >= (3, 9)' || fail "Python 3.9 이상이 필요합니다"
[ -f .env ] || fail ".env 가 없습니다:  cp .env.example .env && nano .env"
chmod 600 .env
mkdir -p data && chmod 700 data

say "2/4 서버 시간대를 한국 시간으로"
if [ "$(timedatectl show -p Timezone --value 2>/dev/null)" != "Asia/Seoul" ]; then
  sudo timedatectl set-timezone Asia/Seoul
fi
echo "  지금 서버 시간: $(date '+%Y-%m-%d %H:%M %Z')"

say "3/4 인증 상태"
[ -f data/kakao_token.json ]  && echo "  카카오: ✅" || echo "  카카오: ❌  →  python3 authorize.py kakao"
[ -f data/google_token.json ] && echo "  구글:   ✅" || echo "  구글:   ❌  →  python3 authorize.py google  (캘린더·할 일이 필요 없으면 생략 가능)"

say "4/4 매일 자동 실행 등록"
time_str="$(grep -E '^BRIEFING_TIME=' .env | cut -d= -f2 | tr -d ' "' || true)"
time_str="${time_str:-07:00}"
[[ "$time_str" =~ ^([01]?[0-9]|2[0-3]):([0-5][0-9])$ ]] || fail "BRIEFING_TIME 형식이 틀립니다 (예: 07:00)"
hour=$((10#${BASH_REMATCH[1]})); minute=$((10#${BASH_REMATCH[2]}))
line="$minute $hour * * * cd $HERE && /usr/bin/env python3 briefing.py >> $HERE/data/briefing.log 2>&1"
{ crontab -l 2>/dev/null | grep -v "briefing.py" || true; echo "$line"; } | crontab -
echo "  매일 $(printf '%02d:%02d' "$hour" "$minute") (한국 시간)에 실행됩니다."

say "완료"
echo "시험해 보기 (전송 안 함):  python3 briefing.py --dry-run"
echo "지금 바로 한 번 보내기  :  python3 briefing.py"
echo "실행 기록 보기          :  tail -n 50 data/briefing.log"
