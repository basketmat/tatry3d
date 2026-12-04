"""Merge build/descent_mks.json into SITE/routes.json (idempotent).
usage: merge_descents.py SITE_DIR DESCENTS_JSON"""
import json, sys
site, src = sys.argv[1], sys.argv[2]
R = json.load(open(f'{site}/routes.json'))
D = json.load(open(src))['descents']
R['descents'] = [{k: d[k] for k in ('id', 'name', 'pl', 'season', 'grade', 'time', 'desc', 'pts', 'src') if k in d} for d in D]
ids = [d['id'] for d in D]
for r in R['routes']:
    if r['wall'].startswith('Malý Kežmarský'):
        r['descents'] = ids
json.dump(R, open(f'{site}/routes.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('descents', ids, 'linked to', sum('descents' in r for r in R['routes']), 'routes')
