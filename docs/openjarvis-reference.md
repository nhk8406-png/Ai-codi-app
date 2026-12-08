# OpenJarvis 설계 참고 노트 (Ai-codi-app용)

- 분석 대상: [open-jarvis/OpenJarvis](https://github.com/open-jarvis/OpenJarvis) (Apache 2.0)
- 분석 시점: 2026-12-08 `main` 최신 커밋 (shallow clone)
- 목적: Ai-codi-app 설계 시 **가져올 만한 구조와 패턴**을 정리하고, 가져오지 않을 것도 명시
- 원칙: 코드를 복사하지 않고 **설계 아이디어만 참고**합니다. 코드 일부를 가져올 경우 Apache 2.0 고지(LICENSE, NOTICE)를 유지해야 합니다.

---

## 1. OpenJarvis 핵심 구조 한눈에

OpenJarvis는 "로컬 우선 개인 AI"를 위해 다섯 개의 기본 요소(primitive)로 나뉩니다.

| 요소 | 역할 | 핵심 인터페이스 (원본 경로) |
|---|---|---|
| Intelligence | 모델 카탈로그·메타데이터 | `intelligence/model_catalog.py` |
| Engine | 실제 추론 실행 (Ollama, vLLM, llama.cpp, Cloud) | `engine/_stubs.py` → `InferenceEngine`: `generate / stream / list_models / health` |
| Agents | 질의 처리 방식 (단발, 도구 루프, ReAct 등) | `agents/_stubs.py` → `BaseAgent.run()`, `ToolUsingAgent` |
| Memory | 문서·지식 저장과 검색 (SQLite FTS5 기본, FAISS, BM25, Hybrid) | `memory/`, `tools/storage/` |
| Learning | 실행 기록(Trace) 기반 라우팅·개선 | `learning/_stubs.py` → `RouterPolicy.select_model()` |

모든 요소를 **ABC(추상 클래스) + 데코레이터 레지스트리**로 연결합니다.

```python
# core/registry.py 의 패턴 (요약)
@EngineRegistry.register("ollama")
class OllamaEngine(InferenceEngine): ...

EngineRegistry.create("ollama")   # 이름으로 생성
```

질의 흐름(`docs/architecture/query-flow.md`):

```
설정 로드 → 엔진 탐색 → (모델 미지정 시) 라우터가 모델 선택
→ 에이전트 실행: 메모리 검색 → 컨텍스트 주입 → [추론 ↔ 도구 호출] 반복
→ 텔레메트리 기록 → Trace 저장 → 응답
```

---

## 2. Ai-codi-app에 가져올 패턴 (우선순위 순)

### ① 모델 공급자 추상화 (Engine ABC) — **강력 추천**
- 인터페이스 하나(`generate`, `stream`, `health`)로 로컬·클라우드 모델을 교체 가능하게 합니다.
- 효과: 개발 초기에는 클라우드 API로 빠르게 만들고, 나중에 비용이나 프라이버시 문제가 생기면 로컬 모델로 바꿔도 앱 코드는 그대로 둘 수 있습니다.
- `health()` 기반 **자동 폴백**(기본 엔진이 죽으면 다른 엔진 사용)도 함께 가져올 만합니다.

### ② 레지스트리 패턴 — **추천**
- 새 기능(도구, 추천기, 데이터 소스)을 "파일 하나 추가 + 데코레이터" 방식으로 붙입니다.
- 주의: 작은 앱에서는 과설계가 될 수 있습니다. 확장 지점이 3개 이상 생길 때 도입하는 것이 적절합니다.

### ③ 도구(Tool) 규격 — **추천**
- `BaseTool.spec()` → `ToolSpec`, `execute()` → `ToolResult`, `to_openai_function()`로 LLM 함수 호출 스키마 자동 생성 (`tools/_stubs.py`).
- 앱의 기능(예: 날씨 조회, 옷장 검색, 일정 확인)을 LLM이 호출할 수 있는 도구로 표준화하기 좋습니다.

### ④ 규칙 기반 라우터 → 나중에 학습 기반으로 — **추천**
- `learning/routing/router.py`의 `HeuristicRouter`는 단순 규칙으로 모델을 고릅니다.
  - 쉬운 질문(복잡도 ≤ 0.20) → 작은 모델, 어려운 질문·추론 → 큰 모델, 급할 때 → 작은 모델
- 비용 절감에 효과가 크고 구현이 단순합니다. 처음에는 규칙으로 시작하고 데이터가 쌓이면 학습형으로 바꾸는 순서도 그대로 따를 만합니다.

### ⑤ 실행 기록(Trace) 저장 — **추천 (초기부터)**
- 모든 요청의 단계(모델 선택, 검색 결과, 도구 호출, 응답, 지연, 비용)를 저장합니다.
- 나중에 품질 개선, 라우팅 학습, 버그 분석의 근거 데이터가 됩니다. **처음부터 남겨야 나중에 쓸 수 있습니다.**
- 단, 사용자 데이터가 포함되므로 저장 범위·보관 기간·삭제 기능을 처음부터 정해야 합니다.

### ⑥ 페르소나·사용자 정보 파일 분리 — **선택**
- `SOUL.md`(AI 성격), `USER.md`(사용자 정보), `MEMORY.md`(기억)를 시스템 프롬프트에 **덧붙이는** 구조 (`agents/_stubs.py` `_apply_persona`).
- 사용자 취향·프로필을 프롬프트와 분리해 관리하는 아이디어로 유용합니다.

### ⑦ 스킬(Skill) 카탈로그 — **나중에**
- 재사용 가능한 작업 절차를 manifest(이름, 설명, 단계, 태그)로 정의하고 에이전트가 골라 쓰게 합니다 (`skills/types.py`).
- 기능이 많아진 뒤에 도입해도 늦지 않습니다.

### ⑧ 사용 통계 동의 방식 — **추천 (정책)**
- 기본은 꺼둔 상태로 시작하고, 명시적으로 동의할 때만 켭니다. 대화 내용은 수집하지 않고 보관 기간을 문서화합니다 (`docs/telemetry.md`).
- 개인정보 관련 신뢰를 얻는 데 좋은 기준입니다.

---

## 3. 가져오지 않을 것

| 항목 | 이유 |
|---|---|
| 에이전트 9종 전체 | 대부분 연구용. 앱에는 "단발 응답 + 도구 호출 루프" 두 가지면 충분할 가능성이 높음 |
| 다중 로컬 엔진(vLLM, SGLang, MLX 등) | 서버·하드웨어 요구가 큼. 모바일·웹 앱에는 부적합 |
| 하드웨어 자동 감지 | 데스크톱 로컬 실행 전제. 일반 앱에는 불필요 |
| GRPO·SFT 등 학습 파이프라인 | 데이터와 GPU가 충분히 쌓인 뒤의 일 |
| 코드 실행 샌드박스 | 앱 목적과 무관하고 보안 부담이 큼 |

---

## 4. Ai-codi-app 최소 아키텍처 제안 (초안)

> ⚠️ **가정:** "codi"를 *패션 코디 추천*으로 가정했습니다. 앱 목적이 다르면 이 절은 다시 써야 합니다.

```
[클라이언트 앱]
      │
[API 서버]
  ├─ ModelProvider (①)     : cloud / local 교체 가능, health 폴백
  ├─ Router (④)            : 질의 난이도 → 작은/큰 모델 선택
  ├─ Agent                 : 단발 응답 | 도구 호출 루프
  │    └─ Tools (③)        : weather, wardrobe_search, calendar ...
  ├─ Profile (⑥)           : 사용자 취향·체형·선호 스타일 (프롬프트와 분리)
  ├─ Memory                : 옷장 아이템·과거 코디 검색 (SQLite FTS → 필요 시 벡터)
  └─ TraceStore (⑤)        : 요청별 기록, 사용자 피드백(좋아요/싫어요) 연결
```

단계별 도입 순서:
1. ModelProvider + 단발 응답 + TraceStore
2. Tools(날씨·옷장) + 도구 호출 루프
3. Profile·Memory로 개인화
4. 규칙 라우터로 비용 최적화
5. 피드백 데이터가 쌓이면 학습형 라우팅·추천 개선

---

## 5. 다음 결정이 필요한 것

- [ ] 앱의 정확한 목적 (패션 코디 맞는지)
- [ ] 플랫폼: 모바일(iOS/Android) / 웹 / 둘 다
- [ ] 서버 언어: Python(FastAPI, OpenJarvis와 같은 생태계) vs TypeScript(Node)
- [ ] 모델: 클라우드 API부터 시작할지, 로컬 모델이 필수인지
- [ ] 사용자 데이터(사진, 체형 등) 저장 위치와 동의 정책
