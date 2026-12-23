#!/usr/bin/env python3
"""One-off: collect the dated sentences from each place's matched Wikipedia article."""
import json, os, re, sys, time, glob, urllib.parse, urllib.request
SH, N = int(sys.argv[1]), int(sys.argv[2])
UA = 'IndiaTravelAtlas/1.0 (https://pyhrishi.github.io/india-travel-atlas/; github.com/pyhrishi)'
API = 'https://en.wikipedia.org/w/api.php'
T = {}
for f in sorted(glob.glob('data/facts/*.json')):
    s = os.path.basename(f)[:-5]
    if s.startswith('_'): continue
    for n, r in json.load(open(f)).items():
        if r.get('w'): T.setdefault(r['w'], []).append(f'{s}:{n}')
titles = sorted(T)[SH::N]
DATE = re.compile(r'\b\d{1,2}(?:st|nd|rd|th)\b[^.]{0,30}centur|\bcentur(?:y|ies)\b|\b1\d{3}\b|\b20[0-2]\d\b|\b\d{3,4}\s?(?:s\b|CE|AD|BCE|BC)|\bBCE?\b', re.I)
VERB = re.compile(r'\b(built|construct|erect|found|establish|commission|consecrat|date[sd]?|dating|carved|excavat|ruled|reign|capital|complet|inaugurat|open|laid|dynasty|king|emperor|patron|renovat|rebuil|restor|destroy|century|period|era|inscription)', re.I)
def get(t):
    q = API + '?' + urllib.parse.urlencode(dict(action='query', format='json', prop='extracts', explaintext='1', redirects='1', titles=t, maxlag='5'))
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(q, headers={'User-Agent': UA}), timeout=40) as r: j = json.load(r)
            if 'error' in j: time.sleep(5 * (i + 1)); continue
            return next(iter(j['query']['pages'].values())).get('extract', '')
        except Exception as e:
            time.sleep(6 * (i + 1))
    return None
out = {}; bad = []
for i, t in enumerate(titles):
    x = get(t); time.sleep(0.15)
    if x is None: bad.append(t); continue
    x = re.split(r'\n==+ (?:References|See also|External links|Notes|Bibliography|Further reading|Gallery|Sources)', x)[0]
    S = []; h = ''
    for para in x.split('\n'):
        m = re.match(r'^=+ (.*?) =+$', para.strip())
        if m: h = m.group(1); continue
        for k, s in enumerate(re.split(r'(?<=[.!?])\s+(?=[A-Z"\'(])', para.strip())):
            if DATE.search(s) and VERB.search(s): S.append([h, re.sub(r'\s+', ' ', s)[:420]])
    out[t] = {'k': T[t], 'n': len(x), 's': S[:26]}
    if i % 100 == 0: print(i, len(titles), flush=True)
print('failed', len(bad), bad[:10])
json.dump(out, open(f'time-{SH}.json', 'w'), ensure_ascii=False)
