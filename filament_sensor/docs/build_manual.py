"""Builds the Russian assembly manual: manual_ru.html plus img/, which print_pdf.mjs turns into the PDF.

Run, after cad/render.py and cad/render.mjs have written the pictures:
    python3 build_manual.py <dir with the rendered PNGs> <points.json>
    NODE_PATH=$(npm root -g) node print_pdf.mjs manual_ru.html ../Hefest_filament_sensor_v2_assembly_RU.pdf
"""
import json
import os
import sys

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
INK = "#1d2430"
ACCENT = "#c2410c"


def figure(name, labels=(), arrows=(), caption="", width=None, flex=None, mm=85, crop=None):
    """Picture with numbered callouts.  labels: (point, text, x and y of the badge in the picture); arrows: (from point, to point).
    mm is the width of the picture on paper: the callouts are sized by it."""
    im = Image.open(os.path.join(RENDERS, name + ".png")).convert("RGB")
    pts = {k: list(v) for k, v in POINTS.get(name, {}).items()}
    labels = [list(l) for l in labels]
    if crop is None:
        # trim the white margins, keeping the callouts inside the picture
        x0, y0, x1, y1 = ImageChops.difference(im, Image.new("RGB", im.size, "white")).point(lambda v: 255 if v > 12 else 0).getbbox()
        pad = 2.4 * (x1 - x0) / mm * 1.25
        for _, _, bx, by in labels:
            x0, y0, x1, y1 = min(x0, bx - pad), min(y0, by - pad), max(x1, bx + pad), max(y1, by + pad)
        crop = (max(0, int(x0 - 12)), max(0, int(y0 - 12)), min(im.width, int(x1 + 12)), min(im.height, int(y1 + 12)))
    im = im.crop(crop)
    for v in pts.values():
        v[0] -= crop[0]
        v[1] -= crop[1]
    for l in labels:
        l[2] -= crop[0]
        l[3] -= crop[1]
    w, h = im.size
    os.makedirs(os.path.join(HERE, "img"), exist_ok=True)
    im.save(os.path.join(HERE, "img", name + ".jpg"), quality=90)
    r = 2.4 * w / mm
    style = f"flex:{flex}" if flex else f"width:{width or '100%'}"
    svg = []
    for a, b in arrows:
        (x0, y0), (x1, y1) = pts[a], pts[b]
        svg.append(f'<line x1="{x0:.0f}" y1="{y0:.0f}" x2="{x1:.0f}" y2="{y1:.0f}" stroke="{ACCENT}" stroke-width="{r * 0.2:.1f}" '
                   f'stroke-dasharray="{r * 0.5:.0f} {r * 0.35:.0f}" marker-end="url(#ah)"/>')
    for key, text, bx, by in labels:
        x, y = pts[key]
        svg.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{bx:.0f}" y2="{by:.0f}" stroke="{INK}" stroke-width="{r * 0.11:.1f}"/>')
        svg.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r * 0.2:.1f}" fill="{INK}"/>')
        svg.append(f'<circle cx="{bx:.0f}" cy="{by:.0f}" r="{r:.1f}" fill="#fff" stroke="{INK}" stroke-width="{r * 0.13:.1f}"/>')
        svg.append(f'<text x="{bx:.0f}" y="{by + r * 0.36:.0f}" font-size="{r * 1.05:.0f}" text-anchor="middle" font-weight="700" fill="{INK}">{text}</text>')
    defs = (f'<defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
            f'<path d="M0 0 L10 5 L0 10 z" fill="{ACCENT}"/></marker></defs>')
    cap = f"<figcaption>{caption}</figcaption>" if caption else ""
    return (f'<figure style="{style}"><div class="pic"><img src="img/{name}.jpg" alt="">'
            f'<svg viewBox="0 0 {w} {h}">{defs}{"".join(svg)}</svg></div>{cap}</figure>')


def n(i):
    return f'<span class="n">{i}</span>'


def wiring_svg():
    wire = lambda d, c: f'<path d="{d}" fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round"/>'
    pin = lambda x, y, t, anchor="start", dx=14: (f'<circle cx="{x}" cy="{y}" r="7" fill="#fff" stroke="{INK}" stroke-width="2"/>'
                                                  f'<text x="{x + dx}" y="{y + 5}" text-anchor="{anchor}" class="t">{t}</text>')
    s = ['<svg viewBox="0 0 900 360" class="diagram">',
         '<style>.t{font:600 15px Inter,sans-serif;fill:#1d2430}.h{font:700 16px Inter,sans-serif;fill:#1d2430}.s{font:13px Inter,sans-serif;fill:#52607a}</style>',
         # sensor side
         '<rect x="20" y="20" width="300" height="320" rx="14" fill="#eef1f5" stroke="#1d2430" stroke-width="2"/>',
         '<text x="40" y="48" class="h">Датчик прутка</text>',
         '<rect x="40" y="70" width="200" height="100" rx="8" fill="#fff" stroke="#1d2430" stroke-width="1.5"/>',
         '<text x="52" y="92" class="t">Микровыключатель</text><text x="52" y="110" class="s">NC не подключается</text>',
         '<rect x="40" y="200" width="200" height="120" rx="8" fill="#fff" stroke="#1d2430" stroke-width="1.5"/>',
         '<text x="52" y="222" class="t">Оптический модуль</text><text x="52" y="240" class="s">FC-33 / FC-03</text>',
         # board side
         '<rect x="600" y="20" width="280" height="320" rx="14" fill="#eef1f5" stroke="#1d2430" stroke-width="2"/>',
         '<text x="620" y="48" class="h">Плата BTT SKR 3 EZ</text>',
         '<rect x="640" y="70" width="220" height="100" rx="8" fill="#fff" stroke="#1d2430" stroke-width="1.5"/>',
         '<text x="850" y="92" text-anchor="end" class="t">разъём E0DET</text>',
         '<rect x="640" y="200" width="220" height="120" rx="8" fill="#fff" stroke="#1d2430" stroke-width="1.5"/>',
         '<text x="850" y="222" text-anchor="end" class="t">разъём E1DET</text>',
         wire("M240 125 C 420 125, 460 125, 640 125", "#2563eb"),
         wire("M240 150 C 420 150, 460 150, 640 150", "#111827"),
         wire("M240 262 C 420 262, 460 250, 640 250", "#dc2626"),
         wire("M240 284 C 420 284, 460 275, 640 275", "#111827"),
         wire("M240 306 C 420 306, 460 300, 640 300", "#16a34a"),
         pin(240, 125, "NO", "end", -14), pin(240, 150, "C (COM)", "end", -14),
         pin(240, 262, "VCC", "end", -14), pin(240, 284, "GND", "end", -14), pin(240, 306, "OUT (D0)", "end", -14),
         pin(640, 125, "сигнал PC2"), pin(640, 150, "GND"), '<text x="654" y="112" class="s">+5V не подключается</text>',
         pin(640, 250, "+5V"), pin(640, 275, "GND"), pin(640, 300, "сигнал PA0"),
         '</svg>']
    return "".join(s)


def route_svg():
    s = ['<svg viewBox="0 0 900 250" class="diagram">',
         '<style>.t{font:600 15px Inter,sans-serif;fill:#1d2430}.s{font:13px Inter,sans-serif;fill:#52607a}</style>',
         '<defs><marker id="ar" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="#c2410c"/></marker></defs>',
         # spool
         '<circle cx="90" cy="120" r="70" fill="#eef1f5" stroke="#1d2430" stroke-width="2"/><circle cx="90" cy="120" r="18" fill="#fff" stroke="#1d2430" stroke-width="2"/>',
         '<text x="90" y="215" text-anchor="middle" class="t">катушка</text>',
         # filament from spool to sensor
         '<path d="M140 70 C 200 60, 220 70, 262 80" fill="none" stroke="#e23d3d" stroke-width="3"/>',
         '<path d="M240 77 L 300 86" fill="none" stroke="#9aa3b2" stroke-width="9" stroke-linecap="round"/>',
         '<text x="225" y="50" text-anchor="middle" class="s">короткая трубка</text><text x="225" y="34" text-anchor="middle" class="s">30–50 мм</text>',
         # sensor
         '<rect x="300" y="55" width="130" height="80" rx="10" fill="#cfd6e0" stroke="#1d2430" stroke-width="2"/>',
         '<text x="365" y="90" text-anchor="middle" class="t">датчик</text>',
         '<path d="M325 112 L 405 112" stroke="#c2410c" stroke-width="3" marker-end="url(#ar)"/>',
         '<text x="365" y="160" text-anchor="middle" class="s">закреплён на раме,</text><text x="365" y="176" text-anchor="middle" class="s">стрелка — к голове</text>',
         # tube to the head
         '<path d="M430 95 C 560 95, 600 20, 700 30 S 770 80, 770 110" fill="none" stroke="#9aa3b2" stroke-width="9" stroke-linecap="round"/>',
         '<path d="M430 95 C 560 95, 600 20, 700 30 S 770 80, 770 110" fill="none" stroke="#e23d3d" stroke-width="2"/>',
         '<text x="590" y="110" text-anchor="middle" class="t">трубка PTFE 4×2</text>',
         '<text x="590" y="128" text-anchor="middle" class="s">оба конца закреплены,</text><text x="590" y="144" text-anchor="middle" class="s">плавная петля с запасом</text>',
         # head
         '<rect x="720" y="110" width="100" height="90" rx="8" fill="#eef1f5" stroke="#1d2430" stroke-width="2"/>',
         '<rect x="752" y="104" width="36" height="10" rx="3" fill="#f28c28" stroke="#1d2430" stroke-width="1.5"/>',
         '<text x="770" y="150" text-anchor="middle" class="t">голова</text><text x="770" y="168" text-anchor="middle" class="s">экструдер</text>',
         '<path d="M760 200 L 770 222 L 780 200 z" fill="#b8860b" stroke="#1d2430" stroke-width="1.5"/>',
         '<text x="796" y="100" class="s">втулка</text>',
         '</svg>']
    return "".join(s)


CSS = """
@page { size: A4; margin: 13mm 14mm 15mm 14mm; }
* { box-sizing: border-box; }
html { font-family: Inter, 'DejaVu Sans', sans-serif; font-size: 10.2pt; color: #1d2430; line-height: 1.42; }
body { margin: 0; }
h1 { font-size: 23pt; line-height: 1.15; margin: 0 0 2mm; letter-spacing: -0.01em; }
h2 { font-size: 14.5pt; margin: 7mm 0 2.5mm; padding-bottom: 1.2mm; border-bottom: 0.6mm solid #c2410c; break-after: avoid; }
h3 { font-size: 11.5pt; margin: 4mm 0 1.5mm; break-after: avoid; }
p { margin: 0 0 2.2mm; }
.lead { font-size: 11.2pt; color: #3a4558; margin-bottom: 3mm; }
.sub { color: #52607a; font-size: 10pt; margin-bottom: 3.5mm; }
ul, ol { margin: 0 0 2.2mm; padding-left: 5.5mm; }
li { margin-bottom: 1mm; }
code, pre { font-family: 'JetBrains Mono', 'DejaVu Sans Mono', monospace; font-size: 8.8pt; }
code { background: #eef1f5; padding: 0.2mm 1mm; border-radius: 0.8mm; white-space: nowrap; }
pre { background: #eef1f5; border-radius: 1.5mm; padding: 2.5mm 3.5mm; margin: 0 0 2.5mm; white-space: pre-wrap; line-height: 1.45; break-inside: avoid; }
table { border-collapse: collapse; width: 100%; margin: 0 0 3mm; font-size: 9.6pt; }
th { text-align: left; background: #1d2430; color: #fff; padding: 1.6mm 2.2mm; font-weight: 600; }
td { padding: 1.6mm 2.2mm; border-bottom: 0.2mm solid #c7cedb; vertical-align: top; }
tr { break-inside: avoid; }
td.c, th.c { text-align: center; white-space: nowrap; }
figure { margin: 0 auto 2mm; break-inside: avoid; }
.pic { position: relative; }
.pic img { display: block; width: 100%; }
.pic svg { position: absolute; left: 0; top: 0; width: 100%; height: 100%; font-family: Inter, sans-serif; }
figcaption { font-size: 9pt; color: #52607a; text-align: center; margin-top: 0.5mm; }
.n { display: inline-block; min-width: 4.6mm; height: 4.6mm; line-height: 4.2mm; border: 0.35mm solid #1d2430; border-radius: 2.3mm; text-align: center;
     font-weight: 700; font-size: 8.6pt; padding: 0 0.6mm; margin-right: 0.6mm; vertical-align: 0.1mm; }
.step { break-inside: avoid; border: 0.3mm solid #c7cedb; border-radius: 2.5mm; padding: 3.5mm 4.5mm 2.5mm; margin-bottom: 4mm; }
.step h3 { margin-top: 0; font-size: 12.5pt; }
.step h3 b { display: inline-block; background: #c2410c; color: #fff; border-radius: 1.5mm; padding: 0.3mm 2.4mm; margin-right: 2mm; }
.cols { display: flex; gap: 5mm; align-items: flex-start; }
.cols > * { flex: 1; min-width: 0; }
.note { border-left: 1mm solid #c2410c; background: #fdf3ec; padding: 2.2mm 3.5mm; margin: 0 0 3mm; border-radius: 0 1.5mm 1.5mm 0; break-inside: avoid; }
.note.grey { border-color: #52607a; background: #f1f3f7; }
.ok { color: #15803d; font-weight: 700; }
.diagram { width: 100%; display: block; margin: 0 auto 2mm; break-inside: avoid; }
.page { break-before: page; }
.legend { columns: 3; column-gap: 6mm; font-size: 9.6pt; margin-bottom: 2mm; }
.legend div { break-inside: avoid; margin-bottom: 0.9mm; }
.small { font-size: 9.2pt; color: #3a4558; }
"""


def build():
    h = []
    A = h.append

    # ------------------------------------------------------------------ title page
    A("<h1>Датчик прутка v2 для принтера Hefest</h1>")
    A('<p class="sub">Инструкция по печати, сборке, подключению и настройке · прошивка Klipper, плата BTT SKR 3 EZ</p>')
    A('<p class="lead">Старый датчик — концевик: он видит только «пруток есть / прутка нет». Новый ещё и измеряет, сколько прутка '
      'реально прошло, и сравнивает с тем, сколько подал экструдер. Так принтер замечает застревание, засор сопла и неисправность '
      'экструдера, ставит печать на паузу и пишет вероятную причину.</p>')
    A('<div class="cols">')
    A(figure("open", caption="Датчик без крышки", mm=88, labels=[("wheel", "1", 430, 220), ("opto", "2", 900, 210), ("idler", "3", 1440, 490), ("spring", "4", 1470, 710), ("switch", "5", 430, 1000), ("adjust", "6", 1210, 1000), ("tube_in", "7", 180, 710), ("tube_out", "8", 1475, 260), ("cable", "9", 190, 480)]))
    A(figure("closed", caption="Собранный датчик: 93 × 67 × 19 мм, два уха под винты M4", crop=(100, 150, 1540, 1060), mm=88))
    A("</div>")
    A('<div class="legend">'
      f"<div>{n(1)} измерительное колесо с 16 зубьями — его вращает пруток</div>"
      f"<div>{n(2)} оптический модуль — считает зубья</div>"
      f"<div>{n(3)} рычаг с роликом — прижимает пруток к колесу</div>"
      f"<div>{n(4)} пружина рычага</div>"
      f"<div>{n(5)} микровыключатель на салазках — «пруток есть»</div>"
      f"<div>{n(6)} регулировочный винт выключателя</div>"
      f"<div>{n(7)} вход прутка (от катушки)</div>"
      f"<div>{n(8)} выход: трубка PTFE к печатающей голове</div>"
      f"<div>{n(9)} вывод проводов</div>"
      "</div>")

    A("<h2>1. Что датчик определяет</h2>")
    A("<table><tr><th style='width:27%'>Неисправность</th><th style='width:38%'>Как датчик её видит</th><th>Что делает принтер</th></tr>"
      "<tr><td><b>Пруток закончился</b></td><td>Микровыключатель отпущен.</td><td>Пауза, сообщение о конце прутка. "
      "Продолжить печать нельзя, пока пруток не вставлен.</td></tr>"
      "<tr><td><b>Пруток застрял</b> (запутался на катушке, зажат в трубке)</td><td>Экструдер подаёт, а колесо не вращается: "
      "10 мм подачи без единого сигнала.</td><td rowspan='3'>Пауза. Затем короткая самопроверка: принтер тянет 12 мм прутка назад, "
      "возвращает и медленно подаёт ещё 12 мм, глядя на колесо. По результату пишет причину в консоль (раздел 9).</td></tr>"
      "<tr><td><b>Засор сопла</b></td><td>Полный засор — как застревание. Частичный — пруток идёт, но меньше заданного: "
      "меньше 60 % на двух отрезках по 30 мм подряд.</td></tr>"
      "<tr><td><b>Неисправность экструдера</b> (шестерни проскальзывают или забиты, ослаб прижим, не крутит мотор)</td>"
      "<td>Как застревание или малая подача; при самопроверке пруток не движется ни назад, ни вперёд.</td></tr></table>")
    A('<p class="small">Запутавшуюся катушку и полностью забитое сопло датчик друг от друга не отличает — подробнее в разделе 9.</p>')

    # ------------------------------------------------------------------ parts
    A('<h2 class="page">2. Что понадобится</h2>')
    A('<div class="cols"><div>')
    A("<table><tr><th class='c'>№</th><th>Напечатать</th><th class='c'>Шт.</th></tr>"
      "<tr><td class='c'>1</td><td>Корпус — <code>base.stl</code></td><td class='c'>1</td></tr>"
      "<tr><td class='c'>2</td><td>Крышка — <code>lid.stl</code></td><td class='c'>1</td></tr>"
      "<tr><td class='c'>3</td><td>Колесо — <code>wheel.stl</code></td><td class='c'>1</td></tr>"
      "<tr><td class='c'>4</td><td>Рычаг — <code>arm.stl</code></td><td class='c'>1</td></tr>"
      "<tr><td class='c'>5</td><td>Салазки выключателя — <code>sled.stl</code></td><td class='c'>1</td></tr>"
      "<tr><td class='c'>—</td><td>Втулка трубки в крышку головы — <code>bushing.stl</code> (по желанию)</td><td class='c'>1</td></tr></table>")
    A("<table><tr><th class='c'>№</th><th>Купить</th><th class='c'>Шт.</th></tr>"
      "<tr><td class='c'>6</td><td>Подшипник 623ZZ (3 × 10 × 4 мм)</td><td class='c'>2</td></tr>"
      "<tr><td class='c'>7</td><td>Оптический щелевой модуль FC-33 или FC-03 («датчик скорости» на LM393, плата 32 × 14 мм, щель 5 мм)</td><td class='c'>1</td></tr>"
      "<tr><td class='c'>8</td><td>Микровыключатель KW11-3Z с рычажком, лучше с роликом (корпус 20 × 10 × 6,4 мм). Подойдёт выключатель от старого датчика</td><td class='c'>1</td></tr>"
      "<tr><td class='c'>9</td><td>Пружина от шариковой ручки, ⌀ 4–5,5 мм</td><td class='c'>1</td></tr>"
      "<tr><td class='c'>10</td><td>Винт M3 × 8 (ось колеса, ось рычага, 6 на крышку)</td><td class='c'>8</td></tr>"
      "<tr><td class='c'>11</td><td>Шайба M3</td><td class='c'>1</td></tr>"
      "<tr><td class='c'>12</td><td>Винт M3 × 16 (можно M3 × 20) — регулировочный</td><td class='c'>1</td></tr>"
      "<tr><td class='c'>13</td><td>Трубка PTFE 4 × 2 мм: до головы + 5 см на вход</td><td class='c'>—</td></tr>"
      "<tr><td class='c'>—</td><td>Провода: 2 жилы к выключателю, 3 жилы к модулю (с гнёздами «Dupont» со стороны модуля), разъёмы под плату, маленькая стяжка</td><td class='c'>—</td></tr></table>")
    A('<p class="small">Инструмент: шестигранник под M3, паяльник, кусачки, штангенциркуль.</p>')
    A("</div>")
    A(figure("exploded", flex=0.95, mm=85, caption="Состав датчика. Номера — как в таблицах", labels=[("base", "1", 330, 1660), ("lid", "2", 300, 770), ("wheel", "3", 330, 900), ("opto", "7", 300, 1040), ("switch", "8", 330, 1190), ("sled", "5", 330, 1390), ("tube_in", "13", 140, 1400), ("lid_screw", "10", 330, 400), ("screw_axle", "10", 1340, 800), ("screw_pivot", "10", 1300, 900), ("washer", "11", 1380, 1000), ("spring", "9", 1400, 1230), ("arm", "4", 1330, 1350), ("brg_idler", "6", 1130, 1500), ("adjust", "12", 1260, 1680)]))
    A("</div>")

    A("<h2>3. Печать</h2>")
    A(figure("plate", width="92%", mm=165, caption="Детали в файлах STL уже лежат так, как их надо печатать: корпус дном вниз, крышка наружной стороной вниз, колесо зубьями вниз",
             crop=(0, 150, 1800, 640)))
    A("<ul>"
      "<li><b>Поддержки не нужны</b> ни для одной детали. Сопло 0,4 мм, слой 0,2 мм, 3 периметра, заполнение 25–30 %.</li>"
      "<li>Пластик: PETG; если датчик будет стоять в тёплой камере — ABS/ASA. PLA годится только вне камеры.</li>"
      "<li><b>Колесо — только из чёрного или другого тёмного непрозрачного пластика.</b> Белый, натуральный и полупрозрачный пластик "
      "пропускает инфракрасный свет, и модуль не увидит зубья.</li>"
      "<li>Расход — около 40 г пластика, время — примерно 3 часа на все детали.</li></ul>")
    A('<div class="note"><b>Перед печатью измерьте купленные детали.</b> Модули и выключатели разных продавцов немного отличаются. '
      "В модели заложены: плата модуля 32 × 14 × 1,6 мм; чёрная оптопара — 12,4 мм поперёк щели, 6,3 мм вдоль, высота над платой 10,6 мм, "
      "щель 5 мм; корпус выключателя 19,8 × 10,2 × 6,4 мм. Отличие до 0,5 мм не мешает. Если больше — поправьте числа в "
      "<code>filament_sensor/cad/params.py</code> и пересоберите модели командой <code>python3 build.py</code>.</div>")

    # ------------------------------------------------------------------ assembly
    A('<h2>4. Сборка</h2>')
    A("<p>Винты M3 вкручиваются прямо в пластик и сами нарезают резьбу. Крутите без усилия: как только винт сел — стоп.</p>")

    A('<div class="step"><h3><b>Шаг 1</b>Подшипники</h3><div class="cols"><div>'
      f"<p>{n('A')} Положите колесо зубьями вниз, как оно печаталось. Вдавите подшипник в гнездо ступицы до упора.</p>"
      f"<p>{n('B')} Второй подшипник наденьте на штырь рычага до упора.</p>"
      "<p class='small'>Подшипник должен сидеть плотно. Болтается — капните суперклея на наружное кольцо (в колесе) или на штырь (на рычаге), "
      "не попадая на шарики. Не входит — снимите ножом наплыв первого слоя на краю отверстия.</p></div>")
    A(figure("s1", flex=1.1, mm=95, arrows=[("b1", "hub"), ("b2", "post_top")],
             labels=[("b1", "A", 350, 360), ("b2", "B", 790, 140)]))
    A("</div></div>")

    A('<div class="step"><h3><b>Шаг 2</b>Рычаг и пружина</h3><div class="cols"><div>'
      f"<p>{n(1)} Наденьте рычаг на стойку в корпусе, подшипником к середине корпуса.</p>"
      f"<p>{n(2)} Положите шайбу, вкрутите винт M3 × 8 до упора. Шайба ложится на стойку, а не на рычаг, "
      "поэтому рычаг после затяжки должен свободно качаться.</p>"
      f"<p>{n(3)} Укоротите пружину кусачками до 18–20 мм. Наденьте один её конец на шип хвоста рычага, сожмите и уложите "
      "в канавку между хвостом и стенкой корпуса.</p>"
      "<p class='small'>Проверка: отведите ролик пальцем и отпустите — он должен вернуться сам.</p></div>")
    A(figure("s2", flex=1.35, mm=100, arrows=[("ring", "boss"), ("spring", "trough")],
             labels=[("arm", "1", 800, 400), ("screw", "2", 900, 200), ("spring", "3", 1450, 450)]))
    A("</div></div>")

    A('<div class="step"><h3><b>Шаг 3</b>Колесо</h3><div class="cols"><div>'
      f"<p>{n(1)} Отведите ролик рычага пальцем и опустите колесо зубьями вверх на конус в корпусе.</p>"
      f"<p>{n(2)} Вкрутите винт M3 × 8 сквозь подшипник. Затягивайте слегка: винт прижимает только внутреннее кольцо подшипника.</p>"
      "<p class='small'>Проверка: колесо вращается от лёгкого толчка и не задевает корпус; ролик рычага прижат к канавке ступицы.</p></div>")
    A(figure("s3", flex=1.35, mm=100, arrows=[("hub", "axle")],
             labels=[("wheel", "1", 480, 380), ("screw", "2", 1040, 200)]))
    A("</div></div>")

    A('<div class="step"><h3><b>Шаг 4</b>Микровыключатель</h3><div class="cols"><div>'
      f"<p>{n(1)} Припаяйте два провода к выводам <b>C</b> (COM) и <b>NO</b>. Вывод NC остаётся свободным. "
      "Провода сразу отогните вверх.</p>"
      f"<p>{n(2)} Положите салазки в корпус между двумя направляющими рёбрами, выступом — к середине корпуса.</p>"
      f"<p>{n(3)} Уложите выключатель в салазки: рычажком к каналу прутка, выводами к стенке корпуса, "
      "шарниром рычажка — в сторону входа прутка.</p>"
      f"<p>{n(4)} Снаружи вкрутите винт M3 × 16 в прилив на стенке, пока он не коснётся выступа салазок.</p></div>")
    A(figure("s4", flex=1.35, mm=100, arrows=[("sled", "rails"), ("screw", "boss")],
             labels=[("term", "1", 330, 900), ("sled", "2", 520, 1110), ("switch", "3", 300, 400), ("screw", "4", 1300, 1080)]))
    A("</div></div>")

    A('<div class="step"><h3><b>Шаг 5</b>Оптический модуль</h3><div class="cols"><div>'
      "<p>Сверху модуль на место не опустить: мешают зубья колеса. Он ставится сбоку и задвигается.</p>"
      f"<p>{n(1)} Поставьте плату на длинное ребро в паз у задней стенки: чёрной оптопарой к колесу, щелью горизонтально, "
      "на 17 мм ближе к выходу прутка, чем колесо, — там зубья до оптопары не достают.</p>"
      f"<p>{n(2)} Сдвиньте плату по пазу в сторону входа прутка до упора в ребро. Зубья войдут в щель.</p>"
      f"<p>{n(3)} Наденьте на штыри три провода: VCC, GND, OUT (на некоторых модулях подписано D0).</p>"
      "<p class='small'>Проверка: прокрутите колесо на полный оборот — зубья проходят в щели, ничего не задевая.</p></div>")
    A(figure("s5", flex=1.35, mm=100, arrows=[("up", "down"), ("down", "home")],
             labels=[("up", "1", 560, 200), ("home", "2", 380, 330), ("pins", "3", 290, 520)]))
    A("</div></div>")

    A('<div class="step"><h3><b>Шаг 6</b>Настройка выключателя</h3><div class="cols"><div>'
      f"<p>{n(1)} Вставьте отрезок прутка через весь датчик: мимо рычажка выключателя, между колесом и роликом, до выхода.</p>"
      f"<p>{n(2)} Вкручивайте регулировочный винт. Он двигает салазки с выключателем к прутку. "
      "Как только выключатель <b>щёлкнет</b> — сделайте ещё один оборот и остановитесь.</p>"
      f"<p>{n(3)} Вытяните пруток: выключатель должен щёлкнуть обратно. Вставьте — щёлкает снова.</p>"
      "<p class='small'>Если после вынимания прутка щелчка нет — винт вкручен слишком далеко: выкрутите его на 1–2 оборота "
      "и подвиньте салазки пальцем к винту.</p>"
      f"<p>{n(4)} Провода выключателя проведите к вырезу в стенке над каналом прутка — в промежутке между краем корпуса и "
      "перегородкой, чтобы они не легли на рычажок.</p></div>")
    A(figure("s6", flex=1.35, mm=100,
             labels=[("fil", "1", 90, 640), ("adjust", "2", 980, 1330), ("roller", "3", 700, 640), ("fence", "4", 300, 600)]))
    A("</div></div>")

    A('<div class="step"><h3><b>Шаг 7</b>Трубки, провода, крышка</h3><div class="cols"><div>'
      f"<p>{n(1)} Обрежьте трубки PTFE ровно, под прямым углом. Уложите концы в полукруглые гнёзда на входе и выходе, до упора (10 мм).</p>"
      f"<p>{n(2)} Все пять проводов выведите через вырез в стенке и притяните стяжкой через две прорези в дне.</p>"
      f"<p>{n(3)} Накройте крышкой: стрелка на крышке смотрит по ходу прутка — от катушки к голове. "
      "Рёбра крышки зажимают трубки и удерживают плату, выключатель и пружину.</p>"
      f"<p>{n(4)} Вкрутите шесть винтов M3 × 8.</p>"
      "<p class='small'>Проверка: потяните за трубки — они не должны выходить. Протяните пруток рукой: он идёт с лёгким "
      "сопротивлением, без рывков.</p></div>")
    A(figure("s7", flex=1.35, mm=100,
             labels=[("tube_in", "1", 200, 1240), ("cable", "2", 200, 800), ("lid", "3", 260, 620), ("screw", "4", 520, 330)]))
    A("</div></div>")

    # ------------------------------------------------------------------ wiring
    A('<h2>5. Подключение к плате</h2>')
    A(wiring_svg())
    A("<ul>"
      "<li>Выключатель включается вместо старого датчика, в тот же разъём <b>E0DET</b>, но к выводам <b>C и NO</b>: с прутком цепь замкнута. "
      "Если провод оборвётся, принтер увидит «прутка нет» и остановится, а не будет печатать вслепую.</li>"
      "<li>Модуль питается от +5 В разъёма <b>E1DET</b>, сигнал идёт на вывод PA0.</li>"
      "<li><b>Порядок контактов в разъёмах смотрите по подписям на плате</b> (или по схеме SKR 3 EZ) и проверьте мультиметром, где +5 В и GND, "
      "до того как включать модуль. Перепутанные +5 В и GND модуль сожгут.</li>"
      "<li>В гнёздах драйверов E0 и E1 не должно быть драйверов и перемычек DIAG: выводы E0DET и E1DET общие с ними.</li>"
      "<li>Подключайте при выключенном принтере.</li></ul>")
    A('<div class="note grey">На большинстве модулей два светодиода: один горит всегда (питание), второй меняется, когда зуб входит в щель. '
      "Это самая простая проверка: включили принтер, протянули пруток — второй светодиод мигает.</div>")

    A("<h2>6. Настройка Klipper</h2>")
    A("<p>Нужны два файла из репозитория проекта: <code>klipper/extras/flow_guard.py</code> (модуль для Klipper) и "
      "<code>klipper/flow_guard.cfg</code> (его настройки).</p>"
      "<ol><li>В Fluidd откройте «Конфигурация» и загрузите оба файла в ту же папку, где лежит <code>printer.cfg</code> "
      "(если Fluidd не примет файл <code>.py</code>, скопируйте его на BTT Pi по SCP).</li>"
      "<li>Подключитесь к BTT Pi по SSH и перенесите модуль в Klipper:"
      "<pre>mv ~/printer_data/config/flow_guard.py ~/klipper/klippy/extras/\n"
      "echo klippy/extras/flow_guard.py >> ~/klipper/.git/info/exclude</pre>"
      "Вторая строка нужна, чтобы обновление Klipper не считало его «изменённым».</li>"
      "<li>В <code>printer.cfg</code> добавьте строку рядом с <code>[include fluidd.cfg]</code>:"
      "<pre>[include flow_guard.cfg]</pre></li>"
      "<li>Там же, в секции <code>[filament_switch_sensor filament_sensor]</code>, поменяйте вывод (добавился восклицательный знак):"
      "<pre>switch_pin: ^!PC2</pre></li>"
      "<li>Перезапустите Klipper целиком: <code>sudo systemctl restart klipper</code>. Команды FIRMWARE_RESTART недостаточно — "
      "новый модуль загружается только при запуске службы.</li></ol>")

    A("<h2>7. Проверка и калибровка</h2>")
    A("<p>Команды вводятся в консоли Fluidd.</p>"
      "<table><tr><th style='width:5%' class='c'>№</th><th style='width:40%'>Что сделать</th><th>Что должно получиться</th></tr>"
      "<tr><td class='c'>1</td><td><code>QUERY_FILAMENT_SENSOR SENSOR=filament_sensor</code> с прутком и без него</td>"
      "<td>С прутком — «filament detected», без прутка — «filament not detected». Если наоборот — выключатель припаян к NC вместо NO.</td></tr>"
      "<tr><td class='c'>2</td><td><code>FLOW_GUARD_STATUS</code>, протянуть рукой 10 см прутка, снова <code>FLOW_GUARD_STATUS</code></td>"
      "<td>Число «signal changes» выросло примерно на 48. Если не меняется — см. раздел 10.</td></tr>"
      "<tr><td class='c'>3</td><td>Нагреть сопло, вставить пруток в экструдер, <code>FLOW_GUARD_CALIBRATE LENGTH=100</code></td>"
      "<td>Принтер выдавит 100 мм и напишет измеренное <code>mm_per_edge</code>. Если оно отличается от 2,089 больше чем на 5 % — "
      "впишите его в <code>flow_guard.cfg</code> и перезапустите Klipper.</td></tr>"
      "<tr><td class='c'>4</td><td>Запустить любую печать и после первых слоёв остановить катушку рукой (или зажать пруток пассатижами перед датчиком)</td>"
      "<td>Через 10–15 мм подачи — пауза, в консоли «JAM», затем самопроверка и «BLOCKED». Отпустите катушку, нажмите «Продолжить».</td></tr>"
      "<tr><td class='c'>5</td><td>Во время печати перекусить пруток перед датчиком</td>"
      "<td>Когда конец пройдёт выключатель — пауза с сообщением о конце прутка.</td></tr></table>")

    # ------------------------------------------------------------------ mounting
    A('<h2>8. Установка на принтер</h2>')
    A(route_svg())
    A("<ul>"
      "<li>Закрепите датчик на раме между катушкой и головой двумя винтами M4 через уши (пазы 8 × 4,5 мм). Положение любое: "
      "плашмя, на боку, вверх дном. Стрелка на крышке — в сторону головы.</li>"
      "<li><b>От датчика до головы пруток обязательно идёт в трубке PTFE, закреплённой с обоих концов.</b> Без трубки голова при движении "
      "сама тянет и толкает пруток через датчик, и он будет давать ложные срабатывания.</li>"
      "<li>Со стороны головы трубку держит втулка <code>bushing.stl</code>: она вставляется в отверстие ⌀ 10 мм для прутка в крышке головы, "
      "трубка вдавливается во втулку. Конец трубки должен стоять прямо над входом экструдера.</li>"
      "<li>Длину трубки подберите так, чтобы голова доставала до всех четырёх углов стола, а трубка при этом шла плавной петлёй без изломов. "
      "Слишком длинная трубка тоже вредна: больше трение.</li>"
      "<li>Катушка должна вращаться легко. Тугая катушка — главная причина ложных «LOW FLOW».</li></ul>")

    A("<h2>9. Сообщения датчика и что делать</h2>")
    A("<p>При срабатывании печать ставится на паузу, голова уходит в парковку, в консоли появляются две строки: что случилось и вероятная причина. "
      "Устранив причину, нажмите «Продолжить» (RESUME).</p>"
      "<table><tr><th style='width:21%'>Сообщение</th><th style='width:33%'>Что это значит</th><th>Что делать</th></tr>"
      "<tr><td><b>Filament runout</b> / <b>RUNOUT</b></td><td>Пруток закончился или обломился до датчика.</td>"
      "<td>Вставьте новый пруток до сопла, выдавите немного, продолжайте.</td></tr>"
      "<tr><td><b>JAM</b></td><td>Экструдер подаёт, пруток стоит. Это первая строка; причина — во второй.</td><td>Смотрите вторую строку.</td></tr>"
      "<tr><td><b>LOW FLOW</b> (… %)</td><td>Пруток идёт, но заметно меньше заданного. В скобках — сколько процентов прошло.</td><td>Смотрите вторую строку.</td></tr>"
      "<tr><td><b>BLOCKED</b></td><td>Назад пруток идёт, вперёд — нет.</td>"
      "<td>Сначала катушка: не запутался ли пруток, не зажат ли виток, не перегнута ли трубка. Если всё свободно — засорено сопло: "
      "прочистите или замените.</td></tr>"
      "<tr><td><b>EXTRUDER</b></td><td>Экструдер не может сдвинуть пруток ни назад, ни вперёд.</td>"
      "<td>Откройте рычаг экструдера: проверьте прижим, вычистите стружку из шестерён, осмотрите пруток — нет ли выеденной ямки. "
      "Проверьте мотор и его кабель. Яма на прутке часто появляется из-за засора сопла — проверьте и его.</td></tr>"
      "<tr><td><b>PARTIAL CLOG</b></td><td>Даже на медленной подаче проходит только часть прутка.</td>"
      "<td>Частичный засор сопла, слишком низкая температура или проскальзывают шестерни.</td></tr>"
      "<tr><td><b>CLEAR NOW</b></td><td>На медленной подаче пруток идёт свободно.</td>"
      "<td>Катушку на миг заело — или печать требует больше пластика, чем хотэнд успевает расплавить: снизьте скорость или поднимите температуру.</td></tr></table>")
    A('<div class="note"><b>Чего датчик не может.</b> Запутавшаяся катушка и полностью забитое сопло для него выглядят одинаково: '
      "пруток идёт назад, но не идёт вперёд. Поэтому при «BLOCKED» сначала смотрят на катушку: если она свободна — засорено сопло.</div>")
    A("<p>Полезные команды: <code>FLOW_GUARD_STATUS</code> — состояние и подача в процентах; <code>FLOW_GUARD_TEST</code> — запустить самопроверку вручную "
      "(сопло горячее, печать на паузе или не идёт); <code>SET_FLOW_GUARD ENABLE=0</code> — выключить контроль до перезапуска, <code>ENABLE=1</code> — включить.</p>")

    A('<h2 class="page">10. Если что-то не так</h2>')
    A("<table><tr><th style='width:34%'>Признак</th><th>Причина и решение</th></tr>"
      "<tr><td>«signal changes» не растёт, светодиод модуля не мигает</td><td>Колесо не вращается: слабая или не на месте пружина, подшипник заклинило клеем. "
      "Либо колесо из светлого пластика, который просвечивает.</td></tr>"
      "<tr><td>Светодиод мигает, а «signal changes» не растёт</td><td>Провод OUT не дошёл до PA0, или в гнезде драйвера E1 стоит перемычка DIAG.</td></tr>"
      "<tr><td>Ложные «JAM» при свободном прутке</td><td>Трубка до головы не закреплена на одном из концов; колесо проскальзывает (усильте пружину — возьмите длиннее на 2 мм). "
      "В крайнем случае увеличьте <code>stall_length</code> до 14.</td></tr>"
      "<tr><td>Ложные «LOW FLOW»</td><td>Сделайте калибровку (раздел 7, п. 3). Проверьте, легко ли крутится катушка. "
      "Можно снизить <code>min_flow</code> до 0.5; значение 0 выключает эту проверку, остаётся только «JAM».</td></tr>"
      "<tr><td>Пауза по концу прутка, хотя пруток есть</td><td>Выключатель стоит слишком далеко: вкрутите регулировочный винт на пол-оборота. Проверьте, не лёг ли провод на рычажок.</td></tr>"
      "<tr><td>Klipper не запускается: «Unknown config object 'flow_guard'»</td><td>Файл <code>flow_guard.py</code> не лежит в <code>~/klipper/klippy/extras/</code> или служба не перезапущена.</td></tr>"
      "<tr><td>Нужно временно работать без нового модуля</td><td>Уберите строку <code>[include flow_guard.cfg]</code>. Выключатель конца прутка продолжит работать сам по себе. "
      "В конце <code>flow_guard.cfg</code> есть запасной вариант на штатном <code>[filament_motion_sensor]</code>: он ловит только остановку прутка, без диагноза.</td></tr></table>")
    A('<div class="note grey"><b>Честно о состоянии проекта.</b> Модели проверены расчётом: детали не пересекаются, зазоры выдержаны, всё печатается без поддержек. '
      "Программа проверена на имитации принтера (19 сценариев). На настоящем принтере датчик ещё не собирали и не испытывали — первую печать с ним проведите под присмотром, "
      "пройдя проверки из раздела 7. Самопроверка выдавливает около 12 мм прутка в точке парковки — это нормально.</div>")

    html = ("<!doctype html><html lang='ru'><head><meta charset='utf-8'><title>Датчик прутка v2 — инструкция по сборке</title>"
            f"<style>{CSS}</style></head><body>{''.join(h)}</body></html>")
    open(os.path.join(HERE, "manual_ru.html"), "w", encoding="utf-8").write(html)
    print("manual_ru.html written")


if __name__ == "__main__":
    RENDERS = sys.argv[1]
    POINTS = json.load(open(sys.argv[2]))
    build()
