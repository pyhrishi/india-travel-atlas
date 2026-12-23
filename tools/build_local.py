"""Make data/local.json: place and district names in the local script and in Hindi, from Wikidata,
for the "Show the driver" card. Run after "Verify places" has matched new places (it needs `q` in data/facts).
Shape: state -> {"l": language, "d": {district: [local, Hindi]}, "p": {n: [local, Hindi, 1 if the name is of a wider area]}}.
DROP and HDROP hold names checked by hand and found wrong. Needs the internet, about two minutes."""
import json,re,glob,os,sys,time,collections,urllib.request,urllib.parse
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','')
def sparql(s):
    for i in range(6):
        try:
            rq=urllib.request.Request('https://query.wikidata.org/sparql',data=urllib.parse.urlencode({'query':s,'format':'json'}).encode(),headers={'User-Agent':'ita-atlas/1.0 (personal travel atlas; github.com/pyhrishi/india-travel-atlas)','Accept':'application/sparql-results+json'})
            return json.load(urllib.request.urlopen(rq,timeout=90))['results']['bindings']
        except Exception as e:
            print('retry',e,file=sys.stderr);time.sleep(5*(i+1))
    raise SystemExit('Wikidata did not answer, nothing changed')
Q={}
for f in sorted(glob.glob(R+'data/facts/*.json')):
    s=f.split('/')[-1][:-5]
    if s.startswith('_'):continue
    for n,v in json.load(open(f)).items():
        if v.get('q'):Q[s+':'+n]=(v['q'],v.get('w'))
print(len(Q))
items=sorted({x[0] for x in Q.values()})
langs='"hi","te","ta","ml","kn","mr","gu","or","bn","as","pa","gom","ne","mni","ur","en"'
L={}
for i in range(0,len(items),250):
    b=sparql('SELECT ?i ?l WHERE { VALUES ?i {%s} ?i rdfs:label ?l. FILTER(LANG(?l) IN (%s)) }'%(' '.join('wd:'+x for x in items[i:i+250]),langs))
    for r in b:L.setdefault(r['i']['value'].rsplit('/',1)[1],{})[r['l']['xml:lang']]=r['l']['value']
    time.sleep(1)
b=sparql('SELECT DISTINCT ?i ?l ?st WHERE { ?i wdt:P31/wdt:P279* wd:Q1149652. OPTIONAL{?i wdt:P131 ?s. ?s rdfs:label ?st. FILTER(LANG(?st)="en")} ?i rdfs:label ?l. FILTER(LANG(?l) IN (%s)) }'%langs)
D={}
for r in b:
    d=D.setdefault(r['i']['value'].rsplit('/',1)[1],{'st':set(),'l':{}});d['l'][r['l']['xml:lang']]=r['l']['value']
    if 'st' in r:d['st'].add(r['st']['value'])
for d in D.values():d['st']=sorted(d['st'])
print('districts',len(D))

LANG={'andhra-pradesh':'te','telangana':'te','tamil-nadu':'ta','puducherry':'ta','kerala':'ml','lakshadweep':'ml','karnataka':'kn','maharashtra':'mr','gujarat':'gu','dadra-and-nagar-haveli-and-daman-and-diu':'gu','odisha':'or','west-bengal':'bn','tripura':'bn','assam':'as','punjab':'pa','sikkim':'ne','jammu-and-kashmir':'ur','ladakh':'ur'}
SC={'hi':'\u0900-\u097f','mr':'\u0900-\u097f','ne':'\u0900-\u097f','te':'\u0c00-\u0c7f','ta':'\u0b80-\u0bff','ml':'\u0d00-\u0d7f','kn':'\u0c80-\u0cff','gu':'\u0a80-\u0aff','or':'\u0b00-\u0b7f','bn':'\u0980-\u09ff','as':'\u0980-\u09ff','pa':'\u0a00-\u0a7f','ur':'\u0600-\u06ff'}
def cl(s,l):
    if not s:return ''
    s=re.sub(r'\s*[\(（].*?[\)）]\s*',' ',s);s=re.split(r'\s*[,،]\s*',s)[0].strip()
    n=len(re.findall('['+SC[l]+']',s))
    return s if n>=2 and not re.search('[A-Za-z]{2,}',s) and n>=.7*len(re.sub(r'[\s\-–.\u200c\u200d\d]','',s)) else ''
ALIAS={'Chhatrapati Sambhajinagar':'Aurangabad','Vijayapura':'Bijapur','Kalaburagi':'Gulbarga','Shivamogga':'Shimoga','Chikkamagaluru':'Chikmagalur','Chikkaballapur':'Chikballapur','Bengaluru South':'Ramanagara','Tumakuru':'Tumkur','Balodabazar-Bhatapara':'Baloda Bazar','Sri Potti Sriramulu Nellore':'Nellore','YSR Kadapa':'Kadapa','Ananthapuramu':'Anantapur','SAS Nagar':'Mohali','Hanumakonda':'Hanamkonda','The Nilgiris':'Nilgiris','Villupuram':'Viluppuram','Rangareddy':'Ranga Reddy','Kumuram Bheem Asifabad':'Komaram Bheem Asifabad','Mahrajganj':'Maharajganj','Baghpat':'Bagpat','Bandipora':'Bandipore','Saran':'Saran','East Champaran':'Purvi Champaran'}
P={}
for f in glob.glob(R+'data/places/*.json'):
    s=f.split('/')[-1][:-5]
    for p in json.load(open(f))['places']:P[s,p['n']]=p
ST={s['slug']:s['name'] for s in json.load(open(R+'data/states.json'))}
en=collections.defaultdict(list)
nz=lambda s:re.sub(r'[^a-z]','',re.sub(r'\bdistrict\b','',s.lower()))
for q,v in D.items():
    if 'en' in v['l']:en[nz(v['l']['en'])].append((q,v))
def dist(name,slug):
    c=en.get(nz(name)) or en.get(nz(ALIAS.get(name,name))) or []
    stn=nz(ST[slug])
    a=[x for x in c if any(nz(t).startswith(stn[:8]) or stn in nz(t) for t in x[1]['st'])]
    return (a or c)[:1]
DL={}
miss=[]
for (s,n),p in P.items():
    k=(s,p['district'])
    if k in DL:continue
    c=dist(p['district'],s);DL[k]=c[0][1]['l'] if c else None
    if not c:miss.append(k)
print('districts',len(DL),'missing',len(miss))
# districts under another name
names=sorted({x for k in miss for x in(k[1]+' district',ALIAS.get(k[1],k[1])+' district')})
if names:
    b=sparql('SELECT ?i ?n ?l WHERE { VALUES ?n {%s} ?i rdfs:label|skos:altLabel ?n. ?i wdt:P17 wd:Q668. ?i rdfs:label ?l. FILTER(LANG(?l) IN ("hi","te","ta","ml","kn","mr","gu","or","bn","as","pa","ne","ur","en")) }'%' '.join(json.dumps(x)+'@en' for x in names))
    G=collections.defaultdict(lambda:collections.defaultdict(dict))
    for r in b:G[r['n']['value']][r['i']['value']][r['l']['xml:lang']]=r['l']['value']
    for k in miss:
        for nm in(k[1]+' district',ALIAS.get(k[1],k[1])+' district'):
            if G.get(nm):
                DL[k]=max(G[nm].values(),key=len);break
print('still missing',[k for k,v in DL.items() if not v])
DW={'hi':r'\s*(ज़िला|जिला|जिले|मण्डल|मंडल)$','mr':r'\s*जिल्हा$','te':r'\s*జిల్లా$','ta':r'\s*மாவட்டம்$','ml':r'\s*ജില്ല$','kn':r'\s*ಜಿಲ್ಲೆ$','gu':r'\s*(જિલ્લો|જીલ્લો)$','or':r'\s*ଜିଲ୍ଲା$','bn':r'\s*জেলা$','as':r'\s*জিলা$','pa':r'\s*(ਜ਼ਿਲ੍ਹਾ|ਜ਼ਿਲ੍ਹਾ|ਜ਼ਿਲ੍ਹਾ|ਜਿਲ੍ਹਾ)$','ne':r'\s*जिल्ला$','ur':r'^ضلع\s*|\s*ضلع$'}
FEAT=r'\b(temple|church|cathedral|basilica|mosque|masjid|dargah|museum|factory|forest|park|garden|lake|falls?|waterfall|beach|fort|palace|caves?|dam|zoo|market|bazaar|street|view ?point|point|memorial|statue|monument|sanctuary|monastery|gompa|gurdwara|ashram|trek|springs?|weaving|vineyards|spots?|food|estate|bridge|lighthouse|cemetery|ruins|hills?|rock|island|valley|tomb|stupa|tank|stepwell|vav|haveli|crafts?|weavers|pottery|house|college|university|library|observatory|planetarium|ropeway|railway|ghats?|coffee|mess|shop|restaurant|jigarthanda|village)s?\b'
def wide(name,w):
    w=re.sub(r'\(.*?\)','',w or '');f=lambda t:set(x.lower().rstrip('s').replace(' ','') for x in re.findall(FEAT,t,re.I))
    a,b=f(name),f(w)
    return bool(a) and not b and nz(w)!=nz(name)
DROP={'tamil-nadu:200','delhi:103','gujarat:235','bihar:84','nagaland:32'}
HDROP={'ladakh:8'}
out={}
cnt=collections.Counter()
for s in ST:
    l=LANG.get(s,'hi');o={'l':l,'d':{},'p':{}}
    for (s2,dn),v in DL.items():
        if s2!=s or not v:continue
        a=re.sub(DW[l],'',cl(v.get(l),l));h=re.sub(DW['hi'],'',cl(v.get('hi'),'hi')) if l!='hi' else ''
        if a or h:o['d'][dn]=[a,h] if h else [a]
    for (s2,n),p in P.items():
        if s2!=s:continue
        cnt['all']+=1
        e=Q.get(f'{s}:{n}')
        if not e or f'{s}:{n}' in DROP:continue
        v=L.get(e[0],{});a=cl(v.get(l),l);h=cl(v.get('hi'),'hi') if l!='hi' else ''
        # an article about a wider thing (a town for a temple) would name the wrong place
        if f'{s}:{n}' in HDROP:h=''
        if a or h:
            r=[a,h] if h else [a];cnt['named']+=1
            if wide(p['name'],e[1]):r=[a,h,1];cnt['area']+=1
            o['p'][str(n)]=r
        if a:cnt['local']+=1
    out[s]=o
print(cnt)
json.dump(out,open(R+'data/local.json','w'),ensure_ascii=False,separators=(',',':'))
