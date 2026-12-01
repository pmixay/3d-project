"""Build the edited contest video (V1 + V2 + end card) with ffmpeg.

Inputs not stored in the repo: the two raw phone videos (set U, V1, V2),
denoised tracks d1.wav / d2.wav (made with the ffmpeg chain in README.md) and words.json
(word timings from faster-whisper on the final mix). Output: Hefest_video_vizitka.mp4.
"""
import subprocess, os
from PIL import Image, ImageDraw

W = os.path.dirname(os.path.abspath(__file__))
U = "/root/.claude/uploads/add6929f-e788-56e4-a760-7e95807d696d"
V1 = f"{U}/3c7a48d0-video_2026-12-01_19-04-03.mp4"
V2 = f"{U}/65d1bd3c-video_2026-12-01_19-04-10.mp4"
FONTS = os.path.join(W, "..", "tools", "fonts")
IMG = os.path.join(W, "..", "materials", "img")
TARGET = -20.0  # per-segment loudness before the final loudnorm

# (video, audio, start, end, measured LUFS, name plate (name, role) or None, subtitles [(t0, t1, text)] in source time)
SEG = [
    (V1, "d1.wav", 0.00, 131 / 30, -24.2, None,
     [(0.00, 5.00, "Привет! Мы — «Печатники», и мы дали вторую жизнь\\Nстарому 3D-принтеру")]),
    (V1, "d1.wav", 218 / 30, 12.95, -21.0, ("ЕРЕМЕЙ", "электроника и Klipper"),
     [(8.06, 12.72, "Еремей — электронщик: модернизировал электронику\\Nи перевёл принтер на Klipper")]),
    (V1, "d1.wav", 15.10, 19.40, -20.9, ("АНДРЕЙ", "печатная голова и обдув"),
     [(15.42, 19.12, "Андрей спроектировал печатную голову\\Nи систему обдува")]),
    (V1, "d1.wav", 21.90, 28.30, -22.0, ("ИЛЬЯ", "сборка · калибровка · очистка сопла · подсветка"),
     [(22.18, 28.00, "Илья — сборщик: собрал принтер, реализовал калибровку стола,\\Nочистку сопла и подсветку")]),
    (V1, "d1.wav", 29.20, 39.00, -35.9, None,
     [(29.50, 33.08, "— Сударь, как вы считаете,\\Nвстанет ли сюда этот мотор?"),
      (33.90, 36.92, "— Встанет. Тут встанет не один мотор,\\Nа целых два."),
      (37.58, 38.90, "— Абсолютно правда.")]),
    (V1, "d1.wav", 40.90, 46.40, -19.6, ("ПЕТЯ", "закупки и программирование"),
     [(41.28, 43.30, "Петя занимался закупками, помогал с программированием."),
      (43.30, 46.10, "Всего 22 тысячи вместо 70 тысяч\\Nза новый принтер")]),
    (V2, "d2.wav", 0.00, 4.80, -26.0, ("ПАША", "ИИ-контроль печати · камера"),
     [(0.00, 2.10, "Я разработал систему компьютерного зрения."),
      (2.10, 4.60, "Теперь принтер сам видит брак\\Nи останавливает печать")]),
]
END = 3.4  # end card seconds
# L-cut: the intro picture ends before the camera swing (source 4.40 s), but the last word
# ("принтеру") decays until ~4.8 s, so its tail plays over the first frames of Еремей's shot
# (whose own audio there is silence). {segment index: (source start, end, LUFS) of that tail}
LCUT = {1: (131 / 30, 4.85, -24.2)}
FPS = 30


def run(cmd):
    subprocess.run(cmd, check=True)


def ts(t):
    t = max(0.0, t)
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


# ---------- 1. segments ----------
VF = ("eq=contrast=1.06:brightness=0.01:saturation=1.15:gamma=1.02,"
      "unsharp=5:5:0.55:5:5:0.0,format=yuv420p")
parts = []
for i, (v, a, s, e, lufs, _, _) in enumerate(SEG):
    d = round((e - s) * FPS) / FPS
    gain = TARGET - lufs
    out = f"{W}/seg{i}.mp4"
    # no fades where the sound continues across the cut (L-cut)
    fin = "" if i in LCUT else "afade=t=in:d=0.04,"
    fout = "" if (i + 1) in LCUT else f"afade=t=out:st={d-0.06:.3f}:d=0.06,"
    post = (f"acompressor=threshold=-24dB:ratio=3:attack=8:release=120:makeup=2,"
            f"{fin}{fout}aresample=48000,apad,atrim=duration={d:.4f}")
    vf = f"fps={FPS},trim=duration={d:.4f},setpts=PTS-STARTPTS,{VF}"
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{s}", "-t", f"{d}", "-i", v,
           "-ss", f"{s}", "-t", f"{d}", "-i", f"{W}/{a}"]
    if i in LCUT:
        ts0, ts1, tl = LCUT[i]
        tail = ts1 - ts0
        cmd += ["-ss", f"{ts0}", "-t", f"{tail}", "-i", f"{W}/{a}"]
        fc = (f"[2:a]volume={TARGET - tl:.1f}dB,afade=t=out:st={tail-0.22:.3f}:d=0.22[t];"
              f"[1:a]atrim=start={tail:.4f},asetpts=PTS-STARTPTS,volume={gain:.1f}dB[m];"
              f"[t][m]concat=n=2:v=0:a=1,{post}[ao];[0:v]{vf}[vo]")
        cmd += ["-filter_complex", fc, "-map", "[vo]", "-map", "[ao]"]
    else:
        cmd += ["-map", "0:v", "-map", "1:a", "-vf", vf, "-af", f"volume={gain:.1f}dB,{post}"]
    run(cmd + ["-t", f"{d:.4f}", "-c:v", "libx264", "-crf", "16", "-preset", "medium",
               "-c:a", "pcm_s16le", "-ac", "2", out])
    parts.append((out, d))

# ---------- 2. end card ----------
bg = Image.new("RGB", (1280, 720), (14, 15, 18))
dr = ImageDraw.Draw(bg)
for y in range(720):  # subtle vertical gradient
    c = int(14 + 18 * (y / 720))
    dr.line([(0, y), (1280, y)], fill=(c, c, c + 4))
dr.rectangle([96, 300, 104, 548], fill=(240, 160, 32))  # accent bar
pr = Image.open(f"{IMG}/printer_front.png").convert("RGBA")
pr = pr.resize((int(pr.width * 640 / pr.height), 640), Image.LANCZOS)
bg.paste(pr, (1280 - pr.width - 70, 40), pr)
bg.save(f"{W}/endcard.png")
run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", f"{W}/endcard.png",
     "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{END}",
     "-vf", f"zoompan=z='1+0.0008*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(END*FPS)}:s=1280x720:fps={FPS},format=yuv420p",
     "-c:v", "libx264", "-crf", "16", "-c:a", "pcm_s16le", "-shortest", f"{W}/endcard.mp4"])
parts.append((f"{W}/endcard.mp4", END))

# ---------- 3. concat ----------
with open(f"{W}/list.txt", "w") as f:
    for p, _ in parts:
        f.write(f"file '{p}'\n")
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{W}/list.txt",
     "-c:v", "copy", "-c:a", "pcm_s16le", f"{W}/joined.mkv"])

# ---------- 4. ASS overlay ----------
ass = [
    "[Script Info]", "ScriptType: v4.00+", "PlayResX: 1280", "PlayResY: 720", "WrapStyle: 2",
    "ScaledBorderAndShadow: yes", "",
    "[V4+ Styles]",
    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
    "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
    "Style: Sub,Montserrat Bold,38,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,2.6,1.2,2,80,80,38,1",
    "Style: Name,Benzin-Bold,46,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,2,0,1,2.2,2,9,40,44,36,1",
    "Style: Role,Montserrat SemiBold,25,&H0020A0F0,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0.5,0,1,0,0,7,0,0,0,1",
    "Style: Box,Montserrat,10,&H60000000,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1",
    "Style: Accent,Montserrat,10,&H0020A0F0,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1",
    "Style: End1,Benzin-ExtraBold,100,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,6,0,1,0,0,4,0,0,0,1",
    "Style: End2,Montserrat SemiBold,38,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,4,0,0,0,1",
    "Style: End3,Montserrat SemiBold,30,&H0020A0F0,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,0,0,4,0,0,0,1",
    "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
]
import json, difflib, re
WORDS = json.load(open(f"{W}/words.json"))
HL = "&H0088961A&"  # Hefest teal, slightly greener and darker (RGB 26,150,136)


def norm(w):
    return re.sub(r"[^0-9a-zа-я]", "", w.lower().replace("ё", "е"))


def karaoke(st, en, text):
    toks = text.replace("\\N", " \\N ").split()
    idx = [i for i, t in enumerate(toks) if t != "\\N" and norm(t)]
    mine = [norm(toks[i]) for i in idx]
    cand = [w for w in WORDS if w["e"] > st - 0.4 and w["s"] < en + 0.4]
    sm = difflib.SequenceMatcher(None, mine, [norm(w["w"]) for w in cand], autojunk=False)
    starts = [None] * len(mine)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op in ("equal", "replace"):
            for k in range(min(i2 - i1, j2 - j1)):
                starts[i1 + k] = cand[j1 + k]["s"]
    # fill gaps by interpolation, keep monotonic and inside [st, en]
    known = [(i, t) for i, t in enumerate(starts) if t is not None] or [(0, st)]
    if known[0][0] != 0:
        known.insert(0, (0, max(st, known[0][1] - 0.25 * known[0][0])))
    if known[-1][0] != len(mine) - 1:
        n = len(mine) - 1 - known[-1][0]
        known.append((len(mine) - 1, min(en - 0.15, known[-1][1] + 0.25 * n)))
    for (i0, t0_), (i1, t1_) in zip(known, known[1:]):
        for i in range(i0, i1 + 1):
            starts[i] = t0_ + (t1_ - t0_) * (i - i0) / max(i1 - i0, 1)
    for i in range(1, len(starts)):
        starts[i] = max(starts[i], starts[i - 1] + 0.05)
    starts = [min(max(t, st), en - 0.05) for t in starts]
    out = []
    bounds = [st] + starts[1:] + [en] if starts[0] <= st + 0.05 else [st] + starts + [en]
    hl_index = list(range(len(mine))) if starts[0] <= st + 0.05 else [None] + list(range(len(mine)))
    for k, h in enumerate(hl_index):
        a0, a1 = bounds[k], bounds[k + 1]
        if a1 - a0 < 0.01:
            continue
        parts_ = []
        for j, t in enumerate(toks):
            if t == "\\N":
                parts_.append("\\N"); continue
            if j not in idx:
                parts_.append(t); continue
            wi = idx.index(j)
            parts_.append(f"{{\\c{HL}}}{t}{{\\c&HFFFFFF&}}" if wi == h else t)
        line = " ".join(parts_).replace(" \\N ", "\\N")
        fx = "{\\fad(80,0)}" if k == 0 else ""
        if k == len(hl_index) - 1:
            fx = "{\\fad(0,80)}" if k else "{\\fad(80,80)}"
        out.append(f"Dialogue: 1,{ts(a0)},{ts(a1)},Sub,,0,0,0,,{fx}{line}")
    return out


t0 = 0.0
for (v, a, s, e, _, plate, subs), (_, d) in zip(SEG, parts):
    for a0, a1, text in subs:
        st = t0 + max(a0 - s, 0) + 0.02
        en = t0 + min(a1 - s + 0.15, d - 0.02)
        ass += karaoke(st, en, text)
    if plate:
        name = plate[0]
        ps, pe = t0 + 0.2, t0 + min(3.6, d - 0.3)
        ass.append(f"Dialogue: 1,{ts(ps)},{ts(pe)},Name,,0,0,0,,{{\\fad(200,250)}}{name}")
    t0 += d
t0 += END
# end card text
es, ee = t0 - END + 0.15, t0
ass += [
    f"Dialogue: 1,{ts(es)},{ts(ee)},End1,,0,0,0,,{{\\fad(350,0)\\pos(126,320)}}HEFEST",
    f"Dialogue: 1,{ts(es+0.35)},{ts(ee)},End2,,0,0,0,,{{\\fad(350,0)\\pos(130,398)}}новый принтер на базе старого",
    f"Dialogue: 1,{ts(es+0.7)},{ts(ee)},End3,,0,0,0,,{{\\fad(350,0)\\pos(130,458)}}22 067 ₽ вместо 70 000 ₽  ·  ИИ-контроль печати",
    f"Dialogue: 1,{ts(es+0.9)},{ts(ee)},End2,,0,0,0,,{{\\fad(350,0)\\pos(130,532)\\fs30\\alpha&H40&}}Команда «Печатники»",
]
with open(f"{W}/overlay.ass", "w", encoding="utf-8") as f:
    f.write("\n".join(ass) + "\n")
TOTAL = t0
print("total", round(TOTAL, 2))

# ---------- 5. final ----------
vf = (f"ass={W}/overlay.ass:fontsdir={FONTS},"
      f"fade=t=in:st=0:d=0.25,fade=t=out:st={TOTAL-0.5:.2f}:d=0.5,format=yuv420p")
af = ("loudnorm=I=-16:TP=-1.5:LRA=9,alimiter=limit=0.84:level=false,"
      f"afade=t=out:st={TOTAL-0.5:.2f}:d=0.5,aresample=48000")
run(["ffmpeg", "-v", "error", "-y", "-i", f"{W}/joined.mkv", "-vf", vf, "-af", af,
     "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-profile:v", "high", "-r", f"{FPS}",
     "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", f"{W}/Hefest_video_vizitka.mp4"])
print("done")
