#!/usr/bin/env python3
"""Reject incomplete or stale market snapshots before GitHub Pages publication."""
import datetime as dt
import json
import math
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trading_calendar as tc  # 01.01.2027: возраст с учётом праздников и выходных торгов

MSK = dt.timezone(dt.timedelta(hours=3))

def moscow_today() -> dt.date:
    """Files are stamped with Moscow dates, so compare against Moscow today."""
    return dt.datetime.now(MSK).date()

def business_days_old(value: str, allow_future: bool = False) -> int:
    stamp = dt.date.fromisoformat(value[:10])
    today = moscow_today()
    if stamp > today:
        if allow_future and (stamp - today).days <= 2:
            return 0
        raise ValueError(f"source date is in the future: {stamp}")
    count = 0
    day = stamp + dt.timedelta(days=1)
    while day <= today:
        if day.weekday() < 5:
            count += 1
        day += dt.timedelta(days=1)
    return count

def load(path: Path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)

def validate(kind: str, new: dict, old: dict | None):
    now = moscow_today()
    updated = dt.date.fromisoformat(str(new.get("updated", ""))[:10])
    if updated > now or (now - updated).days > 1:
        raise ValueError(f"updated date is not current: {updated}")
    if kind == "fx":
        items = new.get("items")
        if not isinstance(items, list) or len(items) < 10:
            raise ValueError("too few FX items")
        by_id = {x.get("id"): x for x in items if isinstance(x, dict)}
        if old:
            old_ids = {x.get("id") for x in old.get("items", []) if isinstance(x, dict)}
            matched = old_ids & set(by_id)
            if old_ids and len(matched) < math.ceil(len(old_ids) * .9):
                missing = sorted(old_ids - set(by_id))
                raise ValueError("FX composition shrank below 90%; missing: " + ", ".join(missing))
        bad = [x.get("id", "?") for x in items
               if not isinstance(x, dict) or not isinstance(x.get("price"), (int, float))
               or not math.isfinite(x["price"]) or x["price"] <= 0
               or not isinstance(x.get("date"), str)]
        if bad:
            raise ValueError("invalid FX price/date: " + ", ".join(map(str, bad[:10])))
        required = ("USD", "EUR", "CNY", "CNYRUB_TOM", "GLDRUB_TOM", "SLVRUB_TOM", "MOEXBTC", "MOEXETH")
        for sid in required:
            if sid not in by_id:
                raise ValueError(f"required market quote is missing: {sid}")
        for sid, item in by_id.items():
            if sid in tc.MARKET_REF:
                business_days_old(item["date"])  # дата из будущего — ошибка, как раньше
                age = tc.market_age(item["date"], *tc.MARKET_REF[sid])
            else:
                business_days_old(item["date"], allow_future=True)
                age = tc.cbr_age(item["date"])
            if age > 3:
                raise ValueError(f"{sid} quote is {age} business days old ({item['date']})")
    else:
        rows = new.get("rows")
        if not isinstance(rows, list) or len(rows) < 10:
            raise ValueError("too few index rows")
        by_id = {x[0]: x for x in rows if isinstance(x, list) and x}
        for sid in ("IMOEX", "RTSI", "RGBI"):
            if sid not in by_id:
                raise ValueError(f"required index is missing: {sid}")
        if old:
            old_ids = {x[0] for x in old.get("rows", []) if isinstance(x, list) and x}
            matched = old_ids & set(by_id)
            if old_ids and len(matched) < math.ceil(len(old_ids) * .9):
                missing = sorted(old_ids - set(by_id))
                raise ValueError("index composition overlap is below 90%; missing: " + ", ".join(missing))
        for sid, row in by_id.items():
            if len(row) < 6 or not isinstance(row[5], (int, float)) or not math.isfinite(row[5]) or row[5] <= 0:
                raise ValueError(f"invalid index value: {sid}")
        source_date = new.get("sourceDate")
        source_dates = new.get("sourceDates")
        if not isinstance(source_date, str) or not source_date:
            raise ValueError("source trade date is missing")
        if not isinstance(source_dates, dict):
            raise ValueError("per-index source trade dates are missing")
        for sid in ("IMOEX", "RTSI", "RGBI"):
            date_value = source_dates.get(sid)
            if not isinstance(date_value, str) or not date_value:
                raise ValueError(f"source trade date is missing for required index: {sid}")
            business_days_old(date_value)  # дата из будущего — ошибка, как раньше
            age = tc.market_age(date_value, *tc.INDEX_REF)
            if age > 1:
                raise ValueError(f"required index {sid} quote is {age} trading sessions old ({date_value})")
        # 15.12.2026: secondary indices (e.g. MREDC) can go days without a new value; that must not
        # block the whole file. Only IMOEX, RTSI and RGBI are strict (checked above).
        for sid, date_value in source_dates.items():
            age = tc.market_age(date_value, *tc.INDEX_REF)
            if age > 3:
                print(f"::warning::index {sid} quote is {age} business days old ({date_value}); kept, not blocking")

def main():
    if len(sys.argv) != 4 or sys.argv[1] not in ("fx", "indices"):
        raise SystemExit("usage: validate_market.py fx|indices CANDIDATE BASELINE")
    kind, candidate, baseline = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    try:
        new = load(candidate)
        old = load(baseline) if baseline.exists() else None
        validate(kind, new, old)
        print(f"{kind}: schema, composition and freshness checks passed (updated {new.get('updated')})")
    except Exception as exc:
        if baseline.exists():
            shutil.copy2(baseline, candidate)
            print(f"{kind}: rejected; previous published file restored: {exc}")
        else:
            print(f"{kind}: rejected and no previous file exists: {exc}")
        raise SystemExit(1)

if __name__ == "__main__":
    main()
