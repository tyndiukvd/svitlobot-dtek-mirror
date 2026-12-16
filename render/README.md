# render/ — картинки графіка («Варіант 1 · мобільний», затверджено 16.12)

HTML-шаблон `card.html` + Playwright (Chromium) → PNG 1080×1350, 4:5 — без бічних полів у Telegram (день без відключень — компактніше, ~1080×1100).
Шрифт Inter (OFL, `fonts/`) лежить у репозиторії: рендер не залежить від шрифтів системи.

- `render.py` — дані з рядка «halves» (48 півгодин: 0 світло, 1 відключення, 2 можливо) → DATA → PNG + автоперевірка `qa/qa.js` (накладання, поля, переповнення).
- `inject.js` — затверджена доводка варіанту B2M (CSS + автопідбір щільності). Не редагувати без нового погодження дизайну.
- `../scripts/render_images.py` — бере `data/history/*.json` (черга 2.1), рендерить поточний графік на кожну дату ≥ вчора і «Зміни» для останніх переходів.
- `../scripts/publish_images.sh` — публікує PNG у гілку **`images`** одним коммітом (force-push), історія не росте.

## Імена файлів (ключ від вмісту)
`k = sha1(halves)[:10]` (hex). Бот рахує так само (`Utilities.computeDigest SHA_1`).
- `g-<YYYY-MM-DD>-<k>.png` — графік
- `c-<YYYY-MM-DD>-<kold>-<knew>.png` — зміни (лише коли змінились відключення «1»)

URL: `https://raw.githubusercontent.com/tyndiukvd/svitlobot-dtek-mirror/images/<ім'я>`.
Новий графік = нове ім'я, тому кеш raw (~5 хв) не віддасть застарілу картинку.

## Перевірка
`node qa/dump_scen.js /tmp/scen.json && python qa/gallery.py /tmp/scen.json /tmp/out` — 22 затверджені сценарії, QA без помилок.
Workflow `render-check` робить те саме на GitHub і кладе PNG у гілку `images-test`.
