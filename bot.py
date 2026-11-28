"""삼행시마스터 자동 게시 봇.
1) 구글 트렌드(한국)에서 인기 검색어를 가져와 삼행시에 맞는 단어를 고른다
2) Gemini(무료)로 삼행시를 쓴다
3) 카드 이미지를 만들어 저장소에 올린다(raw.githubusercontent 주소 = 공개 URL)
4) 인스타그램 Graph API로 게시한다
환경변수: IG_TOKEN, IG_USER_ID, GEMINI_API_KEY, GITHUB_REPOSITORY, (DRY_RUN=1이면 게시 안 함)"""
import os, re, json, time, datetime, subprocess, urllib.request, urllib.parse, urllib.error
import xml.etree.ElementTree as ET
from render_card import render
from make_video import make as make_video

GRAPH = "https://graph.facebook.com/v21.0"
HERE = os.path.dirname(os.path.abspath(__file__))
HIST = os.path.join(HERE, "posts", "history.json")

def http(url, data=None, method=None):
    if data is not None: data = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=data, method=method, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r: return r.read()

def trends():
    xml = http("https://trends.google.com/trending/rss?geo=KR")
    root = ET.fromstring(xml); ns = {"ht": "https://trends.google.com/trending/rss"}
    out = []
    for it in root.iter("item"):
        t = it.findtext("title", "").strip()
        news = [n.findtext("ht:news_item_title", "", ns) for n in it.findall("ht:news_item", ns)]
        out.append({"keyword": t, "news": [n for n in news if n][:3]})
    return out

def history():
    try: return json.load(open(HIST, encoding="utf-8"))
    except Exception: return []

_MODELS = None
def gemini_models(key):
    """사용 가능한 flash 모델 목록(최신 순). 모델 이름이 바뀌어도 안 깨지게."""
    global _MODELS
    if _MODELS: return _MODELS
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
                                 headers={"x-goog-api-key": key})
    models = json.load(urllib.request.urlopen(req, timeout=30)).get("models", [])
    names = [m["name"] for m in models if "generateContent" in m.get("supportedGenerationMethods", [])]
    def ver(n):
        m = re.search(r"gemini-(\d+(?:\.\d+)?)", n); return float(m.group(1)) if m else 0
    bad = r"image|tts|audio|live|exp|thinking|embedding|robotics|computer"
    flash = [n for n in names if "flash" in n and not re.search(bad, n)]
    flash.sort(key=lambda n: (ver(n), "lite" not in n, "preview" not in n), reverse=True)
    _MODELS = flash[:4] or names[:4]
    print("Gemini 후보 모델:", _MODELS, flush=True); return _MODELS

def gemini(prompt):
    key = os.environ["GEMINI_API_KEY"]
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}],
                       "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0}}).encode()
    last = None
    for model in gemini_models(key):
        req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{model}:generateContent",
                                     data=body, headers={"Content-Type": "application/json", "x-goog-api-key": key})
        t = time.time()
        try:
            with urllib.request.urlopen(req, timeout=150) as r: res = json.load(r)
            print(f"{model} 응답 {time.time()-t:.0f}초", flush=True)
            return json.loads(res["candidates"][0]["content"]["parts"][0]["text"])
        except urllib.error.HTTPError as e:
            last = e; print(model, "오류:", e.code, e.read().decode()[:300], flush=True)
        except Exception as e:
            last = e; print(model, "실패:", repr(e)[:200], flush=True)
    raise RuntimeError(f"Gemini 전부 실패: {last!r}")

def write_poem(cands, used):
    prompt = f"""너는 인스타그램 계정 '삼행시마스터'의 작가야. 아래는 지금 한국에서 뜨는 검색어와 관련 뉴스 제목이야.
{json.dumps(cands, ensure_ascii=False)}
이미 쓴 단어(피해서): {used[-50:]}
컨셉: 신동엽식 '선 타는' 성인 유머(18금 느낌, 19금은 아님). 앞 줄들은 야릇하게 오해하게 만들고, 마지막 줄에서 알고 보니 건전한 내용으로 반전시켜 웃기는 게 핵심이야.
규칙:
- 삼행시에 어울리는 단어 하나를 골라. 정확히 한글 3글자(띄어쓰기 없음, 삼행시니까). 검색어 그대로가 길면 핵심 한글 단어로 줄여도 돼.
- 사고·사망·범죄·재난·정치적 논쟁이 얽힌 주제는 고르지 마.
- 수위: 암시와 말장난만. 성행위·신체 부위를 직접 묘사하거나 욕설·비속어 금지. 미성년자·학교 관련 금지. 실존 인물(연예인·정치인 등)을 야한 농담의 대상으로 삼지 마. 인스타그램 커뮤니티 가이드라인을 넘지 않게.
- 각 줄은 단어의 해당 글자로 시작하고 22자 이내. 마지막 줄에 반전.
- 캡션: 1~2문장, 해시태그는 쓰지 마(따로 붙임). 캡션도 같은 수위.
JSON으로만 답해: {{"word":"...","topic":"원래 검색어","lines":["..."],"caption":"..."}}"""
    for _ in range(3):
        p = gemini(prompt); w = p.get("word", "")
        if re.fullmatch(r"[가-힣]{3}", w) and len(p.get("lines", [])) == len(w) \
           and all(l.startswith(c) for c, l in zip(w, p["lines"])) and w not in used:
            return p
    raise RuntimeError("삼행시 생성 실패")

def git_push(paths, msg):
    subprocess.run(["git", "add", *paths, HIST], check=True)
    subprocess.run(["git", "-c", "user.name=samhaengsi-bot", "-c", "user.email=bot@users.noreply.github.com",
                    "commit", "-m", msg], check=True)
    subprocess.run(["git", "push"], check=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()

def publish(media_url, caption, reel=False):
    tok, ig = os.environ["IG_TOKEN"], os.environ["IG_USER_ID"]
    params = {"caption": caption, "access_token": tok}
    if reel: params.update(media_type="REELS", video_url=media_url, share_to_feed="true")
    else: params["image_url"] = media_url
    cid = json.loads(http(f"{GRAPH}/{ig}/media", params))["id"]
    for _ in range(60):   # 영상은 처리에 시간이 걸림(최대 5분 대기)
        s = json.loads(http(f"{GRAPH}/{cid}?fields=status_code,status&access_token={tok}"))
        if s.get("status_code") == "FINISHED": break
        if s.get("status_code") == "ERROR": raise RuntimeError(f"인스타 처리 실패: {s}")
        time.sleep(5)
    return json.loads(http(f"{GRAPH}/{ig}/media_publish", {"creation_id": cid, "access_token": tok}))

def caption(poem):
    text = re.sub(r"\s*#\S+", "", poem.get("caption", "")).strip()
    return f"{text}\n\n#삼행시 #{poem['word']} #happydailoon #삼행시마스터"

def main():
    hist = history(); used = [h["word"] for h in hist]
    poem = write_poem(trends()[:15], used)
    reel = os.environ.get("MEDIA", "image") == "reel"
    stamp = datetime.datetime.utcnow().strftime("%Y%m%d-%H%M")
    rel = f"posts/{stamp}.png"; render(poem, os.path.join(HERE, rel))
    files = [rel]
    if reel:
        vrel = f"posts/{stamp}.mp4"; make_video(poem, os.path.join(HERE, vrel)); files.append(vrel)
    print(json.dumps(poem, ensure_ascii=False, indent=1))
    hist.append({"time": stamp, **poem}); json.dump(hist, open(HIST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sha = git_push(files, f"post {poem['word']}")
    url = f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{sha}/{files[-1]}"
    if os.environ.get("DRY_RUN") == "1": print("DRY_RUN, 파일:", url); return
    print("게시 완료:", publish(url, caption(poem), reel=reel))

if __name__ == "__main__": main()
