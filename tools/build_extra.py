"""Small lookup the newer tools use: heights of peaks, passes and forts (for "What am I looking at?") and which waterfalls
run all year, go nearly dry in winter or sit below a dam (for "Is the waterfall flowing?"). Run after adding places. Writes data/extra.json."""
import json, glob, os, re
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
el, fall = {}, {}
for f in sorted(glob.glob('data/places/*.json')):
    s = os.path.basename(f)[:-5]
    facts = json.load(open('data/facts/' + s + '.json')) if os.path.exists('data/facts/' + s + '.json') else {}
    for p in json.load(open(f))['places']:
        k = f"{s}:{p['n']}"
        h = facts.get(str(p['n']), {}).get('el') or (p.get('trek') or {}).get('el') or (p.get('sky') or {}).get('el')
        if h and 150 < h < 8600 and (p['g'] in ('hills', 'heritage') or p.get('trek')): el[k] = round(h)
        w = p.get('fall')
        if w:
            o = {}
            if re.search('year', w.get('flow', ''), re.I): o['y'] = 1
            if re.search('dry in winter', w.get('flow', ''), re.I): o['n'] = 1
            if re.search(r'\bdam\b|power house|powerhouse|hydro', w.get('note', '') + w.get('warn', ''), re.I): o['d'] = 1
            if o: fall[k] = o
json.dump({'el': el, 'fall': fall}, open('data/extra.json', 'w'), separators=(',', ':'))
print(len(el), 'heights,', len(fall), 'waterfall notes')
