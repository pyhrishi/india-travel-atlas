"""Fill photo gaps for places whose Wikipedia article is not verified (run after photos_verified.py).

Two strict routes, tried in order:
  1. Wikidata: an item found by the place's own name whose coordinates (P625) lie close to our pin
     and that has a main image (P18).
  2. Commons geosearch: a photo taken within 1 km of our pin whose file name carries every distinctive
     word of the place's name, and does not name another kind of place (see fits).
Every file is confirmed on Commons (raster image, free licence, minimum size) before it is published.
Results are cached in .github/photos-fallback-state.json so weekly runs only re-check old misses."""
import ast, glob, hashlib, html, json, math, os, re, time, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'data', 'photos.json'); CRED = os.path.join(ROOT, 'data', 'photo-credits.json')
STATE = os.path.join(ROOT, '.github', 'photos-fallback-state.json')
UA = 'IndiaTravelAtlas/1.0 (https://pyhrishi.github.io/india-travel-atlas/; github.com/pyhrishi)'
RETRY_DAYS = 30
BUDGET = float(os.environ.get('PHOTO_FALLBACK_MINUTES', '120')) * 60
T0 = time.time()

ph = json.load(open(OUT)); base = ph['base']
cred = json.load(open(CRED)) if os.path.exists(CRED) else {}
state = json.load(open(STATE)) if os.path.exists(STATE) else {}

# Reuse the hand-audited exclusions from the verified-photo script.
src = open(os.path.join(ROOT, '.github', 'scripts', 'photos_verified.py')).read()
m = re.search(r'MANUAL_PHOTO_EXCLUSIONS\s*=\s*(\{.*?\n\})', src, re.S)
EXCL = ast.literal_eval(m.group(1)) if m else {}

BAD_FILE = re.compile(r'constituenc|\.svg|\.pdf|\.tif|\.webm|\.ogv|\.gif|\bmap\b|_map|map_|locator|location|flag|logo|emblem|seal|coat_of_arms|diagram|plan_of|bust|portrait|signboard|sign_board|board|stamp|poster|ticket', re.I)
GENERIC = set('''temple temples fort forts beach beaches lake lakes falls fall waterfall waterfalls national park parks hill hills sanctuary
wildlife river rivers valley museum palace church mosque dargah cave caves point view viewpoint garden gardens dam island islands the of and
sri shri shree at near trek peak pass market street food trail village town city old new great big little small north south east west upper
lower ghat ghats bay sea mandir masjid gurudwara gurdwara gompa monastery math mutt stupa tomb memorial bridge railway station road highway
lighthouse square chowk bazaar dhaba cafe hotel house haveli mahal tiger reserve forest sunset sunrise hot spring springs water festival
circuit drive journey walk centre center complex area region district state india indian heritage site ruins kund kunda tal taal sagar
sarovar pond tank'''.split())

def get(url, params, tries=4):
    req = urllib.request.Request(url + '?' + urllib.parse.urlencode(params), headers={'User-Agent': UA})
    for a in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                d = json.load(r)
            if isinstance(d, dict) and d.get('error'):
                if d['error'].get('code') == 'maxlag':
                    time.sleep(5); continue
                return {}
            return d
        except Exception:
            time.sleep(2 * (a + 1))
    return {}

def km(a, b, c, d):
    r = math.pi / 180
    x = (d - b) * r * math.cos((a + c) * r / 2); y = (c - a) * r
    return 6371 * math.hypot(x, y)

def norm(s):
    return re.sub(r'[^a-z0-9 ]+', ' ', s.lower().replace('_', ' '))

def tokens(name):
    name = re.sub(r'\(.*?\)', ' ', name)
    return [t for t in norm(name).split() if len(t) >= 4 and t not in GENERIC]

# words for the same kind of place; a photo that names another kind ("... temple" for a waterfall) is not of ours
KINDS = [set(x.split()) for x in ('temple temples mandir kovil koil devasthanam math mutt', 'fort forts fortress qila kila durg garh', 'beach beaches',
    'lake lakes sarovar tal taal talab jheel tank pond kund kunda reservoir sagar', 'fall falls waterfall waterfalls jharna', 'museum museums gallery',
    'palace mahal haveli wada', 'church cathedral basilica chapel', 'mosque masjid', 'dargah tomb mausoleum maqbara shrine', 'gurudwara gurdwara', 'cave caves',
    'dam barrage weir', 'garden gardens bagh', 'park sanctuary reserve wildlife safari zoo', 'stupa monastery gompa vihara', 'bridge', 'railway train locomotive',
    'market bazaar bazar chowk', 'peak pass trek hill hills', 'island islands', 'school college university office hospital hostel bank constituency constituencies assembly vendor engineer station')]
def fits(name, title):
    """Is this file name about this very place? A shared town name alone is not enough."""
    tk = tokens(name)
    if not tk: return False
    words = norm(re.sub(r'\.[a-z]+$', '', title, flags=re.I)).split(); joined = ''.join(words)
    if not all(t in joined or any(len(w) >= 5 and t.startswith(w) for w in words) for t in tk): return False
    mine = set(norm(re.sub(r'\(.*?\)', ' ', name)).split()); have = set(words)
    ours = [k for k in KINDS if k & mine]; theirs = [k for k in KINDS if k & have]
    return not theirs or any(k in ours for k in theirs)

def thumb(fname):
    fname = fname.replace(' ', '_')
    h = hashlib.md5(fname.encode('utf-8')).hexdigest()
    q = urllib.parse.quote(fname)
    return f'{h[0]}/{h[:2]}/{q}/1600px-{q}'

def clean(v):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', v or ''))).strip()[:160]

def commons_ok(fname):
    d = get('https://commons.wikimedia.org/w/api.php', {'action': 'query', 'format': 'json', 'maxlag': '5', 'prop': 'imageinfo',
        'iiprop': 'extmetadata|mime|size', 'iiextmetadatafilter': 'Artist|LicenseShortName|LicenseUrl', 'titles': 'File:' + fname})
    for page in ((d.get('query') or {}).get('pages') or {}).values():
        info = (page.get('imageinfo') or [{}])[0]; ext = info.get('extmetadata') or {}
        mime = info.get('mime', ''); w, h = info.get('width', 0), info.get('height', 0)
        lic = clean((ext.get('LicenseShortName') or {}).get('value', ''))
        if mime in ('image/jpeg', 'image/png', 'image/webp') and w >= 640 and h >= 400 and lic:
            return {'a': clean((ext.get('Artist') or {}).get('value', '')), 'l': lic, 'lu': clean((ext.get('LicenseUrl') or {}).get('value', ''))}
    return None

def via_wikidata(p):
    big = re.search(r'park|sanctuary|reserve|trek|valley|lake|wetland|beach|island|peak|pass|forest|hills|drive|railway|circuit', (p['category'] + ' ' + p['name']).lower())
    limit = 15 if big else 5
    seen = []
    for q in dict.fromkeys([p['name'], re.sub(r'\s*\(.*?\)', '', p['name']).strip()]):
        r = get('https://www.wikidata.org/w/api.php', {'action': 'wbsearchentities', 'search': q, 'language': 'en', 'limit': 6, 'format': 'json'})
        seen += [x['id'] for x in r.get('search', []) if x['id'] not in seen]
    if not seen: return None
    r = get('https://www.wikidata.org/w/api.php', {'action': 'wbgetentities', 'ids': '|'.join(seen[:12]), 'props': 'claims', 'format': 'json'})
    best = None
    for qid, e in (r.get('entities') or {}).items():
        c = e.get('claims') or {}
        try:
            v = c['P625'][0]['mainsnak']['datavalue']['value']; img = c['P18'][0]['mainsnak']['datavalue']['value']
        except (KeyError, IndexError, TypeError):
            continue
        dist = km(p['lat'], p['lng'], v['latitude'], v['longitude'])
        if dist <= limit and not BAD_FILE.search(img) and (best is None or dist < best[0]):
            best = (dist, img, qid)
    return best and (best[1], 'wikidata:' + best[2])

def via_geosearch(p):
    if not tokens(p['name']): return None
    r = get('https://commons.wikimedia.org/w/api.php', {'action': 'query', 'list': 'geosearch', 'gscoord': f"{p['lat']}|{p['lng']}",
        'gsradius': 1000, 'gsnamespace': 6, 'gslimit': 100, 'format': 'json'})
    for g in sorted((r.get('query') or {}).get('geosearch', []), key=lambda x: x.get('dist', 9e9)):
        title = g['title'].removeprefix('File:')
        if BAD_FILE.search(title): continue
        if fits(p['name'], title):
            return title, 'geo'
    return None

places = []
for pf in sorted(glob.glob(os.path.join(ROOT, 'data', 'places', '*.json'))):
    slug = os.path.basename(pf)[:-5]
    for p in json.load(open(pf))['places']:
        places.append((f"{slug}:{p['n']}", p))

P = dict(ph.get('p', {})); miss = set(ph.get('miss', []))
now = int(time.time()); added = cached = tried = 0
for k, p in places:
    if k in P or k in EXCL: continue
    s = state.get(k)
    # nothing was found, but the pin has moved since: worth another look
    if s and not s.get('f') and s.get('at') and km(s['at'][0], s['at'][1], p['lat'], p['lng']) > 1: s = None
    if s and s.get('f'):
        P[k] = thumb(s['f']); cred[k] = {'f': s['f'].replace(' ', '_'), 'w': s.get('src', ''), **s.get('m', {})}; cached += 1; continue
    if s and now - s.get('t', 0) < RETRY_DAYS * 86400: continue
    if time.time() - T0 > BUDGET: break
    tried += 1
    hit = None
    for route in (via_wikidata, via_geosearch):
        try:
            res = route(p)
        except Exception as e:
            print('lookup error', k, e); res = None
        if res:
            meta = commons_ok(res[0])
            if meta:
                hit = (res[0], res[1], meta); break
        time.sleep(0.1)
    if hit:
        f, srcname, meta = hit
        P[k] = thumb(f); cred[k] = {'f': f.replace(' ', '_'), 'w': srcname, **meta}
        state[k] = {'f': f, 'src': srcname, 'm': meta, 't': now, 'at': [p['lat'], p['lng']]}; added += 1
    else:
        state[k] = {'f': None, 't': now, 'at': [p['lat'], p['lng']]}
    if tried % 100 == 0: print(f'{tried} looked up, {added} found', flush=True)

ph['p'] = dict(sorted(P.items()))
ph['miss'] = sorted({k for k, _ in places} - set(P))
ph['updated'] = int(time.time())
json.dump(ph, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(dict(sorted(cred.items())), open(CRED, 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(dict(sorted(state.items())), open(STATE, 'w'), ensure_ascii=False, separators=(',', ':'))
print(f'fallback photos: {added} new, {cached} from cache, {tried} looked up; {len(P)} of {len(places)} places now have a photo')
