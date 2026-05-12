# ScreenUp

CLI-приложение на Python для извлечения слайдов из видео-лекций (локальные файлы `.mp4`, `.mkv`, `.mov`).

## Возможности

- Извлекает слайды без транскрипции и OCR.
- Всегда сохраняет **первый кадр** как `slide_0001`.
- Учитывает таймкоды и порядок слайдов.
- Сохраняет:
  - изображения слайдов (`jpg` или `png`),
  - `slides.json`,
  - `slides.csv`.
- Устойчив к PiP/интерфейсному шуму через ROI (область анализа).

## Требования

- Python 3.10+
- Windows (основная целевая ОС)

## Установка

```bash
cd ScreenUp
python -m venv .venv
.venv\Scripts\activate
pip install -U pip
pip install -e .
```

## Запуск

```bash
screenup --input "D:\videos\lecture01.mp4" --out "D:\videos\lecture01_out"
```

После выполнения в `D:\videos\lecture01_out` появятся:

- `slides/slide_0001.jpg`, `slide_0002.jpg`, ...
- `slides.json`
- `slides.csv`

## Параметры CLI

- `--input` (обязательно): путь к входному видео
- `--out` (обязательно): выходная директория
- `--format`: `jpg` (по умолчанию) или `png`
- `--sample-fps`: частота выборки кадров (по умолчанию `2.0`)
- `--diff-threshold`: порог смены слайда (по умолчанию `0.18`)
- `--min-interval`: минимальный интервал между слайдами в секундах (по умолчанию `1.5`)
- `--roi`: область анализа `x1,y1,x2,y2` в долях [0..1] (по умолчанию `0.1,0.1,0.9,0.9`)
- `--max-width`: ширина нормализации ROI перед сравнением (по умолчанию `640`)

### Пример тонкой настройки

```bash
screenup \
  --input "D:\videos\lecture01.mkv" \
  --out "D:\videos\lecture01_out" \
  --format png \
  --sample-fps 2.5 \
  --diff-threshold 0.16 \
  --min-interval 1.2 \
  --roi "0.12,0.08,0.88,0.92" \
  --max-width 800
```

## Как подобрать параметры

1. Если пропускаются реальные переключения слайдов:
   - уменьшите `--diff-threshold` (например, `0.18 -> 0.15`),
   - увеличьте `--sample-fps` (например, `2.0 -> 3.0`).
2. Если слишком много ложных срабатываний:
   - увеличьте `--diff-threshold` (например, `0.18 -> 0.22`),
   - увеличьте `--min-interval` (например, `1.5 -> 2.0`).
3. Если мешает лектор в углу/UI:
   - сужайте `--roi`, чтобы исключить шумные зоны.

## Формат `slides.json`

```json
{
  "video_file": "D:/videos/lecture01.mp4",
  "duration_sec": 3521.2,
  "sample_fps": 2.0,
  "diff_threshold": 0.18,
  "min_interval_sec": 1.5,
  "roi": [0.1, 0.1, 0.9, 0.9],
  "slides": [
    {
      "index": 1,
      "timestamp_sec": 0.0,
      "timestamp_hhmmss": "00:00:00.000",
      "image_file": "slides/slide_0001.jpg"
    }
  ]
}
```
