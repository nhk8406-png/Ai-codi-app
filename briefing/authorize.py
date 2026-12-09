#!/usr/bin/env python3
"""처음 한 번만 하는 인증 — 카카오톡(메시지 보내기), 구글(캘린더·할 일 읽기).

사용법:
    python3 authorize.py kakao
    python3 authorize.py google

진행 방식 (서버에 브라우저가 없어도 됩니다):
 1) 화면에 나온 주소를 휴대폰이나 PC 브라우저에서 엽니다.
 2) 로그인하고 '동의'를 누릅니다.
 3) 'localhost에 연결할 수 없음' 같은 오류 페이지가 뜨면 정상입니다.
    그 페이지의 **주소창 전체**를 복사해서 이 화면에 붙여넣습니다.
"""
from __future__ import annotations

import secrets
import sys
import urllib.parse

from briefing import http_json, load_env, now_kst, read_json, write_json

KAKAO_REDIRECT = "http://localhost:8080/kakao"
GOOGLE_REDIRECT = "http://localhost:8080"
GOOGLE_SCOPES = "https://www.googleapis.com/auth/calendar.readonly https://www.googleapis.com/auth/tasks.readonly"


def ask_code(auth_url: str, state: str) -> str:
    print("\n1) 아래 주소를 브라우저에서 여세요:\n")
    print(auth_url)
    print("\n2) 로그인·동의 후 오류 페이지가 뜨면, 주소창의 주소 전체를 복사해 붙여넣으세요.")
    pasted = input("\n붙여넣기 > ").strip()
    q = urllib.parse.parse_qs(urllib.parse.urlparse(pasted).query)
    if "error" in q:
        sys.exit(f"✖ 동의가 거부되었거나 오류가 났습니다: {q.get('error_description', q['error'])}")
    if q.get("state", [""])[0] != state:
        sys.exit("✖ 주소가 맞지 않습니다 (state 불일치). 처음부터 다시 해주세요.")
    code = q.get("code", [""])[0]
    if not code:
        sys.exit("✖ 주소에 code 가 없습니다. 오류 페이지의 주소 전체를 복사했는지 확인하세요.")
    return code


def kakao(env: dict) -> None:
    key = env.get("KAKAO_REST_API_KEY")
    if not key:
        sys.exit("✖ .env 에 KAKAO_REST_API_KEY 를 먼저 넣으세요.")
    state = secrets.token_urlsafe(16)
    url = "https://kauth.kakao.com/oauth/authorize?" + urllib.parse.urlencode({
        "client_id": key, "redirect_uri": KAKAO_REDIRECT, "response_type": "code",
        "scope": "talk_message", "state": state,
    })
    code = ask_code(url, state)
    data = {"grant_type": "authorization_code", "client_id": key,
            "redirect_uri": KAKAO_REDIRECT, "code": code}
    if env.get("KAKAO_CLIENT_SECRET"):
        data["client_secret"] = env["KAKAO_CLIENT_SECRET"]
    r = http_json("https://kauth.kakao.com/oauth/token", data=data)
    if "talk_message" not in r.get("scope", ""):
        print("⚠️ '카카오톡 메시지 전송' 동의가 빠졌습니다. 카카오 앱 동의항목 설정을 확인하세요.")
    write_json("kakao_token.json", {"refresh_token": r["refresh_token"], "updated_at": now_kst().isoformat()})
    # 시험 메시지
    from briefing import kakao_send
    kakao_send(r["access_token"], "✅ 아침 브리핑 연결 완료!", "https://www.google.com")
    print("\n✅ 카카오 인증 완료. 카카오톡 '나와의 채팅'에 시험 메시지가 갔는지 확인하세요.")


def google(env: dict) -> None:
    cid, csec = env.get("GOOGLE_CLIENT_ID"), env.get("GOOGLE_CLIENT_SECRET")
    if not cid or not csec:
        sys.exit("✖ .env 에 GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET 를 먼저 넣으세요.")
    state = secrets.token_urlsafe(16)
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": GOOGLE_REDIRECT, "response_type": "code",
        "scope": GOOGLE_SCOPES, "access_type": "offline", "prompt": "consent", "state": state,
    })
    code = ask_code(url, state)
    r = http_json("https://oauth2.googleapis.com/token", data={
        "client_id": cid, "client_secret": csec, "code": code,
        "redirect_uri": GOOGLE_REDIRECT, "grant_type": "authorization_code",
    })
    if not r.get("refresh_token"):
        sys.exit("✖ refresh_token 을 받지 못했습니다. https://myaccount.google.com/permissions 에서 "
                 "이 앱 권한을 삭제한 뒤 다시 시도하세요.")
    write_json("google_token.json", {"refresh_token": r["refresh_token"], "scope": r.get("scope", ""),
                                     "updated_at": now_kst().isoformat()})
    print("\n✅ 구글 인증 완료 (캘린더·할 일 읽기 전용).")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else ""
    env = load_env()
    if which == "kakao":
        kakao(env)
    elif which == "google":
        google(env)
    else:
        sys.exit("사용법: python3 authorize.py kakao  또는  python3 authorize.py google")
