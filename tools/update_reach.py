"""Fill data/reach.json (nearest station, airport and big junction) for places that have no entry yet.
Usage: python3 tools/update_reach.py [stations.json]
stations.json is the DataMeet railways file (github.com/datameet/railways). Without it, only stations
already listed in reach.json are considered. Existing entries are never changed."""
import json, math, os, sys, glob
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
R = json.load(open('data/reach.json')); st, ap, P = R['st'], R['ap'], R['p']
def km(a, b, c, d):
    q = math.pi / 180
    return 12742 * math.asin(math.sqrt(math.sin((c-a)*q/2)**2 + math.cos(a*q)*math.cos(c*q)*math.sin((d-b)*q/2)**2))
code = {s[1]: i for i, s in enumerate(st)}
allst = [(s[0], s[1], s[2], s[3]) for s in st]
if len(sys.argv) > 1:
    for f in json.load(open(sys.argv[1]))['features']:
        g, p = f.get('geometry'), f['properties']
        if g and p.get('code') and p['code'] not in code:
            allst.append((p.get('name') or p['code'], p['code'], round(g['coordinates'][1], 4), round(g['coordinates'][0], 4)))
hubs = sorted({e[4] for v in P.values() for e in v.values() if len(e) > 4})
def near(la, lo, L):
    return min(((km(la, lo, x[2], x[3]), i) for i, x in enumerate(L) if abs(x[2]-la) < 12 and abs(x[3]-lo) < 14), default=(9999, 0))
new = 0
for f in sorted(glob.glob('data/places/*.json')):
    slug = os.path.basename(f)[:-5]; D = P.setdefault(slug, {})
    for p in json.load(open(f))['places']:
        if str(p['n']) in D: continue
        la, lo = p['lat'], p['lng']
        d, i = near(la, lo, allst); s = allst[i]
        if s[1] not in code: code[s[1]] = len(st); st.append(list(s))
        a, j = near(la, lo, ap); h, k = min((km(la, lo, st[x][2], st[x][3]), x) for x in hubs)
        D[str(p['n'])] = [code[s[1]], round(d), j, round(a), k, round(h)]; new += 1
json.dump(R, open('data/reach.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('added', new, 'stations', len(st), 'size', os.path.getsize('data/reach.json'))
