"""게시물 삭제. 사용: MEDIA_ID=... python delete_post.py"""
import os, json, urllib.request
tok, mid = os.environ["IG_TOKEN"], os.environ["MEDIA_ID"]
req = urllib.request.Request(f"https://graph.facebook.com/v21.0/{mid}?access_token={tok}", method="DELETE")
try: print("삭제 결과:", urllib.request.urlopen(req, timeout=30).read().decode())
except urllib.error.HTTPError as e: print("삭제 실패:", e.code, e.read().decode()[:400]); raise SystemExit(1)
