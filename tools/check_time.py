"""Check data/time.json (the dates behind "India through time"): every place exists, every range makes sense,
and every dynasty is known and overlaps the date or one of the place's later chapters. Run after editing it."""
import json, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
t = json.load(open('data/time.json'))
dyn = {d[0]: d for d in t['dyn']}
bad = []; n = 0
for s, ps in t['p'].items():
    live = {str(p['n']): p['name'] for p in json.load(open(f'data/places/{s}.json'))['places']}
    for k, (lo, hi, code, ds) in ps.items():
        n += 1; key = f'{s}:{k}'
        if k not in live: bad.append((key, 'no such place')); continue
        if not -12000 <= lo <= hi <= 2100: bad.append((key, live[k], 'range', lo, hi))
        if len(code) != 2 or code[0] not in 'ecdph' or code[1] not in 'bfohp': bad.append((key, live[k], 'code', code))
        later = {x[1] for x in t['l'].get(key, ['', []])[1]}
        for d in filter(None, ds.split(',')):
            if d not in dyn: bad.append((key, live[k], 'unknown dynasty', d))
            elif d not in later and (hi < dyn[d][2] - 60 or lo > dyn[d][3] + 30): bad.append((key, live[k], lo, hi, 'outside', d))
for key in t['l']:
    s, k = key.split(':')
    if k not in t['p'].get(s, {}): bad.append((key, 'has text but no date'))
for m in t['mom']:
    if m[2]:
        s, k = m[2].split(':')
        if not any(str(p['n']) == k for p in json.load(open(f'data/places/{s}.json'))['places']): bad.append((m[2], 'moment points to a missing place'))
for b in bad: print(*b)
print(n, 'dated places,', len(t['dyn']), 'dynasties,', len(t['mom']), 'moments,', len(bad), 'problems')
raise SystemExit(bool(bad))
