"""End card in the style of the presentation (submission/Hefest_prezentaciya.pptx, slide 1).

Background and printer render are the presentation's own images; text, fonts, colours and
placement follow the title slide. Layers are drawn at 2x and scaled down, then
animated in ffmpeg: the printer slides in, the text groups fade up one after another.
"""
import os
from PIL import Image, ImageDraw, ImageFont

S = 2                       # supersampling
WW, HH = 1280, 720
ORANGE = (0xFF, 0x7A, 0x1A, 255)
TEAL = (0x2B, 0xD1, 0xC2, 255)
WHITE = (0xF2, 0xF4, 0xF5, 255)
X0 = 61                     # left margin of slide 1 (581025 EMU)
DESC = ("Мы дали вторую жизнь Imprinta Hercules H18 2018 года: от оригинала остались только рама, "
        "механические составляющие и стол, вся электроника была обновлена.")


def _font(fonts, name, px):
    return ImageFont.truetype(os.path.join(fonts, name), int(px * S))


def _layer():
    return Image.new("RGBA", (WW * S, HH * S), (0, 0, 0, 0))


def _text(dr, xy, runs, font):
    """Draw [(text, colour), ...] on one line starting at xy (1x coords)."""
    x, y = xy[0] * S, xy[1] * S
    for t, c in runs:
        dr.text((x, y), t, font=font, fill=c)
        x += dr.textlength(t, font=font)
    return x / S


def _down(im):
    return im.resize((WW, HH), Image.LANCZOS)


def build_layers(out, fonts, assets):
    os.makedirs(out, exist_ok=True)
    bold = lambda px: _font(fonts, "Benzin-Bold.ttf", px)
    med = lambda px: _font(fonts, "Montserrat-Medium.ttf", px)
    mbold = lambda px: _font(fonts, "Montserrat-Bold.ttf", px)

    # background: the presentation's own (2560x1440)
    bg = Image.open(os.path.join(assets, "bg.jpg")).convert("RGB").resize((WW, HH), Image.LANCZOS)
    bg.save(os.path.join(out, "l_bg.png"))

    # printer: placed as on slide 1 (x 6531033 EMU, height 7048500 EMU, top just above the frame)
    pr = Image.open(os.path.join(assets, "printer.png")).convert("RGBA")
    h = int(HH * 7048500 / 6858000)
    pr = pr.resize((int(pr.width * h / pr.height), h), Image.LANCZOS)
    pl = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    pl.paste(pr, (int(WW * 6531033 / 12192000), -10), pr)
    pl.save(os.path.join(out, "l_printer.png"))

    # 1. title, as slide 1: "Hefest" orange, the rest light
    L = _layer(); dr = ImageDraw.Draw(L)
    f = bold(42)
    _text(dr, (X0, 66), [("Hefest", ORANGE), (": новый принтер", WHITE)], f)
    _text(dr, (X0, 120), [("на базе старого.", WHITE)], f)
    _down(L).save(os.path.join(out, "l_title.png"))

    # 2. description, slide 1 text as is (Montserrat Medium, 1.42 line spacing, 612 px column)
    L = _layer(); dr = ImageDraw.Draw(L)
    f = med(23)
    words, line, y = DESC.split(), "", 246
    lines = []
    for w in words:
        t = (line + " " + w).strip()
        if dr.textlength(t, font=f) / S > 612 and line:
            lines.append(line); line = w
        else:
            line = t
    lines.append(line)
    for ln in lines:
        _text(dr, (X0 + 4, y), [(ln, WHITE)], f)
        y += 34
    _down(L).save(os.path.join(out, "l_desc.png"))

    # 3. team block, as slide 1 (bottom left)
    L = _layer(); dr = ImageDraw.Draw(L)
    _text(dr, (X0, 584), [("Команда «Печатники»", TEAL)], mbold(22))
    _text(dr, (X0, 619), [("Чемпионат «3D Профи»", WHITE)], med(18))
    _text(dr, (X0, 646), [("Направление «Тюнинг»", WHITE)], med(18))
    _down(L).save(os.path.join(out, "l_team.png"))


def render(out, end, fps, run, dst):
    """Animate the layers into an end-card clip of `end` seconds (with a silent track)."""
    ease = lambda t0, d: f"pow(1-min(max((t-{t0})/{d},0),1),3)"  # 1 -> 0, ease-out cubic
    fc = (
        f"[1:v]format=rgba,fade=t=in:st=0.05:d=0.7:alpha=1[p];"
        f"[2:v]format=rgba,fade=t=in:st=0.15:d=0.45:alpha=1[a];"
        f"[3:v]format=rgba,fade=t=in:st=0.55:d=0.45:alpha=1[b];"
        f"[4:v]format=rgba,fade=t=in:st=0.95:d=0.45:alpha=1[c];"
        f"[0:v][p]overlay=x='60*{ease(0.05, 0.9)}':y=0:eval=frame[v1];"
        f"[v1][a]overlay=x=0:y='14*{ease(0.15, 0.6)}':eval=frame[v2];"
        f"[v2][b]overlay=x=0:y='14*{ease(0.55, 0.6)}':eval=frame[v3];"
        f"[v3][c]overlay=x=0:y='14*{ease(0.95, 0.6)}':eval=frame,format=yuv420p[vo]"
    )
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for n in ("l_bg", "l_printer", "l_title", "l_desc", "l_team"):
        cmd += ["-loop", "1", "-framerate", f"{fps}", "-t", f"{end}", "-i", os.path.join(out, n + ".png")]
    cmd += ["-f", "lavfi", "-t", f"{end}", "-i", "anullsrc=r=48000:cl=stereo",
            "-filter_complex", fc, "-map", "[vo]", "-map", "5:a", "-t", f"{end}",
            "-r", f"{fps}", "-c:v", "libx264", "-crf", "16", "-c:a", "pcm_s16le", dst]
    run(cmd)
