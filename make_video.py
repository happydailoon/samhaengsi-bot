"""삼행시가 한 줄씩 나타나는 릴스 영상(1080x1920, 무음) 만들기. AI 호출 없음, Pillow+ffmpeg만 사용.
사용: python make_video.py data.json out.mp4"""
import json, os, sys, subprocess, tempfile
from render_card import render

SIZE = (1080, 1920)
def make(d, out):
    n = len(d["lines"])
    durs = [1.2] + [2.0] * (n - 1) + [4.0]   # 단어만 -> 한 줄씩 -> 마지막 줄 길게
    fade = 0.4
    with tempfile.TemporaryDirectory() as tmp:
        imgs = []
        for k in range(n + 1):
            p = os.path.join(tmp, f"s{k}.png"); render(d, p, upto=k, size=SIZE); imgs.append(p)
        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        for p, t in zip(imgs, durs):
            cmd += ["-loop", "1", "-t", f"{t + fade}", "-framerate", "30", "-i", p]
        filt, prev, off = [], "0:v", 0.0
        for k in range(1, len(imgs)):
            off += durs[k - 1]
            lab = f"v{k}"
            filt.append(f"[{prev}][{k}:v]xfade=transition=fade:duration={fade}:offset={off:.2f}[{lab}]")
            prev = lab
        filt.append(f"[{prev}]format=yuv420p[out]")
        cmd += ["-filter_complex", ";".join(filt), "-map", "[out]", "-r", "30",
                "-c:v", "libx264", "-profile:v", "high", "-crf", "20", "-movflags", "+faststart", out]
        subprocess.run(cmd, check=True)

if __name__ == "__main__":
    make(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2])
