# Видеовизитка Hefest

`Hefest_video_vizitka.mp4` — 44,7 с, 1280×720, 30 fps, H.264 + AAC 192 кбит/с, −16 LUFS.

Порядок: приветствие → Еремей → Андрей → Илья → сценка с мотором → Петя → Паша (второе видео) → финальная карточка HEFEST.

## Обработка
- **Звук:** моно, срез ниже 85 Гц, шумоподавление RNNoise (`arnndn`, модель `std.rnnn` из richardpl/arnndn-models, mix 0.7) + `afftdn`, подъём 3 кГц; громкость каждого фрагмента выровнена (сценка +16 дБ), итог `loudnorm` −16 LUFS, пик −1,4 дБ.
  ```
  highpass=f=85,arnndn=m=std.rnnn:mix=0.7,afftdn=nr=8:nf=-50,equalizer=f=3000:t=q:w=1.2:g=2.5,equalizer=f=250:t=q:w=1:g=-2
  ```
- **Картинка:** лёгкая цветокоррекция (`eq`) и резкость (`unsharp`).
- **Субтитры:** `overlay.ass`, звучащее слово подсвечивается цветом корпуса Hefest; тайминги слов — `words.json` (faster-whisper medium по итоговому звуку).
- **Имена:** справа сверху, шрифт Benzin; субтитры — Montserrat (шрифты в `../tools/fonts`).
- **Финальная карточка:** рендер `../materials/img/printer_front.png`.

Сборка: `python3 build.py` (исходные видео в репозиторий не входят).
