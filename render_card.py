"""삼행시 카드(1080x1080) 그리기. 사용: python render_card.py data.json out.png
data.json: {"word":"김장철","lines":["김치통 ...","장갑 ...","철없던 ..."],"topic":"김장철 시작"}"""
import json, sys, os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
F = lambda w, s: ImageFont.truetype(os.path.join(HERE, "fonts", f"Pretendard-{w}.ttf"), s)
NAVY, YELLOW, ORANGE, CORAL, TEAL, WHITE = "#1E2A4A", "#FFD43B", "#FF8A3D", "#FF5A5F", "#2EC4B6", "#FFFFFF"
DOT = [YELLOW, CORAL, TEAL, ORANGE, "#8E7CFF"]
W = H = 1080

def wrap(draw, text, font, maxw):
    out, cur = [], ""
    for ch in text:
        if draw.textlength(cur + ch, font=font) > maxw and cur:
            cut = cur.rfind(" ")
            if cut > 0: out.append(cur[:cut]); cur = cur[cut+1:] + ch
            else: out.append(cur); cur = ch
        else: cur += ch
    out.append(cur); return out

def render(d, path, upto=None, size=(1080, 1080)):
    """upto=k 이면 앞의 k줄만 그림(영상용). size가 세로형이면 카드를 가운데에 둠."""
    word, lines = d["word"], d["lines"]
    img = Image.new("RGB", (W, H), NAVY); dr = ImageDraw.Draw(img)
    upto = len(lines) if upto is None else upto
    # 상단: 오늘의 단어
    if d.get("topic"): dr.text((W-80, 150), "#" + d["topic"].replace(" ", ""), font=F("Medium", 30), fill="#9AA6C8", anchor="ra")
    dr.text((80, 95), word, font=F("Black", 120), fill=WHITE)
    dr.rounded_rectangle((80, 265, 200, 275), 5, fill=ORANGE)
    # 본문: 줄마다 동그라미 + 글
    n = len(lines); area_top, area_bot = 340, 930
    step = (area_bot - area_top) / n
    fs = 50 if n <= 3 else 44
    body = F("ExtraBold", fs)
    for i, (syl, line) in enumerate(zip(word, lines)):
        if i >= upto: break
        cy = area_top + step * i + step / 2
        r = 58 if n <= 3 else 50
        dr.ellipse((80, cy-r, 80+2*r, cy+r), fill=DOT[i % len(DOT)])
        dr.text((80+r, cy+2), syl, font=F("Black", int(r*1.15)), fill=NAVY if i % len(DOT) == 0 else WHITE, anchor="mm")
        rest = line[1:] if line.startswith(syl) else line
        x0 = 80 + 2*r + 36
        wl = wrap(dr, rest.strip(), body, W - 80 - x0)
        lh = fs * 1.35; y = cy - lh*len(wl)/2
        for k, t in enumerate(wl):
            if k == 0:
                dr.text((x0, y), syl, font=body, fill=DOT[i % len(DOT)])
                xs = x0 + dr.textlength(syl, font=body)
                dr.text((xs, y), (" " if line[len(syl):len(syl)+1] == " " else "") + t, font=body, fill=WHITE)
            else:
                dr.text((x0, y), t, font=body, fill=WHITE)
            y += lh
    # 하단
    dr.line((80, 975, W-80, 975), fill="#34406A", width=2)
    dr.text((80, 1000), "삼행시마스터", font=F("Bold", 30), fill="#9AA6C8")
    nx = 80 + dr.textlength("삼행시마스터 ", font=F("Bold", 30))
    dr.text((nx, 1001), "@happydailoon", font=F("Medium", 28), fill="#6F7BA0")
    if size != (W, H):
        full = Image.new("RGB", size, NAVY); full.paste(img, ((size[0]-W)//2, (size[1]-H)//2)); img = full
    img.save(path)

if __name__ == "__main__":
    render(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2])
