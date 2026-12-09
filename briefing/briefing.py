#!/usr/bin/env python3
"""아침 브리핑 — 날씨·일정·할 일·메일·뉴스를 모아 Claude가 요약하고 카카오톡 '나와의 채팅'으로 보냅니다.

외부 라이브러리 없이 Python 표준 라이브러리만 씁니다 (Ubuntu 기본 python3로 실행).

사용법:
    python3 briefing.py            # 모아서 요약하고 카카오톡으로 전송
    python3 briefing.py --dry-run  # 전송하지 않고 화면에만 출력 (시험용)
    python3 briefing.py --raw      # Claude 요약 없이 모은 원본만 출력 (문제 찾기용)
"""
from __future__ import annotations

import argparse
import datetime as dt
import email
import email.header
import email.utils
import html
import imaplib
import json
import re
import sys
import traceback
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
KST = dt.timezone(dt.timedelta(hours=9))
KAKAO_TEXT_LIMIT = 200  # 카카오 '나에게 보내기' 텍스트 템플릿의 글자 수 제한
UA = {"User-Agent": "morning-briefing/1.0"}


# ───────────────────────── 공통 ─────────────────────────
def load_env(path: Path = HERE / ".env") -> dict[str, str]:
    env: dict[str, str] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def http(url: str, *, data: dict | bytes | None = None, headers: dict | None = None,
         method: str | None = None, timeout: int = 20) -> bytes:
    body = data
    if isinstance(data, dict):
        body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, headers={**UA, **(headers or {})}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"HTTP {e.code} {url.split('?')[0]}: {detail}") from None


def http_json(url: str, **kw) -> dict:
    return json.loads(http(url, **kw).decode("utf-8"))


def now_kst() -> dt.datetime:
    return dt.datetime.now(KST)


def read_json(name: str) -> dict:
    p = DATA / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def write_json(name: str, obj: dict) -> None:
    DATA.mkdir(exist_ok=True)
    p = DATA / name
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    p.chmod(0o600)


# ───────────────────────── 날씨 (Open-Meteo, 키 불필요) ─────────────────────────
WMO_KO = {
    0: "맑음", 1: "대체로 맑음", 2: "구름 조금", 3: "흐림", 45: "안개", 48: "짙은 안개",
    51: "약한 이슬비", 53: "이슬비", 55: "강한 이슬비", 61: "약한 비", 63: "비", 65: "강한 비",
    66: "어는 비", 67: "강한 어는 비", 71: "약한 눈", 73: "눈", 75: "많은 눈", 77: "싸락눈",
    80: "소나기", 81: "강한 소나기", 82: "매우 강한 소나기", 85: "눈 소나기", 86: "강한 눈 소나기",
    95: "뇌우", 96: "우박 동반 뇌우", 99: "강한 우박 동반 뇌우",
}


def pm_grade(pm10: float | None, pm25: float | None) -> str:
    """환경부 기준 미세먼지 등급."""
    def g(v, cuts):
        if v is None:
            return None
        for limit, name in cuts:
            if v <= limit:
                return name
        return "매우나쁨"
    a = g(pm10, [(30, "좋음"), (80, "보통"), (150, "나쁨")])
    b = g(pm25, [(15, "좋음"), (35, "보통"), (75, "나쁨")])
    order = ["좋음", "보통", "나쁨", "매우나쁨"]
    grades = [x for x in (a, b) if x]
    return max(grades, key=order.index) if grades else "정보 없음"


def get_weather(env: dict) -> str:
    lat, lon = env.get("WEATHER_LAT", "37.5665"), env.get("WEATHER_LON", "126.9780")
    name = env.get("WEATHER_NAME", "서울")
    q = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "timezone": "Asia/Seoul", "forecast_days": 1,
        "current": "temperature_2m,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
    })
    w = http_json(f"https://api.open-meteo.com/v1/forecast?{q}")
    d, c = w["daily"], w.get("current", {})
    text = (f"{name} 날씨: 지금 {c.get('temperature_2m', '?')}°C, "
            f"오늘 {WMO_KO.get(d['weather_code'][0], '알 수 없음')}, "
            f"최저 {d['temperature_2m_min'][0]}°C / 최고 {d['temperature_2m_max'][0]}°C, "
            f"강수확률 최대 {d['precipitation_probability_max'][0]}%")
    try:
        aq = http_json("https://air-quality-api.open-meteo.com/v1/air-quality?" + urllib.parse.urlencode(
            {"latitude": lat, "longitude": lon, "timezone": "Asia/Seoul", "current": "pm10,pm2_5"}))
        cur = aq.get("current", {})
        text += f", 미세먼지 {pm_grade(cur.get('pm10'), cur.get('pm2_5'))}"
    except Exception:
        pass
    return text


# ───────────────────────── 구글 (캘린더·할 일) ─────────────────────────
def google_access_token(env: dict) -> str:
    tok = read_json("google_token.json")
    if not tok.get("refresh_token"):
        raise RuntimeError("구글 인증이 안 되어 있습니다:  python3 authorize.py google")
    r = http_json("https://oauth2.googleapis.com/token", data={
        "client_id": env["GOOGLE_CLIENT_ID"], "client_secret": env["GOOGLE_CLIENT_SECRET"],
        "refresh_token": tok["refresh_token"], "grant_type": "refresh_token",
    })
    return r["access_token"]


def fmt_event_time(ev: dict) -> str:
    start = ev.get("start", {})
    if "dateTime" in start:
        t = dt.datetime.fromisoformat(start["dateTime"].replace("Z", "+00:00")).astimezone(KST)
        return t.strftime("%H:%M")
    return "종일"


def get_calendar(env: dict, token: str) -> str:
    today = now_kst().replace(hour=0, minute=0, second=0, microsecond=0)
    q = urllib.parse.urlencode({
        "timeMin": today.isoformat(), "timeMax": (today + dt.timedelta(days=1)).isoformat(),
        "singleEvents": "true", "orderBy": "startTime", "maxResults": 20,
    })
    cal = urllib.parse.quote(env.get("GOOGLE_CALENDAR_ID", "primary"), safe="")
    r = http_json(f"https://www.googleapis.com/calendar/v3/calendars/{cal}/events?{q}",
                  headers={"Authorization": f"Bearer {token}"})
    events = [e for e in r.get("items", []) if e.get("status") != "cancelled"]
    if not events:
        return "오늘 일정 없음"
    return "\n".join(f"- {fmt_event_time(e)} {e.get('summary', '(제목 없음)')}"
                     + (f" @{e['location']}" if e.get("location") else "") for e in events)


def get_tasks(env: dict, token: str) -> str:
    auth = {"Authorization": f"Bearer {token}"}
    lists = http_json("https://tasks.googleapis.com/tasks/v1/users/@me/lists?maxResults=20", headers=auth)
    today = now_kst().date()
    lines = []
    for tl in lists.get("items", []):
        q = urllib.parse.urlencode({"showCompleted": "false", "showHidden": "false", "maxResults": 50})
        r = http_json(f"https://tasks.googleapis.com/tasks/v1/lists/{tl['id']}/tasks?{q}", headers=auth)
        for t in r.get("items", []):
            if t.get("status") == "completed" or not t.get("title", "").strip():
                continue
            mark = ""
            if t.get("due"):
                due = dt.date.fromisoformat(t["due"][:10])
                mark = " (기한 지남!)" if due < today else " (오늘까지)" if due == today else f" (~{due.month}/{due.day})"
            lines.append(f"- {t['title'].strip()}{mark}")
    return "\n".join(lines[:30]) if lines else "남은 할 일 없음"


# ───────────────────────── Gmail (IMAP + 앱 비밀번호) ─────────────────────────
def decode_header(v: str | None) -> str:
    if not v:
        return ""
    parts = []
    for text, enc in email.header.decode_header(v):
        if isinstance(text, bytes):
            try:
                text = text.decode(enc or "utf-8", "replace")
            except LookupError:
                text = text.decode("utf-8", "replace")
        parts.append(text)
    return " ".join("".join(parts).split())


def body_snippet(msg: email.message.Message, limit: int = 200) -> str:
    text = ""
    for part in msg.walk():
        ctype = part.get_content_type()
        if part.get_content_maintype() == "multipart" or part.get("Content-Disposition", "").startswith("attachment"):
            continue
        if ctype in ("text/plain", "text/html"):
            payload = part.get_payload(decode=True) or b""
            s = payload.decode(part.get_content_charset() or "utf-8", "replace")
            if ctype == "text/html":
                s = html.unescape(re.sub(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", s, flags=re.S | re.I))
            text = s
            if ctype == "text/plain":
                break
    return " ".join(text.split())[:limit]


def get_mail(env: dict) -> str:
    user, pw = env.get("GMAIL_ADDRESS", ""), env.get("GMAIL_APP_PASSWORD", "").replace(" ", "")
    if not user or not pw:
        raise RuntimeError(".env 에 GMAIL_ADDRESS / GMAIL_APP_PASSWORD 가 없습니다")
    hours = int(env.get("MAIL_HOURS", "24"))
    since = now_kst() - dt.timedelta(hours=hours)
    with imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=30) as m:
        m.login(user, pw)
        m.select("INBOX", readonly=True)  # 읽기 전용: 메일을 '읽음'으로 바꾸지 않음
        # 받은편지함의 '기본(Primary)' 탭만, 최근 메일 (광고·소셜 탭 제외)
        query = f'X-GM-RAW "category:primary newer_than:{max(1, hours // 24)}d"'
        try:
            typ, data = m.search(None, query)
        except imaplib.IMAP4.error:
            typ = "NO"
        if typ != "OK":
            typ, data = m.search(None, "SINCE", since.strftime("%d-%b-%Y"))
        ids = data[0].split()[-int(env.get("MAIL_MAX", "15")):]
        items = []
        for i in reversed(ids):
            typ, raw = m.fetch(i, "(BODY.PEEK[] FLAGS)")
            if typ != "OK" or not raw or not isinstance(raw[0], tuple):
                continue
            flags = raw[0][0].decode(errors="ignore")
            msg = email.message_from_bytes(raw[0][1])
            date = email.utils.parsedate_to_datetime(msg["Date"]) if msg["Date"] else None
            if date and date.tzinfo and date < since:
                continue
            sender = email.utils.parseaddr(decode_header(msg["From"]))
            unread = "" if "\\Seen" in flags else "[안읽음] "
            name = sender[0] or sender[1]
            items.append(f"- {unread}{name}: {decode_header(msg['Subject'])} | {body_snippet(msg)}")
    return "\n".join(items) if items else f"최근 {hours}시간 새 메일 없음"


# ───────────────────────── 뉴스 (RSS) ─────────────────────────
DEFAULT_FEEDS = ("주요|https://www.yna.co.kr/rss/news.xml,"
                 "경제|https://www.yna.co.kr/rss/economy.xml,"
                 "사회|https://www.yna.co.kr/rss/society.xml")


def parse_rss(xml_bytes: bytes, limit: int) -> list[str]:
    root = ET.fromstring(xml_bytes)
    titles = []
    for item in root.iter("item"):
        t = (item.findtext("title") or "").strip()
        if t:
            titles.append(html.unescape(t))
        if len(titles) >= limit:
            break
    return titles


def get_news(env: dict) -> str:
    per = int(env.get("NEWS_PER_FEED", "6"))
    out, errors = [], []
    for spec in env.get("NEWS_FEEDS", DEFAULT_FEEDS).split(","):
        if "|" not in spec:
            continue
        name, url = spec.split("|", 1)
        try:
            out.append(f"[{name.strip()}]\n" + "\n".join(f"- {t}" for t in parse_rss(http(url.strip()), per)))
        except Exception as e:
            errors.append(f"{name}: {e}")
    if not out:
        raise RuntimeError("; ".join(errors) or "뉴스 피드 없음")
    return "\n".join(out)


# ───────────────────────── Claude 요약 ─────────────────────────
SYSTEM_PROMPT = """너는 사용자의 개인 비서다. 아래 원본 자료로 한국어 아침 브리핑을 만든다.
규칙:
- 원본에 없는 사실을 지어내지 마라. 숫자·이름·시간은 원본 그대로 쓴다.
- '가져오지 못함'인 항목은 그렇다고 짧게 알린다.
- 카카오톡으로 보내므로 메시지 하나는 반드시 180자 이내, 이모지는 섹션 머리에만 1개.
- 순서: ① 인사+날씨(옷차림·우산 한마디) ② 오늘 일정 ③ 할 일(기한 지난 것·오늘까지 먼저) ④ 메일(중요하거나 답장 필요한 것 위주, 광고는 생략) ⑤ 뉴스(분야별 핵심 2~3개).
- 내용이 많으면 같은 섹션을 여러 메시지로 나눠도 된다. 전체 메시지는 8개 이하.
- 출력은 JSON 하나만: {"messages": ["...", "..."]}"""


def summarize(env: dict, raw: dict[str, str]) -> list[str]:
    today = now_kst()
    weekday = "월화수목금토일"[today.weekday()]
    user_text = f"오늘: {today:%Y-%m-%d} ({weekday})\n\n" + "\n\n".join(
        f"### {k}\n{v}" for k, v in raw.items())
    body = json.dumps({
        "model": env.get("CLAUDE_MODEL", "claude-sonnet-5-5"),
        "max_tokens": 2000,
        "system": SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": user_text}],
    }).encode()
    r = http_json("https://api.anthropic.com/v1/messages", data=body, timeout=90, headers={
        "x-api-key": env["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    })
    text = "".join(b.get("text", "") for b in r.get("content", []) if b.get("type") == "text")
    return extract_messages(text)


def extract_messages(text: str) -> list[str]:
    m = re.search(r"\{.*\}", text, re.S)
    if m:
        try:
            msgs = json.loads(m.group(0)).get("messages", [])
            msgs = [str(x).strip() for x in msgs if str(x).strip()]
            if msgs:
                return msgs
        except json.JSONDecodeError:
            pass
    return [p.strip() for p in text.split("\n\n") if p.strip()]


def fallback_messages(raw: dict[str, str]) -> list[str]:
    """Claude 호출이 실패하면 원본을 그대로 줄여서 보냅니다."""
    return ["⚠️ AI 요약 실패 — 원본 그대로 보냅니다"] + [f"[{k}]\n{v}" for k, v in raw.items()]


def split_for_kakao(messages: list[str], limit: int = KAKAO_TEXT_LIMIT) -> list[str]:
    out = []
    for msg in messages:
        while len(msg) > limit:
            cut = msg.rfind("\n", 0, limit)
            if cut < limit // 2:
                cut = msg.rfind(" ", 0, limit)
            if cut < limit // 2:
                cut = limit
            out.append(msg[:cut].rstrip())
            msg = msg[cut:].lstrip()
        if msg:
            out.append(msg)
    return out


# ───────────────────────── 카카오톡 나에게 보내기 ─────────────────────────
def kakao_access_token(env: dict) -> str:
    tok = read_json("kakao_token.json")
    if not tok.get("refresh_token"):
        raise RuntimeError("카카오 인증이 안 되어 있습니다:  python3 authorize.py kakao")
    data = {"grant_type": "refresh_token", "client_id": env["KAKAO_REST_API_KEY"],
            "refresh_token": tok["refresh_token"]}
    if env.get("KAKAO_CLIENT_SECRET"):
        data["client_secret"] = env["KAKAO_CLIENT_SECRET"]
    r = http_json("https://kauth.kakao.com/oauth/token", data=data)
    if r.get("refresh_token"):  # 만료가 가까우면 새 리프레시 토큰이 옵니다 → 저장해야 계속 쓸 수 있음
        tok["refresh_token"] = r["refresh_token"]
    tok["updated_at"] = now_kst().isoformat()
    write_json("kakao_token.json", tok)
    return r["access_token"]


def kakao_send(token: str, text: str, link: str) -> None:
    template = {"object_type": "text", "text": text,
                "link": {"web_url": link, "mobile_web_url": link}}
    r = http_json("https://kapi.kakao.com/v2/api/talk/memo/default/send",
                  data={"template_object": json.dumps(template, ensure_ascii=False)},
                  headers={"Authorization": f"Bearer {token}"})
    if r.get("result_code") != 0:
        raise RuntimeError(f"카카오 전송 실패: {r}")


# ───────────────────────── 실행 ─────────────────────────
def collect(env: dict) -> dict[str, str]:
    raw: dict[str, str] = {}

    def run(name, fn, *a):
        try:
            raw[name] = fn(*a)
        except Exception as e:
            raw[name] = f"가져오지 못함 ({type(e).__name__}: {str(e)[:150]})"
            print(f"[경고] {name}: {e}", file=sys.stderr)

    run("날씨", get_weather, env)
    try:
        gtok = google_access_token(env)
        run("오늘 일정", get_calendar, env, gtok)
        run("할 일", get_tasks, env, gtok)
    except Exception as e:
        msg = f"가져오지 못함 (구글 인증: {str(e)[:150]})"
        raw["오늘 일정"] = raw["할 일"] = msg
        print(f"[경고] 구글: {e}", file=sys.stderr)
    run("메일", get_mail, env)
    run("뉴스", get_news, env)
    return raw


def main() -> int:
    ap = argparse.ArgumentParser(description="아침 브리핑")
    ap.add_argument("--dry-run", action="store_true", help="카카오톡으로 보내지 않고 화면에 출력")
    ap.add_argument("--raw", action="store_true", help="요약 없이 모은 원본만 출력")
    args = ap.parse_args()
    env = load_env()

    print(f"=== 브리핑 시작 {now_kst():%Y-%m-%d %H:%M} ===")
    raw = collect(env)
    if args.raw:
        for k, v in raw.items():
            print(f"\n### {k}\n{v}")
        return 0

    try:
        messages = summarize(env, raw)
    except Exception as e:
        print(f"[경고] Claude 요약 실패: {e}", file=sys.stderr)
        messages = fallback_messages(raw)
    messages = split_for_kakao(messages)

    if args.dry_run:
        for i, m in enumerate(messages, 1):
            print(f"\n--- 메시지 {i} ({len(m)}자) ---\n{m}")
        return 0

    token = kakao_access_token(env)
    link = env.get("KAKAO_LINK_URL", "https://www.google.com/calendar")
    for m in messages:
        kakao_send(token, m, link)
    print(f"카카오톡으로 {len(messages)}개 메시지를 보냈습니다.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(1)
