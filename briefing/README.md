# 아침 브리핑 — 설치 가이드

매일 아침 **날씨·미세먼지 / 오늘 일정 / 할 일 / Gmail / 뉴스**를 모아 **Claude가 요약**하고, **카카오톡 "나와의 채팅"**으로 보내줍니다.

```
[Oracle 무료 서버] 매일 07:00
   ├─ 날씨·미세먼지 ← Open-Meteo (무료, 키 없음)
   ├─ 일정·할 일    ← 구글 캘린더 / 구글 Tasks (읽기 전용)
   ├─ 메일          ← Gmail (읽기 전용, '읽음' 처리 안 함)
   ├─ 뉴스          ← 연합뉴스 RSS (주요·경제·사회)
   └─ Claude 요약 → 카카오톡 나와의 채팅
```

## 받게 될 메시지 예시
> ☀️ 좋은 아침! 서울 지금 -2°C, 오늘 약한 눈(최저 -5° / 최고 3°), 강수확률 60%. 미세먼지 보통. 두꺼운 외투와 우산 챙기세요.
>
> 📅 오늘 일정: 10:00 팀 회의(3층), 종일 엄마 생신
>
> ✅ 할 일: ⚠️보고서 제출(기한 지남), 우유 사기
>
> 📧 메일: 김부장 — 견적서 확인 요청, 내일까지 회신 필요

카카오 메시지는 한 통에 **최대 200자**라서, 브리핑은 4~8통으로 나뉘어 옵니다.

## 비용
| 항목 | 비용 |
|---|---|
| 서버(Oracle), 날씨, 뉴스, 카카오, 구글 | 무료 |
| Claude API | 하루 1번 요약이라 **소액**입니다. 정확한 요금은 [Anthropic 가격표](https://www.anthropic.com/pricing)에서 확인하세요. 키를 만들 때 **월 사용 한도**를 꼭 정하세요 |

---

## 준비 (한 번만, 합계 약 40분)

### A. Claude API 키 (5분)
1. [console.anthropic.com](https://console.anthropic.com) 가입 → **Billing**에서 결제수단 등록, 소액 충전, **월 한도 설정**
2. **API Keys → Create Key** → `ANTHROPIC_API_KEY`

### B. 카카오 앱 (10분) — 카카오톡으로 받기
1. [developers.kakao.com](https://developers.kakao.com) → 카카오 계정으로 로그인 → **내 애플리케이션 → 애플리케이션 추가**
   - 앱 이름 예: `아침브리핑`
2. **앱 키**의 **REST API 키** → `KAKAO_REST_API_KEY`
3. **카카오 로그인** 메뉴 → **활성화 ON**
4. **카카오 로그인 → Redirect URI**에 정확히 이 주소를 등록합니다:
   ```
   http://localhost:8080/kakao
   ```
5. **동의항목** → **카카오톡 메시지 전송(talk_message)** → **선택 동의**로 설정
6. **보안 → Client Secret**이 켜져 있다면, 그 값 → `KAKAO_CLIENT_SECRET` (꺼져 있으면 비워둠)

> 카카오 개발자 사이트의 메뉴 이름은 바뀔 수 있습니다. 못 찾으면 화면을 캡처해서 물어보세요.

### C. 구글 캘린더·할 일 연결 (15분)
1. [console.cloud.google.com](https://console.cloud.google.com) → 새 프로젝트 만들기 (이름 예: `briefing`)
2. **API 및 서비스 → 라이브러리**에서 **Google Calendar API**, **Google Tasks API**를 각각 **사용 설정**
3. **OAuth 동의 화면**(Google Auth Platform)
   - 사용자 유형: **외부**, 앱 이름·이메일 입력
   - 테스트 사용자에 **내 Gmail 주소** 추가
   - ⚠️ 마지막에 게시 상태를 **"프로덕션으로 게시"(In production)**로 바꾸세요. **"테스트"** 상태로 두면 **7일마다 인증이 풀립니다.** 검증받지 않은 앱이라 로그인할 때 경고가 뜨는데, 내가 만든 앱이므로 **고급 → 이동**을 누르면 됩니다.
4. **사용자 인증 정보 → 사용자 인증 정보 만들기 → OAuth 클라이언트 ID**
   - 애플리케이션 유형: **데스크톱 앱**
   - 받은 **클라이언트 ID** → `GOOGLE_CLIENT_ID`, **클라이언트 보안 비밀번호** → `GOOGLE_CLIENT_SECRET`

### D. Gmail 앱 비밀번호 (5분)
1. 구글 계정 → **보안** → **2단계 인증**을 켭니다 (필수)
2. [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords) → 이름 `briefing` → 생성
3. 16자리 비밀번호 → `GMAIL_APP_PASSWORD`, 내 Gmail 주소 → `GMAIL_ADDRESS`

> Gmail은 읽기만 합니다. 메일을 '읽음'으로 바꾸지 않고, **기본(Primary) 탭** 메일만 봅니다. 프로모션·소셜 탭은 보지 않습니다.

### E. Oracle Cloud 무료 서버 (20~30분)
1. [oracle.com/cloud/free](https://www.oracle.com/cloud/free/) 가입 (카드 등록 필요, 무료 범위 안에서는 청구되지 않음)
2. **Compute → Instances → Create instance**
   - Image: **Ubuntu 22.04 또는 24.04**
   - Shape: 아무거나 괜찮습니다. 이 프로그램은 아주 가벼워서 **가장 작은 무료 서버(1GB)로도 충분**합니다
   - SSH 키: **Generate a key pair** → **개인 키 파일을 꼭 다운로드**
3. **Public IP 주소** 메모. 열어야 할 포트는 없습니다.

---

## 설치 (서버에서 10분)

**1. 서버 접속** (PC 터미널 / Windows는 PowerShell)
```bash
ssh -i 다운받은_개인키_파일 ubuntu@서버_IP
```

**2. 파일 받기**
```bash
sudo apt-get update && sudo apt-get install -y git
```
```bash
git clone -b claude/gracious-cray-9ypsjc https://github.com/nhk8406-png/Ai-codi-app.git ~/Ai-codi-app
```

**3. 비밀 값 입력** — 준비 단계에서 모은 값을 넣습니다 (저장 `Ctrl+O` → `Enter`, 나가기 `Ctrl+X`)
```bash
cd ~/Ai-codi-app/briefing && cp .env.example .env && nano .env
```

**4. 카카오 인증** — 화면 안내대로 주소를 열고, 오류 페이지의 주소를 붙여넣습니다
```bash
python3 authorize.py kakao
```
성공하면 카카오톡 **나와의 채팅**에 "✅ 아침 브리핑 연결 완료!"가 옵니다.

**5. 구글 인증** (캘린더·할 일)
```bash
python3 authorize.py google
```

**6. 자동 실행 등록**
```bash
bash setup.sh
```

**7. 시험** — 먼저 화면으로 확인하고, 괜찮으면 실제로 보내봅니다
```bash
python3 briefing.py --dry-run
```
```bash
python3 briefing.py
```

이제 매일 아침 7시에 자동으로 옵니다. 🎉

---

## 바꾸고 싶을 때
| 바꿀 것 | 방법 |
|---|---|
| 시간 | `.env`의 `BRIEFING_TIME` 수정 → `bash setup.sh` |
| 지역 | `.env`의 `WEATHER_NAME`, `WEATHER_LAT`, `WEATHER_LON` (위도·경도는 구글 지도에서 확인) |
| 뉴스 분야 | `.env`의 `NEWS_FEEDS` (연합뉴스 RSS 목록: https://www.yna.co.kr/rss) |
| 요약 비용 줄이기 | `CLAUDE_MODEL=claude-haiku-5-5` |
| 자동 실행 멈추기 | `crontab -e`에서 `briefing.py` 줄 삭제 |

## 문제 해결
- 실행 기록 보기: `tail -n 50 ~/Ai-codi-app/briefing/data/briefing.log`
- 원본 데이터만 보기 (어디가 문제인지 확인): `python3 briefing.py --raw`
- 한 항목이 실패해도 나머지는 정상으로 보내고, 실패한 항목에는 "가져오지 못함"이라고 표시합니다. Claude 요약이 실패하면 원본을 그대로 보냅니다.

| 증상 | 원인·해결 |
|---|---|
| 카카오 `401` / `-401` | 인증이 풀렸습니다. `python3 authorize.py kakao` 다시 실행 |
| 카카오 `-402` / `insufficient scopes` | 동의항목의 talk_message 설정 확인 후 다시 인증 |
| 구글 `invalid_grant` | 앱이 "테스트" 상태라 7일 만에 풀린 것. 프로덕션으로 게시 후 `python3 authorize.py google` |
| Gmail `AUTHENTICATIONFAILED` | 앱 비밀번호 확인 (일반 비밀번호는 안 됨) |
| Claude `401` / `credit` | API 키 또는 크레딧 확인 |

## 검증 상태 (정직하게)
| 항목 | 상태 |
|---|---|
| 전체 흐름 (수집 → 요약 → 200자 분할 → 전송, 실패 시 대체 동작, 토큰 갱신 저장) | ✅ 가짜 데이터로 시험 통과 |
| 한글 메일 제목·보낸 사람 해독, HTML 메일 본문 정리 | ✅ 시험 통과 |
| 자동 실행 등록 (여러 번 실행해도 중복 없음) | ✅ 시험 통과 |
| 실제 날씨·뉴스·카카오·구글·Gmail 서버와 통신 | ❌ **미검증**. 개발 환경에서 해당 사이트 접속이 막혀 있었습니다. 처음 실행할 때 오류가 나면 화면 내용을 알려주세요 |

## 보안 메모
- 비밀 값은 서버의 `.env`와 `data/`(인증 토큰)에만 저장됩니다. 둘 다 본인만 읽을 수 있게 권한을 막고, 깃허브에 올라가지 않게 `.gitignore`에 넣어두었습니다.
- 구글은 **읽기 전용** 권한만 요청합니다. 일정을 바꾸거나 메일을 보낼 수 없습니다.
- 이 저장소는 **공개** 저장소입니다. `.env`를 직접 올리지 마세요.
