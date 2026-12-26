#!/usr/bin/env python3
# 27.12.2026: тревога по делу. Раньше запуск считался упавшим, если не удалась хоть одна попытка,
# хотя за вечер их 4–6 и Мосбиржа часто не отвечает серверам GitHub. Теперь сбой — только если
# опубликованный файл не обновлялся больше одного рабочего дня (инфляция и макро — больше трёх,
# их источники ЦБ обновляет реже). Тот же порог, что «ок» в proverka.py навыка.
# fx и indices собирает market-data.yml каждые 30 мин; здесь — страховка на случай, если он встал целиком (его письма «[Котировки]» в Gmail уходят под ярлык).
# Праздники биржи не учитываются: в первый рабочий день после длинных праздников возможна ложная тревога.
import datetime as dt, json, os, sys

FILES = ['fx', 'indices', 'curve', 'bonds', 'coupons', 'dividends', 'shares', 'funds', 'futures', 'options', 'dohod', 'cpi', 'macro']
SLOW = {'cpi': 3, 'macro': 3}
today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=3)).date()


def bdays_old(s):
    d, n = dt.date.fromisoformat(s[:10]), 0
    while d < today:
        d += dt.timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return n


stale, lines = [], []
for k in FILES:
    try:
        up = str(json.load(open('data/%s.json' % k, encoding='utf-8')).get('updated') or '')
        age = bdays_old(up) if up else 99
    except Exception as e:
        up, age = 'не читается: %s' % e, 99
    limit = SLOW.get(k, 1)
    ok = age <= limit
    lines.append('| %s | %s | %s |' % (k, up, 'ок' if ok else 'УСТАРЕЛ (рабочих дней: %s)' % age))
    if not ok:
        stale.append('%s (обновлён %s)' % (k, up or 'никогда'))

summary = ['## Свежесть данных на сайте (%s по Москве)' % today, '| Файл | updated | Итог |', '|---|---|---|'] + lines
if os.environ.get('GITHUB_STEP_SUMMARY'):
    open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8').write('\n'.join(summary) + '\n')
print('\n'.join(summary))
if os.environ.get('GITHUB_OUTPUT'):
    open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8').write('stale=%s\n' % '; '.join(stale))
if stale:
    print('::error::Устарели файлы сайта: ' + '; '.join(stale))
    sys.exit(1)
