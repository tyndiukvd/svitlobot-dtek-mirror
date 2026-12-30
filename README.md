# svitlobot-dtek-mirror

Зеркало графиков відключень світла для Одеси з сайту ДТЕК ОЕМ ([dtek-oem.com.ua/ua/shutdowns](https://www.dtek-oem.com.ua/ua/shutdowns)).
GitHub Actions раз на ~10 хвилин відкриває сторінку в Chromium (Playwright), бере `DisconSchedule.fact` і кладе в [`data/odesa.json`](data/odesa.json). Коміт робиться лише якщо графік змінився.

## Формат `data/odesa.json`
```
{ schemaVersion, source, fetchedAt, lastSuccessAt, lastUpdateStatus: "ok"|"error", lastError,
  sourceUpdate, contentHash, intervals, fact }
```
`intervals["YYYY-MM-DD"]["GPV2.1"]` = `[{start:"06:30", end:"11:00", possible:false, minutes:270}]` — готові інтервали з точністю 30 хв (`possible:true` для `mfirst`/`msecond`).

**Історія:** `data/history/YYYY-MM-DD.json` — усі версії графіка на цю дату (`revisions[]` з `seenAt`, `sourceUpdate`, `groups`), щоб бачити «що змінилось». Зберігається 60 днів.
`fact.data[<epoch дня 00:00 Київ>]["GPV2.1"]["1".."24"]` = `yes` (світло є) · `no` (нема) · `first`/`second` (нема перші/другі 30 хв) · `mfirst`/`msecond` (можливе відключення).
При помилці лишається останній `fact`, змінюються тільки `lastUpdateStatus`, `lastError`, `fetchedAt`.

## Читати
`https://raw.githubusercontent.com/tyndiukvd/svitlobot-dtek-mirror/main/data/odesa.json`

## Нотатки
- `render/` — заготовка під майбутні картинки.
- При збої в Actions зберігається артефакт `debug` (html+png).
- Розклад GitHub може запізнюватись; після 60 днів без активності GitHub вимикає cron, тому раз на ~30 днів робиться heartbeat-коміт.
- Репозиторій має бути публічним (безлімітні хвилини Actions).
- Дані належать ДТЕК; код — MIT.

## Сбой DTEK (Incapsula) и картинки «на вимогу» (с 30.12.2026)
- **Редкий опрос и письмо о сбое:** `scripts/outage_state.py` хранит в ветке `heartbeat` (`attempt.json`) время последней попытки. Пока последний успех старше 60 мин, запуски (cron и будильник бота) пропускаются, DTEK опрашивается раз в ~час; первый успех возвращает 10 минут. Письмо «Run failed» уходит при простое от 60 мин один раз и повторяется каждые 6 часов. Тесты: `python -m unittest tests/test_outage_state.py`.
- **Картинка при любом источнике бота:** когда бот перешёл на запасной источник, он сам просит нарисовать ровно те данные, что прочитал: `render-on-demand.yml` (`workflow_dispatch`: `date`, `new`, `old`, `upd`, все проверяются).
  Рисует `scripts/render_on_demand.py` (имя файла = ключ от содержимого, как всегда) и дописывает PNG в ветку `images`, не удаляя чужих.
  `render_images.py` теперь удаляет только картинки за даты раньше вчера, чтобы не стереть картинки «на вимогу».
- Тесты: `python -m unittest tests/test_render_on_demand.py`.

## Объявления DTEK (с 30.12.2026)
`fetch.py` дополнительно читает блок `.m-attention__text` страницы и пишет в `data/odesa.json` поле `attention` (`texts`, `emergency`; правила в `scripts/attention.py`).
Проверено только на примерах страниц (DTEK сейчас блокирует раннер); пока признак не подтверждён на живом сайте, бот по нему постов не шлёт (экстренные в боте выключены с 30.12).
30.12.2026 на живом сайте плашка об экстренных была только на главной (`/ua`), а на `/ua/shutdowns` висели «технічні роботи». Поэтому читаются ещё главная и `/ua/news`, поле `siteNotice`: `home` (`texts`, `emergency`) и `news` (новости с `kind` `start`/`end`); `null` = прочитать не удалось, это не «экстренных нет».
Изменение объявления тоже даёт коммит данных. Тесты: `python -m unittest discover -s tests`.
