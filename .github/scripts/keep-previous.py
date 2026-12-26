#!/usr/bin/env python3
# 24.11.2026: если в свежем файле не хватает позиций (курсы — по id) или строк стало заметно меньше (больше чем на 10 %),
# возвращаем вчерашнее, чтобы страницы не ломались из-за частичного сбоя источника.
# 27.12.2026: вынесено из update.yml в отдельный файл, чтобы одна и та же проверка шла в обоих заданиях сбора.
import json, os, shutil

for f in sorted(os.listdir('/tmp/old')):
    p, o = 'data/' + f, '/tmp/old/' + f
    if not os.path.exists(p):
        continue
    try:
        new, old = json.load(open(p, encoding='utf-8')), json.load(open(o, encoding='utf-8'))
    except Exception as e:
        print(f, 'не читается, оставлен вчерашний:', e); shutil.copy(o, p); continue
    if not isinstance(new, dict) or not isinstance(old, dict):
        continue
    if isinstance(new.get('items'), list) and isinstance(old.get('items'), list):
        have = {x.get('id') for x in new['items']}
        miss = [x for x in old['items'] if x.get('id') not in have]
        if miss:
            new['items'] += miss
            json.dump(new, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            print(f, 'возвращены вчерашние позиции:', ', '.join(str(x.get('id')) for x in miss))
    elif isinstance(new.get('rows'), list) and isinstance(old.get('rows'), list) and len(new['rows']) < 0.9 * len(old['rows']):
        shutil.copy(o, p)
        print(f, 'строк стало', len(new['rows']), 'вместо', len(old['rows']), '— оставлен вчерашний файл')
