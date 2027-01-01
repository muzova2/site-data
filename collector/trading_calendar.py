#!/usr/bin/env python3
"""01.01.2027: возраст котировки с учётом праздников и выходных торгов.

Раньше возраст считали в днях понедельник–пятница. В праздники (31.12, январские каникулы) это давало
ложную тревогу: «IMOEX 2 рабочих дня», хотя торгов просто не было. А Мосбиржа торгует и в некоторые
выходные (декабрь 2026) и в часть праздников (январь 2026: 5, 6, 8, 9).

Теперь возраст = МЕНЬШЕЕ из двух чисел:
  • дни пн–пт после даты котировки (как раньше);
  • реальные торговые сессии биржи после этой даты (по дневным свечам ISS).
Если после нашей даты у биржи новых сессий нет — данные актуальны, сколько бы дней ни прошло.
Если сессии были, а котировка старая — возраст растёт, и проверка бракует файл, как раньше.
Если биржа не ответила на вопрос о сессиях — остаётся прежнее правило (пн–пт), то есть не мягче, чем было.
"""
import datetime as dt
import json
import urllib.request

ISS = "https://iss.moex.com/iss"
MSK = dt.timezone(dt.timedelta(hours=3))
_cache = {}


def moscow_today() -> dt.date:
    return dt.datetime.now(MSK).date()


def weekdays_after(stamp: dt.date, today: dt.date | None = None) -> int:
    today = today or moscow_today()
    n, d = 0, stamp + dt.timedelta(days=1)
    while d <= today:
        if d.weekday() < 5:
            n += 1
        d += dt.timedelta(days=1)
    return n


def _get(url, timeout=25):
    last = None
    for _ in range(2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # сеть, сертификат, таймаут
            last = e
    raise last


def session_dates(engine: str, market: str, sec: str, days: int = 45):
    """Даты дневных свечей инструмента за последние `days` дней или None, если биржа не ответила."""
    key = (engine, market, sec)
    if key in _cache:
        return _cache[key]
    frm = (moscow_today() - dt.timedelta(days=days)).isoformat()
    try:
        j = json.loads(_get(f"{ISS}/engines/{engine}/markets/{market}/securities/{sec}/candles.json"
                            f"?iss.meta=off&interval=24&from={frm}&candles.columns=begin"))
        out = sorted({str(r[0])[:10] for r in j["candles"]["data"] if r and r[0]})
        _cache[key] = out or None
    except Exception as e:
        print(f"::warning::календарь торгов {sec} недоступен ({e}); возраст считаю по пн–пт")
        _cache[key] = None
    return _cache[key]


def market_age(value: str, engine: str, market: str, sec: str) -> int:
    """Возраст котировки биржи: min(дни пн–пт, сессии биржи после даты)."""
    stamp = dt.date.fromisoformat(value[:10])
    wd = weekdays_after(stamp)
    days = session_dates(engine, market, sec)
    if not days:
        return wd
    sessions = sum(1 for d in days if d > stamp.isoformat())
    return min(wd, sessions)


def cbr_latest():
    """Дата последнего курса, который опубликовал Банк России, или None."""
    if "cbr" in _cache:
        return _cache["cbr"]
    try:
        raw = _get("https://www.cbr.ru/scripts/XML_daily.asp").decode("cp1251", "ignore")
        i = raw.index('Date="') + 6
        d, m, y = raw[i:i + 10].split(".")
        _cache["cbr"] = dt.date(int(y), int(m), int(d))
    except Exception as e:
        print(f"::warning::дата последнего курса ЦБ недоступна ({e}); возраст считаю по пн–пт")
        _cache["cbr"] = None
    return _cache["cbr"]


def cbr_age(value: str) -> int:
    """Возраст курса ЦБ: 0, если это последний опубликованный курс; иначе дни пн–пт."""
    stamp = dt.date.fromisoformat(value[:10])
    latest = cbr_latest()
    if latest and stamp >= latest:
        return 0
    if stamp > moscow_today():
        return 0
    return weekdays_after(stamp)


# Какой инструмент биржи задаёт календарь для котировки
MARKET_REF = {
    "CNYRUB_TOM": ("currency", "selt", "CNYRUB_TOM"),
    "GLDRUB_TOM": ("currency", "selt", "GLDRUB_TOM"),
    "SLVRUB_TOM": ("currency", "selt", "SLVRUB_TOM"),
    "MOEXBTC": ("stock", "index", "MOEXBTC"),
    "MOEXETH": ("stock", "index", "MOEXETH"),
}
INDEX_REF = ("stock", "index", "IMOEX")
