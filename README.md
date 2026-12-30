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

## Сбой DTEK (Incapsula) и запасной источник (с 30.12.2026)
Если забор с DTEK не удался, а последний успех старше 60 минут, `scripts/fallback_odu.py` кладёт график из
[outage-data-ua](https://github.com/uapowerguardkit/outage-data-ua) в `data/history/` (только историю, `data/odesa.json` не трогает),
и картинки строятся как обычно. Источник берётся, только если по `STATUS.md` у него парсинг Одесы не старше 60 минут.
Письмо «Run failed» уходит один раз через 60–72 минуты простоя и повторно каждые 6 часов (окно 12 минут); короткие сбои писем не шлют.
Тесты: `python -m unittest tests/test_fallback_odu.py`.
