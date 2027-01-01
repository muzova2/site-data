#!/usr/bin/env python3
# 27.12.2026: тревога по делу. Раньше запуск считался упавшим, если не удалась хоть одна попытка,
# хотя за вечер их 4–6 и Мосбиржа часто не отвечает серверам GitHub. Теперь сбой — только если
# опубликованный файл не обновлялся больше одного рабочего дня (инфляция и макро — больше трёх,
# их источники ЦБ обновляет реже). Тот же порог, что «ок» в proverka.py навыка.
# fx и indices собирает market-data.yml каждые 30 мин; здесь — страховка на случай, если он встал целиком (его письма «[Котировки]» в Gmail уходят под ярлык).
# 01.01.2027: праздники и выходные торги учитываются. Для данных биржи возраст = меньшее из
# «дней пн–пт» и «торговых сессий Мосбиржи после даты» (collector/trading_calendar.py): в праздник без
# торгов тревоги нет, при торгах без обновления — есть. Если биржа не ответила — прежнее правило пн–пт.
import datetime as dt, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'collector'))
try:
    import trading_calendar as tc
except Exception as e:  # модуль не нашёлся — работаем по-старому
    print('::warning::trading_calendar не загружен: %s' % e); tc = None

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
    if tc and k not in SLOW and up and age < 99:
        age = tc.market_age(up, *tc.INDEX_REF)
    limit = SLOW.get(k, 1)
    ok = age <= limit
    lines.append('| %s | %s | %s |' % (k, up, 'ок' if ok else 'УСТАРЕЛ (дней/сессий: %s)' % age))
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
