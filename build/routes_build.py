"""routes_src.json (hand authored) + osm.json -> routes.json for the viewer.
Approaches: shortest path on the OSM path network from the hut to the point nearest `to`
(through optional `via` points), then a straight leg to `to`.
usage: routes_build.py SITE_DIR SRC_JSON"""
import sys, json, heapq, math
SITE, SRC = sys.argv[1], sys.argv[2]
osm = json.load(open(f'{SITE}/osm.json'))
src = json.load(open(SRC))

key = lambda p: (round(p[0], 1), round(p[1], 1))
G = {}
for p in osm['paths']:
    pts = p['pts']
    pen = 1.0 if p['k'] == 'marked' else 1.15   # prefer marked trails a bit
    for a, b in zip(pts, pts[1:]):
        ka, kb = key(a), key(b)
        d = math.dist(a, b) * pen
        G.setdefault(ka, []).append((kb, d)); G.setdefault(kb, []).append((ka, d))
nodes = list(G)

def nearest(pt, maxd=1e9):
    best = min(nodes, key=lambda n: (n[0] - pt[0])**2 + (n[1] - pt[1])**2)
    return best if math.dist(best, pt) <= maxd else None

def dijkstra(a, b):
    dist, prev, pq = {a: 0}, {}, [(0, a)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == b: break
        if d > dist[u]: continue
        for v, w in G[u]:
            nd = d + w
            if nd < dist.get(v, 1e18):
                dist[v] = nd; prev[v] = u; heapq.heappush(pq, (nd, v))
    if b not in dist: raise SystemExit(f'no path {a}->{b}')
    out = [b]
    while out[-1] != a: out.append(prev[out[-1]])
    return out[::-1]

hut = next(p for p in osm['points'] if p['k'] == 'hut' and 'Zelenom' in p['n'])
out = {'approaches': [], 'routes': src['routes']}
byid = {r['id']: r for r in src['routes']}
for a in src['approaches']:
    if 'pts' in a:
        pts = [byid[p.split(':', 1)[1]]['line'][0] if isinstance(p, str) else p for p in a['pts']]
        out['approaches'].append({k: v for k, v in a.items() if k != 'pts'} | {'pts': pts}); continue
    if isinstance(a['to'], str): a['to'] = byid[a['to'].split(':', 1)[1]]['line'][0]
    cur = nearest((hut['x'], hut['y']))
    pts = [(hut['x'], hut['y'])]
    for w in a.get('via', []) + [a['to']]:
        n = nearest(w, a.get('snap', 120))
        if n is not None:
            pts += dijkstra(cur, n); cur = n
        pts.append(tuple(w))
        if n is None:   # off-network leg: continue routing from nearest node later
            cur = nearest(w)
    # drop consecutive duplicates
    clean = [pts[0]]
    for p in pts[1:]:
        if math.dist(p, clean[-1]) > 0.5: clean.append(p)
    out['approaches'].append({k: v for k, v in a.items() if k not in ('via', 'to', 'snap')} | {'pts': [list(map(lambda v: round(v, 1), p)) for p in clean]})
json.dump(out, open(f'{SITE}/routes.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('approaches', [(a['id'], len(a['pts'])) for a in out['approaches']], 'routes', len(out['routes']))
