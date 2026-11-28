"""토큰 확인(읽기 전용) + 만료 없는 페이지 토큰 정보 출력. 토큰 자체는 절대 출력하지 않음."""
import os, json, urllib.request
G = "https://graph.facebook.com/v21.0"; tok = os.environ["IG_TOKEN"]
def get(p): return json.load(urllib.request.urlopen(f"{G}/{p}{'&' if '?' in p else '?'}access_token={tok}", timeout=30))
me = get("me?fields=id,name"); print("토큰 주인:", me.get("name"))
dbg = get(f"debug_token?input_token={tok}")["data"]
print("종류:", dbg.get("type"), "| 유효:", dbg.get("is_valid"), "| 만료:", dbg.get("expires_at"), "| 권한:", dbg.get("scopes"))
for p in get("me/accounts?fields=id,name,instagram_business_account")["data"]:
    print("페이지:", p["name"], p["id"], "| 인스타:", p.get("instagram_business_account"))
ig = os.environ.get("IG_USER_ID")
if ig: print("인스타 계정:", get(f"{ig}?fields=username,media_count"))
