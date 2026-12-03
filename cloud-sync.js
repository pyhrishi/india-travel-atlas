/* cloud-sync.js — keeps this app's saved data the same on every device.
   One sign-in for all of Hrishikesh's apps on pyhrishi.github.io (the 15,000 Places Firebase account).
   Setup in the page, before any app script:
     <script>window.CLOUD_SYNC={app:'summits',keys:['fit'],prefixes:['pack:'],idb:[{db:'summit-journal',version:1,store:'j',keyPath:'k'}]}</script>
     <script src="cloud-sync.js"></script>
   Data lives at users/{uid}/apps/{app}/kv/* and users/{uid}/apps/{app}/idb/*.
   Every saved key and record carries the time it last changed, so edits from any device merge with the newest change winning;
   data that existed before sync was switched on is merged field by field. */
(function(){
'use strict';
var C=window.CLOUD_SYNC||{};if(!C.app)return;
var APP=C.app,KEYS=C.keys||[],PFX=C.prefixes||[],IDBS=C.idb||[],VENDOR=C.vendor||'vendor/';
var FB_CFG={apiKey:"AIzaSyAIetvQqp9Q6oaC3UA1UivE-VfOQrB9QcM",authDomain:"world-atlas-7587a.firebaseapp.com",projectId:"world-atlas-7587a",storageBucket:"world-atlas-7587a.firebasestorage.app",messagingSenderId:"135854011627",appId:"1:135854011627:web:e6f653947ff85e39ecbaae"};
var LS;try{LS=window.localStorage;LS.getItem('x')}catch(e){return}
var SP=Storage.prototype,_get=SP.getItem,_set=SP.setItem,_rm=SP.removeItem;
var own=function(k){return k!=null&&(KEYS.indexOf(k)>=0||PFX.some(function(p){return String(k).indexOf(p)===0}))};
var NS='cs:'+APP+':';
function rd(k,d){try{var v=_get.call(LS,NS+k);return v?JSON.parse(v):d}catch(e){return d}}
function wr(k,v){try{_set.call(LS,NS+k,JSON.stringify(v))}catch(e){}}
var T=rd('t',{}),PEND=rd('p',{}),IT=rd('it',{}),IPEND=rd('ip',{});   // key times, keys to send, record times, records to send
var now=function(){return Date.now()};

/* ---------- merge (for data saved before sync existed) ---------- */
function dm(a,b,aw){
  if(Array.isArray(a)&&Array.isArray(b)){
    var key=function(x){return x&&typeof x==='object'?(x.id!=null?'i:'+x.id:'j:'+JSON.stringify(x)):'j:'+JSON.stringify(x)};
    var p=aw?a:b,q=aw?b:a,out=[],at={};
    p.forEach(function(x){var k=key(x);if(!(k in at)){at[k]=out.length;out.push(x)}});
    q.forEach(function(x){var k=key(x);if(k in at)out[at[k]]=dm(out[at[k]],x,true);else{at[k]=out.length;out.push(x)}});
    var ts=function(x){return x&&typeof x==='object'?(typeof x.at==='number'?x.at:typeof x.ts==='number'?x.ts:typeof x.t==='number'?x.t:null):null};
    if(out.length>1&&out.every(function(x){return ts(x)!=null}))out.sort(function(x,y){return ts(x)-ts(y)});
    return out}
  if(a&&b&&typeof a==='object'&&typeof b==='object'&&!Array.isArray(a)&&!Array.isArray(b)){
    var o={};Object.keys(a).concat(Object.keys(b)).forEach(function(k){o[k]=(k in a)?((k in b)?dm(a[k],b[k],aw):a[k]):b[k]});return o}
  if(a==null||a==='')return b;if(b==null||b==='')return a;
  return aw?a:b}
var pj=function(v){try{var o=JSON.parse(v);return o&&typeof o==='object'?o:null}catch(e){return null}};

/* ---------- watch this app's localStorage keys ---------- */
SP.setItem=function(k,v){var old=this===LS&&own(k)?_get.call(this,k):null;_set.call(this,k,v);if(this===LS&&own(k)&&old!==String(v))touch(k)};
SP.removeItem=function(k){var had=this===LS&&own(k)&&_get.call(this,k)!==null;_rm.call(this,k);if(had)touch(k)};
function touch(k){T[k]=now();PEND[k]=1;wr('t',T);wr('p',PEND);queue()}

/* ---------- watch this app's IndexedDB stores ---------- */
var IDBP=window.IDBObjectStore&&IDBObjectStore.prototype,_put=IDBP&&IDBP.put,_add=IDBP&&IDBP.add,_del=IDBP&&IDBP.delete;
function cfgOf(st){try{var n=st.transaction.db.name;for(var i=0;i<IDBS.length;i++)if(IDBS[i].db===n&&IDBS[i].store===st.name)return IDBS[i]}catch(e){}return null}
var rid=function(c,k){return c.db+'|'+c.store+'|'+(typeof k==='number'?'n:':'s:')+k};
function itouch(st,key){var c=cfgOf(st);if(!c||key==null||applying)return;var id=rid(c,key);IT[id]=now();IPEND[id]=1;
  try{st.transaction.addEventListener('complete',function(){wr('it',IT);wr('ip',IPEND);queue()})}catch(e){wr('it',IT);wr('ip',IPEND);queue()}}
var applying=false;
if(IDBP&&IDBS.length){
  IDBP.put=function(v,k){var r=_put.apply(this,arguments);var c=cfgOf(this);if(c)itouch(this,c.keyPath?v&&v[c.keyPath]:k);return r};
  IDBP.add=function(v,k){var r=_add.apply(this,arguments);var c=cfgOf(this);if(c)itouch(this,c.keyPath?v&&v[c.keyPath]:k);return r};
  IDBP.delete=function(k){var r=_del.apply(this,arguments);if(!(k instanceof IDBKeyRange))itouch(this,k);return r};
}
var dbs={};
function openDb(c){if(dbs[c.db])return dbs[c.db];return dbs[c.db]=new Promise(function(res,rej){
  var r;try{r=indexedDB.open(c.db,c.version||1)}catch(e){return rej(e)}
  r.onupgradeneeded=function(){var d=r.result;IDBS.forEach(function(x){if(x.db===c.db&&!d.objectStoreNames.contains(x.store))d.createObjectStore(x.store,x.keyPath?{keyPath:x.keyPath}:undefined)})};
  r.onsuccess=function(){var d=r.result;d.onversionchange=function(){d.close();delete dbs[c.db]};res(d)};
  r.onerror=function(){var r2=indexedDB.open(c.db);r2.onsuccess=function(){res(r2.result)};r2.onerror=function(){rej(r2.error)}}})}
function idbGet(c,k){return openDb(c).then(function(d){return new Promise(function(res){var q=d.transaction(c.store).objectStore(c.store).get(k);q.onsuccess=function(){res(q.result)};q.onerror=function(){res(undefined)}})})}
function idbKeys(c){return openDb(c).then(function(d){return new Promise(function(res){var q=d.transaction(c.store).objectStore(c.store).getAllKeys();q.onsuccess=function(){res(q.result||[])};q.onerror=function(){res([])}})})}
function idbWrite(c,k,v,del){return openDb(c).then(function(d){return new Promise(function(res){var tx=d.transaction(c.store,'readwrite'),s=tx.objectStore(c.store);applying=true;
  try{if(del)_del.call(s,k);else if(c.keyPath)_put.call(s,v);else _put.call(s,v,k)}finally{applying=false}tx.oncomplete=res;tx.onerror=res;tx.onabort=res})})}
/* blobs and files travel as base64 */
function enc(v){
  if(v instanceof Blob)return new Promise(function(res){var fr=new FileReader();fr.onload=function(){res({__blob:v.type||'',d:String(fr.result).split(',')[1]||''})};fr.onerror=function(){res(null)};fr.readAsDataURL(v)});
  if(Array.isArray(v))return Promise.all(v.map(enc));
  if(v&&typeof v==='object'&&!(v instanceof Date)){var ks=Object.keys(v);return Promise.all(ks.map(function(k){return enc(v[k])})).then(function(a){var o={};ks.forEach(function(k,i){o[k]=a[i]});return o})}
  if(v instanceof Date)return Promise.resolve({__date:v.getTime()});
  return Promise.resolve(v)}
function dec(v){
  if(Array.isArray(v))return v.map(dec);
  if(v&&typeof v==='object'){if('__blob' in v){var b=atob(v.d||''),u=new Uint8Array(b.length);for(var i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return new Blob([u],{type:v.__blob})}
    if('__date' in v)return new Date(v.__date);var o={};for(var k in v)o[k]=dec(v[k]);return o}
  return v}

/* ---------- Firebase ---------- */
var auth=null,fs=null,user=null,col=null,icol=null,unsub=[],ready=false,blocked='',sending=false,again=false,qt=0;
function load(src){return new Promise(function(res,rej){var s=document.createElement('script');s.src=src;s.onload=res;s.onerror=rej;document.head.appendChild(s)})}
function boot(){
  var p=window.firebase&&firebase.firestore?Promise.resolve():(window.firebase?Promise.resolve():load(VENDOR+'firebase-app-compat-10.12.2.js'))
    .then(function(){return firebase.auth?0:load(VENDOR+'firebase-auth-compat-10.12.2.js')})
    .then(function(){return firebase.firestore?0:load(VENDOR+'firebase-firestore-compat-10.12.2.js')});
  p.then(function(){
    var app=firebase.apps.length?firebase.app():firebase.initializeApp(FB_CFG);
    auth=app.auth();fs=app.firestore();
    if(auth.isSignInWithEmailLink(location.href)){var em=_get.call(LS,'cs:email')||_get.call(LS,'atlas10k-email')||prompt('Confirm your email to finish signing in');
      if(em)auth.signInWithEmailLink(em,location.href).then(function(){history.replaceState(null,'',location.pathname+location.hash)}).catch(function(e){say(nice(e),'err')})}
    auth.onAuthStateChanged(function(u){user=u;unsub.forEach(function(f){try{f()}catch(e){}});unsub=[];ready=false;
      if(u)start();pill();if(dlg&&dlg.open)paintDlg()});
  }).catch(function(){blocked='The sync service could not load. Check your connection.';pill()});
}

function start(){
  var base=fs.collection('users').doc(user.uid).collection('apps').doc(APP);
  col=base.collection('kv');icol=base.collection('idb');blocked='';
  var first=true;
  unsub.push(col.onSnapshot(function(s){
    var changed=false,full=!s.metadata.fromCache,seen={};
    s.docs.forEach(function(d){var r=d.data();if(!r||!own(r.k))return;seen[r.k]=1;
      var k=r.k,lt=T[k]||0,cur=_get.call(LS,k),rv=r.v==null?null:String(r.v);
      if(cur!==null&&rv!==null&&cur!==rv&&(lt<=1||(r.t||0)<=1)){var a=pj(cur),b=pj(rv);
        if(a&&b){var m=JSON.stringify(dm(a,b,lt>=(r.t||0)));if(m!==cur){_set.call(LS,k,m);changed=true}T[k]=now();PEND[k]=1;return}}
      if((r.t||0)>lt&&!PEND[k]){if(rv===null){if(cur!==null){_rm.call(LS,k);changed=true}}else if(cur!==rv){_set.call(LS,k,rv);changed=true}T[k]=r.t||0}
      else if(lt>(r.t||0))PEND[k]=1});
    if(first&&full){first=false;for(var i=0;i<LS.length;i++){var k=LS.key(i);if(own(k)&&!seen[k])PEND[k]=1}}
    wr('t',T);wr('p',PEND);if(full){ready=true;pill()}
    if(changed)refresh();queue(true)
  },fail));
  if(IDBS.length){var ifirst=true;
    unsub.push(icol.onSnapshot(function(s){
      var full=!s.metadata.fromCache,jobs=[],seen={};
      s.docs.forEach(function(d){var r=d.data();if(!r||!r.id)return;seen[r.id]=1;var c=null;IDBS.forEach(function(x){if(x.db===r.db&&x.store===r.store)c=x});if(!c)return;
        var lt=IT[r.id]||0;
        if((r.t||0)>lt&&!IPEND[r.id]){IT[r.id]=r.t||0;var key=r.kt==='n'?Number(r.key):r.key;
          jobs.push(idbWrite(c,key,r.del?null:dec(JSON.parse(r.j||'null')),!!r.del))}
        else if(lt>(r.t||0))IPEND[r.id]=1});
      var mig=Promise.resolve();
      if(ifirst&&full){ifirst=false;mig=Promise.all(IDBS.map(function(c){return idbKeys(c).then(function(ks){ks.forEach(function(k){var id=rid(c,k);if(!seen[id]&&!IT[id]){IT[id]=1;IPEND[id]=1}})})}))}
      Promise.all(jobs).then(function(){return mig}).then(function(){wr('it',IT);wr('ip',IPEND);if(jobs.length)refresh();queue(true)})
    },fail))}
}
function fail(e){blocked=e&&e.code==='permission-denied'?'Sync is blocked by the database rules. Open this panel for the fix.':'Sync paused. It will retry when you reopen the app.';pill()}

function queue(soon){clearTimeout(qt);qt=setTimeout(send,soon?50:800)}
var docId=function(k){return 'k_'+encodeURIComponent(k).replace(/\./g,'%2E')};
var recId=function(id){return 'r_'+encodeURIComponent(id).replace(/\./g,'%2E')};
function send(){
  if(!col||!user||!ready)return;if(sending){again=true;return}
  var ks=Object.keys(PEND),is=Object.keys(IPEND);if(!ks.length&&!is.length){pill();return}
  sending=true;pill();
  var jobs=ks.map(function(k){var v=_get.call(LS,k),t=T[k]||1;
    if(v&&v.length>900000){delete PEND[k];return Promise.resolve()}
    return col.doc(docId(k)).set({k:k,v:v,t:t}).then(function(){if((T[k]||1)===t)delete PEND[k]})});
  jobs=jobs.concat(is.map(function(id){var p=id.split('|'),c=null;IDBS.forEach(function(x){if(x.db===p[0]&&x.store===p[1])c=x});
    if(!c){delete IPEND[id];return Promise.resolve()}
    var raw=p.slice(2).join('|'),kt=raw.slice(0,1),key=kt==='n'?Number(raw.slice(2)):raw.slice(2),t=IT[id]||1;
    return idbGet(c,key).then(function(v){return v===undefined?null:enc(v)}).then(function(ev){
      var j=ev==null?null:JSON.stringify(ev);if(j&&j.length>950000){delete IPEND[id];return}
      return icol.doc(recId(id)).set({id:id,db:c.db,store:c.store,key:String(key),kt:kt,j:j,del:ev==null,t:t}).then(function(){if((IT[id]||1)===t)delete IPEND[id]})})}));
  Promise.all(jobs).then(function(){blocked=''},function(e){fail(e)}).then(function(){
    wr('p',PEND);wr('ip',IPEND);sending=false;pill();if(again){again=false;queue()}})}
document.addEventListener('visibilitychange',function(){if(document.visibilityState==='hidden')send();else if(pendingReload)refresh()});
window.addEventListener('pagehide',send);window.addEventListener('online',function(){queue(true)});

/* ---------- show changes from other devices ---------- */
var pendingReload=false;
function editing(){var a=document.activeElement;return !!a&&(/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)||a.isContentEditable)}
function refresh(){
  if(typeof C.onRemoteChange==='function'){try{C.onRemoteChange();return}catch(e){}}
  if(editing()||document.querySelector('dialog[open]:not(#cs-dlg)')){pendingReload=true;return}
  var n=+(sessionStorage.getItem(NS+'rl')||0),t=+(sessionStorage.getItem(NS+'rt')||0);
  if(now()-t>60000)n=0;if(n>=3){pendingReload=false;return}
  sessionStorage.setItem(NS+'rl',n+1);sessionStorage.setItem(NS+'rt',now());pendingReload=false;location.reload()}

/* ---------- small sync button + sign-in panel ---------- */
var pl=null,dlg=null,fade=0;
var css='#cs-pill{position:fixed;z-index:2147483000;left:0;top:'+(C.pillTop||'42%')+';display:flex;align-items:center;gap:6px;height:30px;padding:0 11px 0 9px;border-radius:0 99px 99px 0;border:1px solid rgba(255,255,255,.14);border-left:0;background:rgba(24,24,27,.78);color:#f4f4f5;font:600 12px/1 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px);box-shadow:0 4px 16px rgba(0,0,0,.25);cursor:pointer;transition:opacity .4s,padding .3s}#cs-pill.min{opacity:.6;padding:0 5px 0 4px;height:26px}#cs-pill.min span{display:none}#cs-pill::after{content:"";position:absolute;inset:-9px -9px -9px 0}#cs-pill i{width:8px;height:8px;border-radius:50%;background:#a1a1aa;flex:none}#cs-pill.ok i{background:#34d399}#cs-pill.busy i{background:#60a5fa;animation:csP 1s infinite}#cs-pill.err i{background:#f87171}#cs-pill.off i{background:#fbbf24}@keyframes csP{50%{opacity:.3}}@media print{#cs-pill{display:none}}'+
 '#cs-dlg{border:0;border-radius:18px;padding:0;width:min(380px,calc(100vw - 32px));background:#18181b;color:#f4f4f5;font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;box-shadow:0 20px 60px rgba(0,0,0,.5)}#cs-dlg::backdrop{background:rgba(0,0,0,.5)}#cs-dlg .w{padding:20px}#cs-dlg h2{font-size:18px;margin:0 0 6px}#cs-dlg p{margin:0 0 12px;color:#a1a1aa;font-size:14px}#cs-dlg input{width:100%;box-sizing:border-box;height:44px;margin:0 0 10px;padding:0 12px;border-radius:10px;border:1px solid #3f3f46;background:#09090b;color:#f4f4f5;font:inherit}#cs-dlg button{min-height:44px;padding:0 14px;border-radius:10px;border:1px solid #3f3f46;background:#27272a;color:#f4f4f5;font:600 14px/1 inherit;font-family:inherit;cursor:pointer}#cs-dlg button.pri{background:#f4f4f5;color:#18181b;border-color:#f4f4f5}#cs-dlg .row{display:flex;gap:8px;flex-wrap:wrap;margin-top:4px}#cs-dlg .msg{min-height:20px;font-size:13px;color:#a1a1aa;margin:8px 0 0}#cs-dlg .msg.err{color:#f87171}#cs-dlg pre{white-space:pre-wrap;font-size:11.5px;background:#09090b;border:1px solid #3f3f46;border-radius:10px;padding:10px;color:#e4e4e7;margin:0 0 12px}#cs-dlg :focus-visible{outline:2px solid #60a5fa;outline-offset:2px}';
var CLOUD='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 18h10.5a4 4 0 0 0 .6-7.95A6 6 0 0 0 6.4 9.1 4.5 4.5 0 0 0 7 18z"/></svg>';
css+='.cs-btn{position:relative}.cs-btn svg{display:block;margin:auto}.cs-btn i.cs-d{position:absolute;top:5px;right:5px;width:8px;height:8px;border-radius:50%;background:#a1a1aa;box-shadow:0 0 0 2px rgba(0,0,0,.28);pointer-events:none}.cs-btn.ok i.cs-d{background:#34d399}.cs-btn.busy i.cs-d{background:#60a5fa;animation:csP 1s infinite}.cs-btn.err i.cs-d{background:#f87171}.cs-btn.off i.cs-d{background:#fbbf24}';
function ui(){if(pl)return;var st=document.createElement('style');st.textContent=css+(C.mount&&C.mount.css||'');document.head.appendChild(st);
  if(C.mount){
    pl=document.createElement('button');pl.type='button';pl.className='cs-btn';pl.innerHTML=CLOUD+'<i class="cs-d"></i>';pl.onclick=function(e){e.preventDefault();e.stopPropagation();openDlg()};
    var place=function(){if(pl.isConnected)return;var t=document.querySelector(C.mount.before||C.mount.into);if(!t)return;
      if(C.mount.before)t.parentNode.insertBefore(pl,t);else if(C.mount.first)t.insertBefore(pl,t.firstChild);else t.appendChild(pl);pill()};
    place();new MutationObserver(place).observe(document.body,{childList:true,subtree:true});return}
  pl=document.createElement('button');pl.id='cs-pill';pl.type='button';pl.innerHTML='<i></i><span></span>';pl.onclick=openDlg;document.body.appendChild(pl);pill()}
function pill(){if(!pl)return;var cls,txt;
  if(blocked){cls='err';txt='Sync paused'}
  else if(!auth){cls='';txt='Connecting…'}
  else if(!user){cls='off';txt='Sign in to sync'}
  else if(!ready||sending||Object.keys(PEND).length||Object.keys(IPEND).length){cls='busy';txt='Syncing…'}
  else{cls='ok';txt='Synced'}
  if(C.mount){pl.className=((C.mount.cls||'')+' cs-btn '+cls).trim();pl.setAttribute('aria-label','Sync: '+txt);pl.title='Sync: '+txt;return}
  pl.className=cls;pl.querySelector('span').textContent=txt;pl.setAttribute('aria-label',txt+'. Sync settings');pl.title=txt;
  clearTimeout(fade);if(shown[cls]){pl.classList.add('min')}else{fade=setTimeout(function(){pl.classList.add('min');if(cls!=='busy')shown[cls]=1},cls==='ok'||cls==='busy'?2500:6000)}}
var shown={};
var say=function(t,k){var m=dlg&&dlg.querySelector('.msg');if(m){m.textContent=t||'';m.className='msg'+(k?' '+k:'')}};
function nice(e){var c=(e&&e.code)||'';return({'auth/invalid-credential':'Wrong email or password.','auth/wrong-password':'Wrong email or password.','auth/user-not-found':'Wrong email or password.','auth/invalid-email':'That email address looks wrong.','auth/too-many-requests':'Too many attempts. Wait a few minutes and try again.','auth/network-request-failed':'No connection. Check your internet and try again.','auth/invalid-action-code':'This sign-in link has expired or was already used. Request a new one.','auth/expired-action-code':'This sign-in link has expired. Request a new one.'})[c]||((e&&e.message)||'Something went wrong. Try again.')}
function openDlg(){if(!dlg){dlg=document.createElement('dialog');dlg.id='cs-dlg';dlg.addEventListener('click',function(e){if(e.target===dlg)dlg.close()});document.body.appendChild(dlg)}paintDlg();try{dlg.showModal()}catch(e){dlg.setAttribute('open','')}}
var esc=function(s){return String(s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})};
function paintDlg(){if(!dlg)return;var h;
  if(user){var rule="match /users/{uid}/{doc=**} {\n  allow read, write: if request.auth != null\n    && request.auth.uid == uid;\n}";
    h='<div class="w"><h2>Sync is on</h2><p>Signed in as '+esc(user.email||'you')+'. What you save here appears on every device where you sign in with the same account.</p>'+
      (blocked?'<p style="color:#f87171">'+esc(blocked)+'</p>'+(blocked.indexOf('rules')>=0?'<p>In the Firebase console for world-atlas-7587a, add this to Firestore rules and publish:</p><pre>'+esc(rule)+'</pre>':''):'')+
      '<div class="row"><button class="pri" data-a="now">Sync now</button><button data-a="out">Sign out</button><button data-a="x">Close</button></div><p class="msg"></p></div>'}
  else{var em=_get.call(LS,'cs:email')||_get.call(LS,'atlas10k-email')||'';
    h='<div class="w"><h2>Sync across devices</h2><p>Sign in with your 15,000 Places account. One sign-in covers all your apps on this site.</p><form><input type="email" name="e" autocomplete="email" placeholder="Email" required value="'+esc(em)+'"><input type="password" name="p" autocomplete="current-password" placeholder="Password"><div class="row"><button class="pri" type="submit">Sign in</button><button type="button" data-a="link">Email me a link</button><button type="button" data-a="x">Not now</button></div></form><p class="msg"></p></div>'}
  dlg.innerHTML=h;
  var f=dlg.querySelector('form');if(f)f.onsubmit=function(e){e.preventDefault();var em=f.e.value.trim().toLowerCase(),pw=f.p.value;if(!auth)return say('Still connecting. Try again in a moment.','err');
    if(!pw)return say('Enter your password, or tap “Email me a link”.','err');_set.call(LS,'cs:email',em);say('Signing in…');
    auth.signInWithEmailAndPassword(em,pw).then(function(){say('')}).catch(function(e){say(nice(e),'err')})};
  dlg.querySelectorAll('[data-a]').forEach(function(b){b.onclick=function(){var a=b.dataset.a;
    if(a==='x')dlg.close();
    else if(a==='out'){auth.signOut()}
    else if(a==='now'){blocked='';send();say('Sending your latest changes…');setTimeout(function(){say(blocked||'Up to date.',blocked?'err':'')},2500)}
    else if(a==='link'){var em=f.e.value.trim().toLowerCase();if(!em)return say('Enter your email first.','err');_set.call(LS,'cs:email',em);say('Sending…');
      auth.sendSignInLinkToEmail(em,{url:location.origin+location.pathname,handleCodeInApp:true}).then(function(){say('Check your email and open the link on this device.')}).catch(function(e){say(nice(e),'err')})}}})}

window.CloudSync={open:openDlg,syncNow:function(){send()},get user(){return user}};
var startUi=function(){if(C.uiDelay)setTimeout(ui,C.uiDelay);else ui()};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',function(){startUi();boot()});else{startUi();boot()}
})();
