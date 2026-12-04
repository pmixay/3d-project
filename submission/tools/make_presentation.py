"""Build the project presentation in the stand's style (palette «Посейдон»).

    python3 make_presentation.py      -> ../Hefest_prezentaciya.pptx
    soffice --headless --convert-to pdf --outdir .. ../Hefest_prezentaciya.pptx

Fonts Benzin and Montserrat from fonts/ must be installed for the PDF.
Numbers come from ../Hefest_biznes_model.md and the component spreadsheet: change them there and here together.
Text rules as on the stand: short phrases, only the plain hyphen "-", no long dashes.
"""
import os
import tempfile

from PIL import Image, ImageDraw, ImageFilter
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree

from links import FOLDER

HERE = os.path.dirname(os.path.abspath(__file__))
SUB = os.path.dirname(HERE)
IMG = os.path.join(SUB, "stand", "img")
MAT = os.path.join(SUB, "materials", "img")
OUT = os.path.join(SUB, "Hefest_prezentaciya.pptx")
TMP = tempfile.mkdtemp(prefix="hefest_pres_")

# palette of the stand
BG = (10, 34, 48)
GLOW = (31, 138, 166)
PEARL = RGBColor(0xA9, 0xD8, 0xD6)   # headings
GOLD = RGBColor(0xF0, 0xCC, 0x80)    # accents, numbers
TEXT = RGBColor(0xF2, 0xEF, 0xE9)
CARD = RGBColor(0x0D, 0x34, 0x48)
LINE = RGBColor(0xA9, 0xD8, 0xD6)

HEAD = "Benzin-Bold"
BODY = "Montserrat Medium"
SEMI = "Montserrat SemiBold"

TOTAL = 10
SW, SH = 13.333, 7.5
M = 0.6  # side margin, in


# ---------- images ----------
def background(path, glows):
    w, h = 2560, 1440
    im = Image.new("RGB", (w, h), BG)
    layer = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for gx, gy, r, a in glows:
        c = tuple(int(v * a) for v in GLOW)
        d.ellipse([gx * w - r, gy * h - r, gx * w + r, gy * h + r], fill=c)
    layer = layer.filter(ImageFilter.GaussianBlur(260))
    im = Image.fromarray(__import__("numpy").clip(
        __import__("numpy").asarray(im, "float32") + __import__("numpy").asarray(layer, "float32"), 0, 255).astype("uint8"))
    im.save(path, quality=92)
    return path


def circle_photo(src, name):
    im = Image.open(src).convert("RGB")
    s = min(im.size)
    im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2)).resize((400, 400), Image.LANCZOS)
    big = 1200
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, big - 1, big - 1], fill=255)
    mask = mask.resize((400, 400), Image.LANCZOS)
    out = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    ring = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse([6, 6, big - 7, big - 7], outline=(169, 216, 214, 255), width=24)
    out.alpha_composite(ring.resize((400, 400), Image.LANCZOS))
    p = os.path.join(TMP, name + ".png")
    out.save(p)
    return p


BG1 = background(os.path.join(TMP, "bg1.jpg"), [(0.50, 0.35, 900, 0.34), (0.90, 0.65, 600, 0.20), (0.08, 0.75, 600, 0.18)])
BG2 = background(os.path.join(TMP, "bg2.jpg"), [(0.72, 0.45, 950, 0.34), (0.10, 0.20, 600, 0.16)])


# ---------- shapes ----------
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(SW), Inches(SH)
BLANK = prs.slide_layouts[6]


def alpha(shape_fill_el, value):
    clr = shape_fill_el.find(qn("a:srgbClr"))
    a = etree.SubElement(clr, qn("a:alpha"))
    a.set("val", str(int(value * 100000)))


def card(s, x, y, w, h, fill=CARD, fill_a=0.72, line=LINE, line_a=0.28, radius=0.16):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = radius / min(w, h)
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    alpha(sh.fill._xPr.find(qn("a:solidFill")), fill_a)
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(0.75)
        alpha(sh.line._get_or_add_ln().find(qn("a:solidFill")), line_a)
    sh.shadow.inherit = False
    sh.text_frame.text = ""
    return sh


def text(s, x, y, w, h, paras, size=14, font=BODY, color=TEXT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         spacing=1.12, after=0, bold=False):
    """paras: list of paragraphs; a paragraph is a string or a list of runs (text, font, color[, size])."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.line_spacing = spacing
        para.space_after = Pt(after)
        runs = [(p, font, color)] if isinstance(p, str) else p
        for r in runs:
            t, f, c = r[0], r[1], r[2]
            run = para.add_run()
            run.text = t
            run.font.name = f
            run.font.size = Pt(r[3] if len(r) > 3 else size)
            run.font.color.rgb = c
            if bold:
                run.font.bold = True
    return tb


def bold_split(t, size, base=BODY, strong=SEMI, base_c=TEXT, strong_c=TEXT):
    """'обычный **жирный** текст' -> runs."""
    out = []
    for i, part in enumerate(t.split("**")):
        if part:
            out.append((part, strong if i % 2 else base, strong_c if i % 2 else base_c, size))
    return out


def slide(bg=BG1, title=None, n=None):
    s = prs.slides.add_slide(BLANK)
    s.shapes.add_picture(bg, 0, 0, prs.slide_width, prs.slide_height)
    if title:
        text(s, M, 0.45, SW - 2 * M, 0.7, [title], size=28, font=HEAD, color=PEARL)
    if n:
        text(s, SW - M - 1.5, SH - 0.55, 1.5, 0.3, [f"{n:02d} / {TOTAL:02d}"], size=11, font=HEAD, color=PEARL, align=PP_ALIGN.RIGHT)
    return s


def numbered(s, x, y, w, items, size=15, gap=0.16, num_w=0.55, line_h=None):
    """Roman-numbered list like on the stand; returns the y after the list."""
    roman = ["I", "II", "III", "IV", "V", "VI", "VII"]
    for i, it in enumerate(items):
        import math
        lines = max(1, math.ceil(len(it.replace("**", "")) * size * 0.0095 / (w - num_w)))
        h = line_h or lines * size * 1.3 / 72
        text(s, x, y, num_w, h, [roman[i]], size=size + 2, font="Montserrat", color=PEARL, bold=True)
        text(s, x + num_w, y, w - num_w, h, [bold_split(it, size)], size=size)
        y += h + gap
    return y


def picture_fit(s, path, x, y, w, h):
    im = Image.open(path)
    r = min(w / im.width, h / im.height)
    pw, ph = im.width * r, im.height * r
    return s.shapes.add_picture(path, Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))


def picture_cover(s, path, x, y, w, h, pos=(0.5, 0.5)):
    im = Image.open(path).convert("RGB")
    target = w / h
    if im.width / im.height > target:
        nw = int(im.height * target)
        left = int((im.width - nw) * pos[0])
        im = im.crop((left, 0, left + nw, im.height))
    else:
        nh = int(im.width / target)
        top = int((im.height - nh) * pos[1])
        im = im.crop((0, top, im.width, top + nh))
    # rounded corners like the stand's cards
    rad = int(im.width * 0.16 / w)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=rad, fill=255)
    out = Image.new("RGBA", im.size)
    out.paste(im, (0, 0), mask)
    p = os.path.join(TMP, f"cover_{len(os.listdir(TMP))}.png")
    out.save(p)
    return s.shapes.add_picture(p, Inches(x), Inches(y), Inches(w), Inches(h))


def chip(s, x, y, label, accent=False):
    w = len(label) * 0.092 + 0.42
    sh = card(s, x, y, w, 0.40, fill=CARD, fill_a=0.85, line=GOLD if accent else LINE, line_a=0.9 if accent else 0.55, radius=0.2)
    text(s, x, y + 0.02, w, 0.36, [label], size=11.5, font=SEMI, color=GOLD if accent else TEXT,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    return w


def chips(s, x, y, w, labels, accent=()):
    cx, gap = x, 0.12
    for lab in labels:
        cw = len(lab) * 0.092 + 0.42
        if cx + cw > x + w:
            cx, y = x, y + 0.52
        chip(s, cx, y, lab, lab in accent)
        cx += cw + gap
    return y + 0.52


# ---------- 1. title ----------
s = slide(BG2)
picture_fit(s, os.path.join(IMG, "stand_printer.png"), 7.0, 0.45, 5.9, 6.6)
text(s, M, 0.9, 7, 1.5, ["Hefest"], size=88, font=HEAD, color=GOLD, spacing=0.9)
text(s, M, 2.35, 6.6, 1.2, ["новый принтер", "на базе старого"], size=30, font=HEAD, color=TEXT, spacing=1.0)
text(s, M, 3.75, 6.0, 1.0, [bold_split("Технология модернизации школьных 3D-принтеров. "
                                        "Первая версия: **Imprinta Hercules H18** 2018 года.", 16)], size=16, spacing=1.2)
text(s, M, 5.55, 6.4, 1.3, [
    [("Команда «Печатники»", HEAD, PEARL, 16)],
    [("Лицей № 1523 Предуниверситария НИЯУ МИФИ", BODY, TEXT, 13)],
    [("Чемпионат «3D Профи», направление «Тюнинг»", BODY, TEXT, 13)],
], spacing=1.3)

# ---------- 2. problem ----------
s = slide(BG1, "Проблема", 2)
cards = [
    ("Принтеры устарели", "Школы массово покупали 3D-принтеры в 2015-2020 годах. Сейчас они печатают медленно, "
                          "а стол на них выравнивают вручную."),
    ("Новый стоит от 70 000 ₽", "Для школы это бюджет на целый кабинет. При этом рама, рельсы и стол "
                                "старого принтера исправны."),
    ("Закрытые экосистемы", "Новые принтеры привязаны к фирменным запчастям и облаку производителя. "
                            "Сломался узел: ждать сервис."),
]
cw = (SW - 2 * M - 2 * 0.3) / 3
for i, (h, t) in enumerate(cards):
    x = M + i * (cw + 0.3)
    card(s, x, 1.55, cw, 3.55)
    text(s, x + 0.35, 1.85, cw - 0.7, 0.4, [["I", "II", "III"][i]], size=22, font="Montserrat", color=PEARL, bold=True)
    text(s, x + 0.35, 2.45, cw - 0.7, 0.9, [h], size=19, font=HEAD, color=GOLD, spacing=1.05)
    text(s, x + 0.35, 3.35, cw - 0.7, 1.7, [t], size=15, spacing=1.2)
card(s, M, 5.45, SW - 2 * M, 0.95, line=GOLD, line_a=0.8, fill_a=0.55)
text(s, M + 0.4, 5.45, SW - 2 * M - 0.8, 0.95, ["Оставляем механику старого принтера, остальное меняем"],
     size=20, font=HEAD, color=GOLD, anchor=MSO_ANCHOR.MIDDLE)

# ---------- 3. goals ----------
s = slide(BG2, "Цели проекта", 3)
card(s, M, 1.55, 6.3, 4.85)
y = 1.95
for num, head, body in (("I", "Обновить", "старые школьные принтеры: Klipper, автокалибровка, камера с ИИ"),
                        ("II", "Обучить", "учеников: они сами собирают электронику и прошивку и разбираются, как устроен принтер")):
    text(s, M + 0.4, y, 0.7, 0.6, [num], size=26, font="Montserrat", color=PEARL, bold=True)
    text(s, M + 1.1, y, 4.9, 0.6, [head], size=24, font=HEAD, color=PEARL)
    text(s, M + 1.1, y + 0.6, 4.9, 1.0, [body], size=15, spacing=1.2)
    y += 1.55
text(s, M + 0.4, 5.4, 5.6, 0.9, ["Наша технология даёт вторую жизнь старым принтерам Hercules H18"],
     size=15.5, font=HEAD, color=GOLD, spacing=1.1)
picture_cover(s, os.path.join(IMG, "photo_2.jpg"), 7.2, 1.55, SW - M - 7.2, 4.85, pos=(0.5, 0.38))
tag = card(s, 7.45, 5.8, 2.75, 0.42, fill=RGBColor(0x0A, 0x22, 0x30), fill_a=0.85, line=None, radius=0.12)
text(s, 7.45, 5.8, 2.75, 0.42, ["Hefest в мастерской"], size=12, font=HEAD, color=TEXT, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

# ---------- 4. what changed ----------
s = slide(BG1, "Механика осталась, остальное новое", 4)
picture_fit(s, os.path.join(MAT, "printer_right.png") if os.path.exists(os.path.join(MAT, "printer_right.png"))
            else os.path.join(IMG, "stand_printer.png"), M - 0.2, 1.35, 4.9, 5.4)
X = 5.4
text(s, X, 1.55, 7.3, 0.4, ["Оставили"], size=17, font=HEAD, color=PEARL)
y = chips(s, X, 2.05, SW - M - X, ["Стальная рама", "Рельсы X и Y", "Ось Z", "Стол", "Моторы NEMA17", "Дисплей"])
text(s, X, y + 0.3, 7.3, 0.4, ["Поменяли и добавили"], size=17, font=HEAD, color=PEARL)
y = chips(s, X, y + 0.8, SW - M - X, ["Печатная голова Hefest", "Плата SKR 3 EZ", "Драйверы TMC", "Блок питания 350 Вт",
                                       "Ремни", "Датчик стола", "Плата BTT Pi v1.2", "Очистка сопла", "Klipper", "Камера с ИИ"],
          accent=("Печатная голова Hefest",))
text(s, X, y + 0.3, 7.3, 0.4, ["Следующий шаг"], size=17, font=HEAD, color=PEARL)
chips(s, X, y + 0.8, SW - M - X, ["Датчик филамента: спроектирован, ещё не собран"], accent=("Датчик филамента: спроектирован, ещё не собран",))

# ---------- 5. comparison ----------
s = slide(BG2, "Hercules H18 и Hefest", 5)
rows = [
    ("Электроника", "8-битная плата, ~99 000 шагов/с", "32-битная SKR 3 EZ, 1 800 000+ шагов/с"),
    ("Питание", "12 В", "24 В, блок питания 350 Вт"),
    ("Хотенд", "UniHOT, до 260 °C", "CHC Pro 115 Вт, до 300 °C"),
    ("Сопло", "латунное, быстро изнашивается", "биметаллическое, для композитов"),
    ("Скорость печати", "заявлено до 150 мм/с", "до 500 мм/с (расчётная)"),
    ("Калибровка стола", "вручную, по трём точкам", "автоматическая"),
    ("Вибрации", "не гасятся", "Input Shaper по акселерометру"),
    ("Проводка к голове", "многожильный жгут", "один кабель"),
    ("Обслуживание", "вручную", "автоочистка сопла, ИИ-контроль"),
]
card(s, M, 1.4, SW - 2 * M, 5.35)
cx = [M + 0.4, M + 3.3, M + 7.4]
text(s, cx[1], 1.65, 4, 0.4, ["Hercules H18"], size=15, font=HEAD, color=PEARL)
text(s, cx[2], 1.65, 4.5, 0.4, ["Hefest"], size=15, font=HEAD, color=GOLD)
y = 2.15
for name, old, new in rows:
    ln = s.shapes.add_connector(1, Inches(M + 0.4), Inches(y), Inches(SW - M - 0.4), Inches(y))
    ln.line.color.rgb = LINE
    ln.line.width = Pt(0.5)
    alpha(ln.line._get_or_add_ln().find(qn("a:solidFill")), 0.25)
    text(s, cx[0], y + 0.1, 2.8, 0.4, [name], size=13.5, font=SEMI, color=TEXT)
    text(s, cx[1], y + 0.1, 4.0, 0.4, [old], size=13.5)
    text(s, cx[2], y + 0.1, 4.6, 0.4, [new], size=13.5, font=SEMI, color=GOLD)
    y += 0.5

# ---------- 6. print head ----------
s = slide(BG1, "Печатная голова Hefest: наша разработка", 6)
card(s, M, 1.4, 6.1, 5.35)
picture_fit(s, os.path.join(IMG, "stand_head_open.png"), M + 0.15, 1.6, 2.95, 4.95)
picture_fit(s, os.path.join(IMG, "stand_head_cover.png"), M + 3.05, 1.6, 2.9, 4.95)
y = numbered(s, 7.15, 1.55, SW - M - 7.15, [
    "Спроектирована **с нуля** под новые компоненты",
    "Подача пластика **K3D Minifeeder** встроена в раму головы",
    "Обдув детали от **одного вентилятора** вместо двух",
    "Новый **захват ремней**",
    "**Жёсткий корпус:** детали надёжно скреплены",
    "**Плата головы сбоку:** голова ниже, верх свободен",
], size=15, gap=0.2)
link = text(s, 7.7, y + 0.15, 5.0, 0.4, ["Пояснительная записка к голове →"], size=14, font=SEMI, color=GOLD)
link.click_action.hyperlink.address = FOLDER

# ---------- 7. Klipper ----------
s = slide(BG2, "Автоматизация на Klipper", 7)
text(s, M, 1.3, SW - 2 * M, 0.7, ["Новая электроника позволила перейти на Klipper. Новые функции теперь "
                                  "добавляются настройкой прошивки, без замены деталей."], size=15, spacing=1.2)
cards = [("Очистка сопла", "Перед печатью сопло само чистится о силиконовую щётку."),
         ("Калибровка стола", "Датчик на голове измеряет стол, прошивка учитывает неровности."),
         ("Контроль печати", "Камера с ИИ видит брак и ставит печать на паузу.")]
cw = (SW - 2 * M - 2 * 0.3) / 3
for i, (h, t) in enumerate(cards):
    x = M + i * (cw + 0.3)
    card(s, x, 2.2, cw, 2.35)
    text(s, x + 0.35, 2.45, cw - 0.7, 0.5, [["I", "II", "III"][i]], size=22, font="Montserrat", color=PEARL, bold=True)
    text(s, x + 0.35, 3.0, cw - 0.7, 0.5, [h], size=18, font=HEAD, color=GOLD)
    text(s, x + 0.35, 3.5, cw - 0.7, 1.0, [t], size=14.5, spacing=1.2)
text(s, M, 4.85, SW - 2 * M, 0.4, ["Калибровки прошивкой"], size=17, font=HEAD, color=PEARL)
for i, (h, t) in enumerate((("Input Shaper", "акселерометр на голове измеряет вибрации, прошивка их гасит"),
                            ("Pressure Advance", "чёткие углы на высокой скорости"),
                            ("TMC Autotune", "моторы работают тише и плавнее"))):
    x = M + i * (cw + 0.3)
    text(s, x, 5.35, cw, 1.2, [[(h, SEMI, GOLD, 14.5)], [(t, BODY, TEXT, 14)]], spacing=1.2)

# ---------- 8. cost ----------
s = slide(BG1, "Сколько стоят новые детали", 8)
card(s, M, 1.45, 7.6, 4.3)
y = 1.8
for h, v in (("Этап 1: хотенд, экструдер, блок питания, обдув", "6 121 ₽"),
             ("Этап 2: основная плата с 5 драйверами, плата головы, датчик стола, сопло, очистка сопла, камера", "13 465 ₽")):
    text(s, M + 0.4, y, 4.9, 1.0, [h], size=14.5, spacing=1.2)
    text(s, M + 5.2, y, 2.05, 0.6, [v], size=22, font=HEAD, color=TEXT, align=PP_ALIGN.RIGHT)
    y += 1.2
ln = s.shapes.add_connector(1, Inches(M + 0.4), Inches(y), Inches(M + 7.2), Inches(y))
ln.line.color.rgb = LINE
alpha(ln.line._get_or_add_ln().find(qn("a:solidFill")), 0.35)
text(s, M + 0.4, y + 0.3, 3, 0.6, ["Итого"], size=20, font=HEAD, color=PEARL)
text(s, M + 3.8, y + 0.2, 3.45, 0.7, ["19 586 ₽"], size=32, font=HEAD, color=GOLD, align=PP_ALIGN.RIGHT)
card(s, 8.55, 1.45, SW - M - 8.55, 4.3, line=GOLD, line_a=0.7)
text(s, 8.9, 1.8, SW - M - 9.25, 1.2, ["Новый закрытый принтер класса Bambu Lab P1S Combo"], size=15, spacing=1.2)
text(s, 8.9, 2.95, SW - M - 9.25, 0.8, ["от 70 000 ₽"], size=27, font=HEAD, color=GOLD)
text(s, 8.9, 4.0, SW - M - 9.25, 1.5, ["Цены магазинов Regard и Xcom"], size=12.5, spacing=1.2)
text(s, M, 6.05, SW - 2 * M, 0.6, ["Рама, рельсы и стол остаются: платим только за узлы, которые меняют возможности принтера"],
     size=15, font=SEMI, color=TEXT)

# ---------- 9. business ----------
s = slide(BG2, "Бизнес-модель", 9)
cw = (SW - 2 * M - 2 * 0.3) / 3
top, hh = 1.35, 4.15
# what we sell
x = M
card(s, x, top, cw, hh)
text(s, x + 0.3, top + 0.25, cw - 0.6, 0.4, ["Что продаём"], size=17, font=HEAD, color=PEARL)
text(s, x + 0.3, top + 0.75, cw - 0.6, 0.8, ["Технологию модернизации"], size=16, font=HEAD, color=GOLD, spacing=1.05)
numbered(s, x + 0.3, top + 1.55, cw - 0.6, ["Инструкция с фото", "Файлы деталей и настройки Klipper", "Программа курса для учеников"],
         size=13.5, gap=0.08, num_w=0.5)
text(s, x + 0.3, top + 3.05, cw - 0.6, 0.8, [[("55 000 ₽", HEAD, GOLD, 18)], [("лицензия на школу, на весь парк", BODY, TEXT, 12.5)]], spacing=1.15)
# economics
x = M + cw + 0.3
card(s, x, top, cw, hh)
text(s, x + 0.3, top + 0.25, cw - 0.6, 0.4, ["Экономика"], size=17, font=HEAD, color=PEARL)
yy = top + 0.8
for big, small in (("95 %", "маржа: ни склада, ни доставки"), ("2 продажи", "и запуск окупился"), ("10 школ", "в 2027 году: 550 000 ₽ выручки")):
    text(s, x + 0.3, yy, cw - 0.6, 1.0, [[(big, HEAD, GOLD, 21)], [(small, BODY, TEXT, 13)]], spacing=1.15)
    yy += 1.0
# client
x = M + 2 * (cw + 0.3)
card(s, x, top, cw, hh)
text(s, x + 0.3, top + 0.25, cw - 0.6, 0.4, ["Что получает клиент"], size=17, font=HEAD, color=PEARL)
numbered(s, x + 0.3, top + 1.2, cw - 0.6, ["**Экономия около 43 500 ₽** на каждом принтере",
                                           "**Современный принтер:** Klipper, автокалибровка, камера с ИИ",
                                           "**Готовый курс** для учеников"], size=13.5, gap=0.14, num_w=0.5)
text(s, x + 0.3, top + 3.25, cw - 0.6, 0.7, [[("Конечный пользователь", SEMI, PEARL, 12.5)],
                                              [("школы, инженерные центры, «Кванториумы»", BODY, TEXT, 12.5)]], spacing=1.15)
# first customer
card(s, M, 5.7, SW - 2 * M, 1.1, line=GOLD, line_a=0.85, fill_a=0.6)
text(s, M + 0.4, 5.7, 3.0, 1.1, ["Первый заказчик"], size=16, font=HEAD, color=PEARL, anchor=MSO_ANCHOR.MIDDLE)
text(s, M + 3.3, 5.7, 5.2, 1.1, [[("Лицей № 1523", HEAD, GOLD, 22)], [("Предуниверситарий НИЯУ МИФИ", BODY, TEXT, 12.5)]],
     anchor=MSO_ANCHOR.MIDDLE, spacing=1.1)
ok = card(s, 8.75, 5.99, 3.35, 0.52, fill=GOLD, fill_a=1.0, line=None, radius=0.15)
text(s, 8.75, 5.99, 3.35, 0.52, ["✓ Пилот уже согласован"], size=14, font=SEMI, color=RGBColor(0x0A, 0x22, 0x30),
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

# ---------- 10. team ----------
s = slide(BG1, "Команда «Печатники»", 10)
team = [("eremey", "Еремей", "электроника", "Обновил электронику и перевёл принтер на Klipper"),
        ("andrey", "Андрей", "конструктор, капитан", "Спроектировал печатную голову и обдув"),
        ("ilya", "Илья", "сборка", "Собрал принтер, настроил калибровку стола и очистку сопла"),
        ("pasha", "Паша", "компьютерное зрение", "Сделал систему, которая видит брак и останавливает печать"),
        ("petr", "Петя", "закупки и программирование", "Закупал комплектующие, помогал с программированием")]
y = 1.45
for key, name, role, what in team:
    s.shapes.add_picture(circle_photo(os.path.join(IMG, f"team_{key}.jpg"), key), Inches(M), Inches(y), Inches(0.85), Inches(0.85))
    text(s, M + 1.1, y + 0.02, 6.4, 0.9, [[(name + "  ", HEAD, TEXT, 15), (role, SEMI, PEARL, 12.5)],
                                          [(what, BODY, TEXT, 13)]], spacing=1.25)
    y += 1.08
X = 8.3
card(s, X, 1.35, SW - M - X, 5.35)
for i, (img, head, sub, link) in enumerate((("qr.png", "Все материалы проекта", "Google Диск", FOLDER),
                                            ("qr_telegram.png", "Telegram", "@Hefestbuild", "https://t.me/Hefestbuild"))):
    yy = 1.7 + i * 2.45
    pic = s.shapes.add_picture(os.path.join(IMG, img), Inches(X + 0.35), Inches(yy), Inches(1.75), Inches(1.75))
    pic.click_action.hyperlink.address = link
    text(s, X + 2.35, yy + 0.35, SW - M - X - 2.6, 1.3, [[(head, HEAD, PEARL, 15)], [(sub, SEMI, GOLD, 13.5)]], spacing=1.25)

prs.save(OUT)
print("saved", OUT)
