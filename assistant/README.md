# 내 비서 — 설치 가이드

> ⏸️ **보류됨 (2026-12-09)** — 텔레그램을 쓰지 않고, WhatsApp·LINE 연결은 현재 OpenJarvis 버전에서 답장이 동작하지 않아 보류했습니다. 대신 [`../briefing/`](../briefing/README.md) (카카오톡 아침 브리핑)으로 진행합니다.

휴대폰 **텔레그램**으로 대화하는 나만의 AI 비서입니다.
**Oracle Cloud 무료 서버**에서 24시간 돌아가고, 두뇌는 **Claude**를 씁니다.
엔진은 오픈소스 [OpenJarvis](https://github.com/open-jarvis/OpenJarvis)입니다 (Apache 2.0).

```
[내 휴대폰 텔레그램] ⇄ [텔레그램 서버] ⇄ [Oracle 무료 서버: OpenJarvis] ⇄ [Claude API]
                                              └ 기억 저장 (서버 디스크)
```

## 이번 1단계에서 되는 것 / 안 되는 것

| 기능 | 상태 |
|---|---|
| 대화·질문 답변 | ✅ |
| 나를 기억하기 (취향, 정보 저장) | ✅ |
| 웹 검색, 날씨 | ✅ |
| 일정·할 일 관리, 아침 브리핑 | ⏳ **2단계** — 구글 계정 연결이 필요해 따로 진행합니다 |

## 비용 (정직하게)

| 항목 | 비용 |
|---|---|
| Oracle Cloud 서버 | 무료 (Always Free 범위 안에서) |
| 텔레그램 | 무료 |
| Claude API | **사용한 만큼 유료**. 반드시 아래 0-2 단계에서 **월 사용 한도**를 정하세요 |

> 정확한 요금은 [Anthropic 가격 페이지](https://www.anthropic.com/pricing)에서 확인하세요. 비용을 줄이려면 `.env`의 `CLAUDE_MODEL`을 `claude-haiku-5-5`로 바꾸면 됩니다.

---

## 0. 준비물 (휴대폰·PC로 각 5~10분)

### 0-1. 텔레그램 봇 만들기
1. 텔레그램 앱에서 **@BotFather** 검색 → 대화 시작
2. `/newbot` 입력 → 봇 이름, 아이디(끝이 `bot`) 정하기
3. 받은 **토큰**(`123456:ABC...` 모양)을 메모 → `TELEGRAM_BOT_TOKEN`

### 0-2. 내 텔레그램 채팅 ID 알아내기
1. 텔레그램에서 **@userinfobot** 검색 → 아무 말이나 보내기
2. 알려주는 **Id 숫자**를 메모 → `TELEGRAM_CHAT_ID`
3. ⚠️ 이 ID에서 온 메시지에만 비서가 답합니다. 비워두면 봇을 찾은 누구나 내 요금으로 쓸 수 있어서, 비워두면 설치가 진행되지 않게 막아두었습니다.

### 0-3. Claude API 키 만들기
1. [console.anthropic.com](https://console.anthropic.com) 가입
2. **Billing**에서 결제수단 등록 후 소액 충전, **월 사용 한도(Spend limit)** 설정
3. **API Keys** → Create Key → 키(`sk-ant-...`)를 메모 → `ANTHROPIC_API_KEY`

### 0-4. Oracle Cloud 무료 서버 만들기
1. [oracle.com/cloud/free](https://www.oracle.com/cloud/free/) 가입 (카드 등록 필요, 무료 범위 안에서는 청구되지 않음)
2. **Compute → Instances → Create instance**
   - Image: **Ubuntu 22.04 또는 24.04**
   - Shape: **Ampere (VM.Standard.A1.Flex)** — ARM, CPU 2개 이상 / 메모리 12GB 이상 추천
   - SSH 키: "Generate a key pair" → **개인 키 파일을 꼭 다운로드**
3. 만들어지면 **Public IP 주소**를 메모

> ⚠️ 알려진 문제: 지역에 따라 "Out of capacity"(자리 없음)가 뜰 수 있습니다. 시간을 두고 다시 시도하거나, 아주 작은 x86 서버(VM.Standard.E2.1.Micro, 메모리 1GB)를 쓸 수 있습니다. 작은 서버도 스크립트가 스왑을 만들어주지만, 처음 빌드가 매우 느릴 수 있습니다.
> 열어야 할 포트는 없습니다. SSH(22번)만 쓰면 됩니다.

---

## 1. 서버 접속

PC 터미널(Windows는 PowerShell)에서 다음을 입력합니다.

```bash
ssh -i 다운받은_개인키_파일 ubuntu@서버_IP
```

## 2. 설치 파일 받기

```bash
sudo apt-get update && sudo apt-get install -y git
```

```bash
git clone -b claude/gracious-cray-9ypsjc https://github.com/nhk8406-png/Ai-codi-app.git ~/Ai-codi-app
```

## 3. 비밀 값 입력

```bash
cd ~/Ai-codi-app/assistant && cp .env.example .env && nano .env
```

0단계에서 메모한 값 3개(`ANTHROPIC_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`)를 채웁니다.
저장은 `Ctrl+O` → `Enter`, 나가기는 `Ctrl+X`입니다.

## 4. 설치 실행 (처음엔 10~30분)

```bash
bash setup.sh
```

스크립트는 Docker 설치 → OpenJarvis 빌드 → 비서 실행을 자동으로 진행합니다.
"완료!"가 나오면 휴대폰 텔레그램에서 **내 봇**에게 말을 걸어보세요.

예시:
- "안녕, 넌 누구야?"
- "내 이름은 ○○이고, 나는 아침형 인간이야. 기억해줘."
- "서울 오늘 날씨 어때?"

---

## 관리 명령

모두 `~/Ai-codi-app/assistant`에서 실행합니다. 권한 오류가 나면 앞에 `sudo `를 붙이세요.

| 하고 싶은 것 | 명령 |
|---|---|
| 상태 보기 | `docker compose ps` |
| 로그 보기 | `docker compose logs -f --tail 50` |
| 다시 시작 | `docker compose restart` |
| 멈추기 | `docker compose down` |
| 모델 바꾸기 | `.env`의 `CLAUDE_MODEL` 수정 → `docker compose up -d` |

기억과 대화 기록은 `assistant/data/` 폴더에 저장됩니다. 이 폴더를 지우면 비서가 모든 것을 잊습니다.

## 문제 해결

| 증상 | 확인할 것 |
|---|---|
| 봇이 대답을 안 함 | `docker compose logs --tail 50`에서 오류 확인. `TELEGRAM_CHAT_ID`가 내 ID와 맞는지 |
| 로그에 `401` / `authentication_error` | Claude API 키 오류, 또는 크레딧 부족 |
| 빌드 중 멈춤 / `Killed` | 메모리 부족. 더 큰 Shape로 만들거나 `bash setup.sh` 재실행 |
| `permission denied ... docker.sock` | 한 번 로그아웃 후 다시 접속, 또는 명령 앞에 `sudo` |

---

## 검증 상태 (정직하게)

| 항목 | 상태 |
|---|---|
| 설정 파일이 OpenJarvis에서 정상 로드됨, 도구 8개 모두 존재 | ✅ 확인함 |
| 서버 시작 → 텔레그램 채널·Claude 엔진·orchestrator 에이전트 연결 | ✅ 확인함 (가짜 키로) |
| 요청이 지정한 Claude 모델로 Anthropic에 전달됨 | ✅ 확인함 (가짜 키라 401 응답, 경로는 정상) |
| 공식 기본 이미지가 ARM(Oracle Ampere)을 지원함 | ✅ 확인함 |
| 실제 텔레그램 메시지 주고받기 | ❌ 개발 환경에서 텔레그램 접속이 막혀 **미검증** |
| Docker 이미지 전체 빌드 | ❌ 개발 환경 네트워크 제약으로 **미검증** (OpenJarvis 공식 Dockerfile 사용) |
| `setup.sh` 실제 서버 실행 | ❌ **미검증** — 처음 실행 때 오류가 나면 로그를 알려주세요 |

## 알아둘 점
- OpenJarvis 버전은 검증한 커밋 `4138ca7`로 고정했습니다. 업데이트는 `setup.sh`의 `OPENJARVIS_COMMIT`을 바꿔서 합니다.
- OpenJarvis 모델 목록에 아직 없는 최신 Claude 모델(Sonnet 5.5)은 설정 파일에만 적으면 옛 모델로 바뀌어 실행됩니다. 그래서 서버 시작 옵션(`--model`)으로 고정했습니다.
- 사용 통계 외부 전송은 꺼두었습니다(`[analytics] enabled = false`).
- 이 저장소는 **공개** 저장소입니다. `.env`(비밀 값)와 `data/`(기억)는 `.gitignore`로 올라가지 않게 막아두었지만, 절대 직접 올리지 마세요.
