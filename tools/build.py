#!/usr/bin/env python3
"""Build: source/guide-master.html -> site/ (run: python3 tools/build.py)
Every text replacement checks its anchor is found exactly the expected number of times."""
import json, re, os, base64, hashlib, shutil, io, sys
from PIL import Image

import pathlib; ROOT = pathlib.Path(__file__).resolve().parent.parent; SRC_FILE = str(ROOT/'source'/'guide-master.html')
OUT = str(ROOT/'site')
s = open(SRC_FILE, encoding='utf-8').read()

def rep(old, new, count=1, target=None):
    global s
    t = s if target is None else target
    n = t.count(old)
    if n != count:
        sys.exit(f'ANCHOR COUNT {n} != {count}: {old[:120]!r}')
    t = t.replace(old, new)
    if target is None:
        s = t
    return t

def line_of(name):
    m = re.search(r'^const ' + name + r' = (.*);\s*$', s, re.M)
    if not m: sys.exit('no data line ' + name)
    return m

def data(name):
    return json.loads(line_of(name).group(1))

DETAIL, DETAILW, CX, SRC, CAMPS = data('DETAIL'), data('DETAILW'), data('CX'), data('SRC'), data('CAMPS')

# ---------------------------------------------------------------- data files
if os.path.exists(OUT): shutil.rmtree(OUT)
for d in ('data/a', 'data/x', 'data/c', 'img'): os.makedirs(os.path.join(OUT, d))

# quarry photo out of the HTML
q = DETAIL['quarry']['photos']
assert len(q) == 1 and q[0].startswith('data:image/jpeg;base64,')
raw = base64.b64decode(q[0].split(',', 1)[1])
open(os.path.join(OUT, 'img/quarry.jpg'), 'wb').write(raw)
im = Image.open(io.BytesIO(raw)); W0, H0 = im.size
im.save(os.path.join(OUT, 'img/quarry.webp'), 'WEBP', quality=72, method=6)
DETAIL['quarry']['photos'] = ['img/quarry.webp']
os.remove(os.path.join(OUT, 'img/quarry.jpg'))
# any other inline images?
blob = json.dumps([DETAIL, DETAILW, CX, CAMPS])
assert 'data:image' not in blob, 'another inline image'

def resolve_sources(d):
    if 'sources' in d:
        d = dict(d)
        d['sources'] = [SRC[x] if isinstance(x, int) else x for x in d['sources']]
    return d

def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))

ID_OK = re.compile(r'^[A-Za-z0-9_-]+$')
files = {}
for coll, folder in ((DETAIL, 'a'), (DETAILW, 'a'), (CX, 'x')):
    for k, v in coll.items():
        assert ID_OK.match(k), k
        path = f'data/{folder}/{k}.json'
        assert path not in files, 'duplicate ' + path
        files[path] = dump(resolve_sources(v))
SUMMARY_KEYS = ['id', 'n', 'track', 'drive', 'mi', 'cost', 'reserve', 'water', 'season', 'good', 'r']
camps_sum = []
for c in CAMPS:
    assert ID_OK.match(c['id']), c['id']
    camps_sum.append({k: c[k] for k in SUMMARY_KEYS if k in c} | {'np': len(c.get('pins') or [])})
    files[f'data/c/{c["id"]}.json'] = dump({k: v for k, v in c.items() if k not in SUMMARY_KEYS})
for p, t in files.items():
    open(os.path.join(OUT, p), 'w', encoding='utf-8').write(t)
DATA_V = hashlib.sha1(''.join(files[k] for k in sorted(files)).encode()).hexdigest()[:10]

# list-page metadata (what cards and filters need without the full write-up)
def short_len(t):
    t = re.split(r' \(|;|, ', t)[0].strip()
    t = re.sub(r'\b(\d+)-minutes?\b', r'\1-min', t)
    t = re.sub(r'\bminutes?\b', 'min', t)
    if len(t) > 38:
        t = t[:36].rsplit(' ', 1)[0] + '…'
    return t
META = {}
for coll, pre in ((DETAIL, ''), (DETAILW, ''), (CX, 'x-')):
    for k, d in coll.items():
        m = {}
        for f in ('status', 'source', 'draft', 'bishop_approval', 'fsyTopics', 'ward'):
            if d.get(f): m[f] = d[f]
        if d.get('length'): m['len'] = short_len(d['length'])
        META[pre + k] = m

def js(obj):
    return dump(obj).replace('</', '<\\/')

# ---------------------------------------------------------------- data lines in the HTML
for name in ('DETAIL', 'DETAILW', 'CX', 'SRC'):
    m = line_of(name)
    s = s[:m.start()] + ('/* ' + name + ' moved to data/a, data/x (one JSON file per page, fetched when the page opens) */' if name != 'SRC' else '/* SRC: sources are written into each page file */') + s[m.end():]
m = line_of('CAMPS')
s = s[:m.start()] + 'const CAMPS = ' + js(camps_sum) + ';  // summary for the table; full camp pages are in data/c/<id>.json' + s[m.end():]
rep('const NEW_OV = ', 'const DATA_V = "' + DATA_V + '";\n// what list pages need from each write-up: status, FSY topics, short length\nconst META = ' + js(META) + ';\nconst NEW_OV = ')

# ---------------------------------------------------------------- head, skip link, nav
rep('''</style></head><body>
<title>Youth Activity Guide</title>
<meta name="claude:search"''', '''</style>
<title>Youth Activity Guide</title>
<meta name="description" content="Activity ideas, campouts, combined activities and a year planner for Young Men and Young Women leaders.">
<meta name="claude:search"''')
rep('''<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700;12..96,800&family=Source+Sans+3:wght@400;600;700&family=JetBrains+Mono:wght@500&display=swap">''',
'''<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700;12..96,800&family=Source+Sans+3:wght@400;600;700&family=JetBrains+Mono:wght@500&display=swap" media="print" onload="this.media='all'">
<noscript><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700;12..96,800&family=Source+Sans+3:wght@400;600;700&family=JetBrains+Mono:wght@500&display=swap"></noscript>''')

rep('''<nav class="nav gut" aria-label="Main">''', '''</head><body>
<a class="skip" href="#app">Skip to content</a>
<nav class="nav gut" id="nav" aria-label="Main">''')
rep('''<button type="button" data-side-btn="yw" aria-pressed="false">Young Women</button></div>
    <div class="links" id="links">''', '''<button type="button" data-side-btn="yw" aria-pressed="false">Young Women</button></div>
    <button type="button" class="menubtn" id="menuBtn" aria-expanded="false" aria-controls="links"><span aria-hidden="true">☰</span> <span class="mtx">Menu</span></button>
    <div class="links" id="links">''')

# ---------------------------------------------------------------- CSS
rep('--amber:#b46a12; --amber-soft:#f7e6cc; --pick:#2d6fb3;', '--amber:#8a4f0a; --amber-soft:#f7e6cc; --pick:#2d6fb3;')
rep('--c-sr:#7a5a2b; --c-fd:#b8492b; --c-od:#2f7a4a; --c-em:#c0392b; --c-tr:#6b5e9c; --c-ca:#2b6f9e; --c-sv:#a5701f; --c-sp:#3c5aa8; --c-ph:#1f8a86; --c-cp:#b46a12; --c-se:#24603f;',
    '--c-sr:#7a5a2b; --c-fd:#b04629; --c-od:#2d7547; --c-em:#bc372a; --c-tr:#6b5e9c; --c-ca:#2a6c9a; --c-sv:#8a5e1a; --c-sp:#3c5aa8; --c-ph:#1a7370; --c-cp:#8a4f0a; --c-se:#24603f;')
rep(':root{--c-cx:#2d6fb3}', ':root{--c-cx:#2b6aab}')
rep('V:["Service","#b06a1f"]', 'V:["Service","#93591a"]')
rep('.tag{font-size:.72rem;', '.tag{font-size:.75rem;')
rep('.tag.tg{background:var(--pick-soft);color:var(--pick)}', '.tag.tg{background:var(--pick-soft);color:#245c96}')
rep('#planner .qtab[aria-selected="true"]', '#planner .qtab[aria-pressed="true"]')

CSS = r'''
/* ---- batch 2: phone nav, ideas page, activity pages, tap targets ---- */
html{scroll-padding-top:calc(env(safe-area-inset-top,0px) + 76px)}
.skip{position:absolute;left:-9999px;top:8px;z-index:60;background:var(--surface);color:var(--fg);border:2px solid var(--pick);border-radius:8px;padding:10px 14px;font-weight:700}
.skip:focus{left:8px}
[tabindex="-1"]:focus:not(:focus-visible){outline:none}
h1[tabindex="-1"]:focus{outline:none}
.vh{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;margin:-1px;padding:0;border:0}
.menubtn{display:none}
.linkbtn{border:0;background:transparent;color:var(--accent);font-weight:700;text-decoration:underline;text-underline-offset:2px;cursor:pointer;padding:6px 4px}
/* pool bar: one line, steps on request */
.poolbar{padding:8px 14px}
.poolbar .pbtext{flex:1 1 300px}
.pbact{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center}
.howto[hidden]{display:none}
/* ideas page */
.ideas.page{gap:16px}
.ideactl{display:flex;flex-direction:column;gap:8px}
.ideactl .toolbar{gap:8px}
.qmore>summary{list-style:none;cursor:pointer;display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line);border-radius:999px;padding:6px 14px;font-weight:700;font-size:.9rem;background:var(--surface)}
.qmore>summary::-webkit-details-marker{display:none}
.qmore>summary::after{content:"▾";color:var(--muted)}
.qmore[open]>summary::after{content:"▴"}
.qmore[open]>summary{margin-bottom:8px}
.qmore .sel{max-width:100%}
@media (min-width:701px){
  .ideactl{flex-direction:row;flex-wrap:wrap;align-items:center}
  .ideactl>.toolbar:first-child{flex:1 1 280px}
  .qmore{flex:0 1 auto}
  .qmore>summary{display:none}
  #qcats{flex-basis:100%}
}
.cfacts{margin:0!important;font-size:.88rem!important;font-weight:600;color:var(--fg)!important}
.card .meta{gap:5px}
details.ideabal{padding:10px 16px}
details.ideabal>summary{list-style:none;cursor:pointer;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap}
details.ideabal>summary::-webkit-details-marker{display:none}
details.ideabal>summary .balmore{color:var(--accent);font-weight:700;font-size:.88rem}
details.ideabal>summary .balmore::after{content:" ▾"}
details.ideabal[open]>summary .balmore::after{content:" ▴"}
details.ideabal[open]>summary{margin-bottom:8px}
/* activity pages */
.crumb a.backlink,.backlink{display:inline-flex;align-items:center;gap:4px;font-weight:700;text-decoration:none;color:var(--accent);font-size:.95rem}
.backlink:hover{text-decoration:underline}
.crumb .crumbcat{margin-left:8px}
.quick{display:none}
@media (max-width:860px){
  .quick{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;justify-content:space-between;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:10px 14px}
  .quick p{margin:0;font-weight:600}
  .quick .btn{padding:8px 12px}
}
.loading{color:var(--muted);margin:0}
.loading::before{content:"";display:inline-block;width:14px;height:14px;margin-right:8px;vertical-align:-2px;border:2px solid var(--line);border-top-color:var(--accent);border-radius:50%;animation:spin .8s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
@media (prefers-reduced-motion:reduce){.loading::before{animation:none}}
.photoline{margin:0;color:var(--muted);font-size:.93rem}
/* phones: compact sticky bar with a Menu button */
@media (max-width:700px){
  html{scroll-padding-top:calc(env(safe-area-inset-top,0px) + 68px)}
  main{padding-block:16px 56px}
  .page{gap:16px}
  .nav .inner{flex-wrap:wrap;gap:6px 8px;padding-block:6px}
  .logo{min-width:0;font-size:1rem}
  .menubtn{display:inline-flex;align-items:center;gap:6px;min-height:44px;padding:0 12px;border:1px solid var(--line);background:var(--surface);border-radius:8px;font-weight:700;cursor:pointer;color:var(--fg)}
  .nav:not(.open) .links{display:none}
  .nav.open .links{flex-basis:100%;flex-direction:column;gap:2px;padding:2px 0 8px}
  .links a{min-height:44px;display:flex;align-items:center;font-size:1rem}
  .sideswitch button{min-height:44px;padding:4px 10px}
  #qcats{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;margin-inline:-16px;padding:0 16px 2px}
  #qcats::-webkit-scrollbar{display:none}
  #qcats .chipf{flex:none}
  .ideactl .toolbar>.inp{flex-basis:100%!important}
  .poolbar .btn{padding:8px 12px}
  /* tap targets */
  .pooladd,.chipf,.btn,.linkbtn,.backlink,.qmore>summary,.inp,.sel,.jobcard,.vid,.door .go,#planner .btn,#planner .chipf,#planner .qtab,#planner .act,#planner .sel,#planner .inp,#planner .status,#planner .idea{min-height:44px}
  .pooladd{padding:6px 14px;font-size:.85rem}
  .chipf{padding:6px 14px}
  .stepadd{min-width:44px;min-height:44px}
  .minechk{min-height:44px}
  .minechk input,#planner .fitrow input{width:22px;height:22px}
  #planner .fitrow,#planner .switch{min-height:44px}
  #planner .placed .x{min-width:44px;min-height:44px}
  #planner .custom,#planner .setupd>summary,.qcheck>summary,.bbb-d>summary{min-height:44px}
  .qcheck>summary,.bbb-d>summary{display:flex;align-items:center}
  .packbox summary{min-height:44px;display:flex;align-items:center}
}
@media (max-width:380px){ .nav .inner{gap:6px} .sideswitch button{padding:4px 8px;font-size:.8rem} .menubtn{padding:0 10px} }
@media (max-width:340px){ .menubtn .mtx{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap} .menubtn{min-width:44px;justify-content:center} }
@media (max-width:520px){ #logoText{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap} }
'''
rep('''.camp .box{min-width:0;overflow-wrap:anywhere}
</style>''', '''.camp .box{min-width:0;overflow-wrap:anywhere}''' + CSS + '''</style>''')

# ---------------------------------------------------------------- planner wording + qtabs
rep('<p>Your pool, on the right, holds the ideas your quorum picked on Activity ideas and Campout ideas. Turn off the weeks with no activity, then drag ideas from the pool onto open nights. On a phone, tap an idea, then tap a date.</p>',
    '<p>Your pool holds the ideas your quorum picked on Activity ideas and Campout ideas. It sits beside the calendar on a computer and above it on a phone. Turn off the weeks with no activity, then drag ideas from the pool onto open nights, or tap an idea and then tap a date.</p>')
rep('bp.textContent = `Your pool, on the right, holds the ideas your ${yw ? "age group" : "quorum"} picked on Activity ideas, Combined activities, and Campout ideas. Turn off the weeks with no activity, then drag ideas from the pool onto open nights. On a phone, tap an idea, then tap a date.`;',
    'bp.textContent = `Your pool holds the ideas your ${yw ? "age group" : "quorum"} picked on Activity ideas, Combined activities, and Campout ideas. It sits beside the calendar on a computer and above it on a phone. Turn off the weeks with no activity, then drag ideas from the pool onto open nights, or tap an idea and then tap a date.`;')
rep(': "These are the ideas you picked on Activity ideas, Combined activities, and Campout ideas. Drag them onto dates, or tap one and then tap a date. Anything you don\'t use stays here.";',
    ': "Tap an idea, then tap a date to place it (or drag it onto a date). These are the ideas you picked on Activity ideas, Combined activities, and Campout ideas. Anything you don\'t use stays here.";')
rep('''`<div class="qtabs" role="tablist">${Array.from({length:chunks}, (_,i) => `<button type="button" class="qtab" data-q="${i}" aria-selected="${viewQ === i}">''',
    '''`<div class="qtabs" role="group" aria-label="Months to show">${Array.from({length:chunks}, (_,i) => `<button type="button" class="qtab" data-q="${i}" aria-pressed="${viewQ === i}">''')
rep('''<button type="button" class="qtab" data-q="all" aria-selected="${viewQ === "all"}">''', '''<button type="button" class="qtab" data-q="all" aria-pressed="${viewQ === "all"}">''')

# ---------------------------------------------------------------- data access
rep('const detailOf = id => DETAIL[id] || DETAILW[id] || (String(id).startsWith("x-") ? CX[id.slice(2)] : undefined);',
r'''/* ---------- page write-ups: one small JSON file per page in data/, fetched when the page opens ---------- */
const DET = {}, DET_P = {};
function loadDet(key){
  if (key in DET) return Promise.resolve(DET[key]);
  if (!DET_P[key]) DET_P[key] = fetch(`data/${key.split("/").map(encodeURIComponent).join("/")}.json?v=${DATA_V}`)
    .then(r => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
    .then(j => (DET[key] = j))
    .catch(e => { delete DET_P[key]; throw e; });
  return DET_P[key];
}
const detailOf = id => { id = String(id); return DET[id.startsWith("x-") ? "x/" + id.slice(2) : "a/" + id]; };
const metaOf = id => META[id] || null;
// the data file a route needs, or null
function needKey(h){
  if (h.startsWith("a-")) { const id = h.slice(2); if (!ACT[id] || !META[id]) return null; return id.startsWith("x-") ? "x/" + id.slice(2) : "a/" + id; }
  if (h.startsWith("x-")) return ACT[h] && META[h] ? "x/" + h.slice(2) : null;
  if (h.startsWith("c-")) return CAMPS.some(c => c.id === h.slice(2)) ? "c/" + h.slice(2) : null;
  return null;
}
// start loading a page's file early (hover, touch or focus on its link)
const prefetchHref = href => { const k = href && href.startsWith("#") ? needKey(href.slice(1)) : null; if (k && !(k in DET)) loadDet(k).catch(() => {}); };
// cards that sit on screen for a moment get their (small) file fetched in the background, so opening one is instant
const saveData = () => !!(navigator.connection && (navigator.connection.saveData || /(^|-)2g$/.test(navigator.connection.effectiveType || "")));
let seenIO = null; const seenT = new Map();
function watchCards(){
  if (!("IntersectionObserver" in window) || saveData()) return;
  if (!seenIO) seenIO = new IntersectionObserver(es => es.forEach(e => {
    const a = e.target;
    if (e.isIntersecting) seenT.set(a, setTimeout(() => { prefetchHref(a.getAttribute("href")); seenIO.unobserve(a); }, 800));
    else { clearTimeout(seenT.get(a)); seenT.delete(a); }
  }));
  seenIO.disconnect(); seenT.forEach(clearTimeout); seenT.clear();
  const go = () => app.querySelectorAll('a.cardlink[href^="#a-"],a.cardlink[href^="#x-"]').forEach(a => seenIO.observe(a));
  document.readyState === "complete" ? setTimeout(go, 300) : addEventListener("load", () => setTimeout(go, 300), {once:true});
}
["pointerover", "touchstart", "focusin"].forEach(t => document.addEventListener(t, e => { const a = e.target.closest && e.target.closest('a[href^="#a-"],a[href^="#x-"],a[href^="#c-"]'); if (a) prefetchHref(a.getAttribute("href")); }, {passive:true}));
/* plain-text web addresses in write-ups become links (input is already escaped) */
const URL_RE = /(^|[^@\w.\/-])((?:https?:\/\/(?:(?!&#39;|&quot;|&lt;|&gt;)[^\s<>"'])+)|(?:(?:[a-z0-9-]+\.)+(?:gov|org|com|edu|net|us)(?![a-z0-9-])(?:\/(?:(?!&#39;|&quot;|&lt;|&gt;)[^\s<>"'])*)?))/gi;
function linkify(h){
  return h.replace(URL_RE, (m, pre, u) => {
    let tail = "";
    while (/[.,;:!?)\]]$/.test(u)) { tail = u.slice(-1) + tail; u = u.slice(0, -1); }
    if (/^https?:\/\/\.\.\.|^https?:\/\/$|(^|[\/.])example\.(org|com)\b/i.test(u) || !/[a-z]{2,}\./i.test(u.replace(/^https?:\/\//i, ""))) return m;
    const href = /^https?:/i.test(u) ? u : "https://" + u;
    const label = u.replace(/^https?:\/\//i, "").replace(/^www\./i, "");
    return `${pre}<a href="${href}" target="_blank" rel="noopener">${label.length > 44 ? label.slice(0, 42) + "…" : label}</a>${tail}`;
  });
}
const T = s => linkify(esc(s));''')

# list pages read META, not the full write-up
rep('const isVetted = id => { const d = detailOf(id);', 'const isVetted = id => { const d = metaOf(id);')
rep('const needsReview = id => { const d = detailOf(id);', 'const needsReview = id => { const d = metaOf(id);')
rep('const needsBishop = id => { const d = detailOf(id);', 'const needsBishop = id => { const d = metaOf(id);')
rep('const isDraft = id => { const d = detailOf(id);', 'const isDraft = id => { const d = metaOf(id);')
rep('const fsyOf = id => { const d = detailOf(id);', 'const fsyOf = id => { const d = metaOf(id);')
# no "Vetted" badge: show status only when it needs attention
rep('const statusTag = id => (isVetted(id) ? `<span class="tag vet">✓ Vetted</span>` : needsReview(id)',
    'const statusTag = id => (isVetted(id) ? "" : needsReview(id)')
# FSY tags say what they are
rep('''const fsyTags = id => fsyOf(id).map(t => `<span class="tag fsy" title="${esc("For the Strength of Youth topic " + t.n + ": " + t.title + (t.month ? " (" + t.month + ")" : ""))}">Topic ${esc(t.n)}: ${esc(t.title)}</span>`).join("");''',
    '''const fsyTags = (id, only) => fsyOf(id).filter(t => !only || String(t.n) === String(only)).map(t => `<span class="tag fsy" title="${esc("For the Strength of Youth monthly topic " + t.n + ": " + t.title + (t.month ? " (" + t.month + ")" : ""))}">FSY topic ${esc(t.n)}: ${esc(t.title)}</span>`).join("");''')
rep('''return `<div class="box fsybox"><h2>Monthly topic</h2>${ts.map(t => { const b = yw ? t.become_yw : t.become_ym; return `<div class="fsyi"><p class="fsyt">Topic ${esc(t.n)}:''',
    '''return `<div class="box fsybox"><h2>For the Strength of Youth monthly topic</h2>${ts.map(t => { const b = yw ? t.become_yw : t.become_ym; return `<div class="fsyi"><p class="fsyt">Topic ${esc(t.n)}:''')

# ---------------------------------------------------------------- pool buttons: accessible names, one-line pool bar
rep('''function pbtn(pid, addL, onL){ const p = P(); const on = !!(p && p.has(pid)); const a = addL || "+ Add to pool", o = onL || "✓ In pool"; return `<button type="button" class="pooladd${on ? " on" : ""}" data-pool="${pid}" aria-pressed="${on}"${addL ? ` data-ladd="${esc(a)}" data-lon="${esc(o)}"` : ""}>${on ? o : a}</button>`; }''',
r'''const CAMPREV = Object.fromEntries(Object.entries(CAMPMAP).map(([k, v]) => [v, k]));
const poolName = pid => ACT[pid] ? ACT[pid].n : (SERIES.find(x => x.id === pid) || {}).n || ((CAMPS.find(c => c.id === CAMPREV[pid]) || {}).n) || "";
const vhName = pid => { const n = poolName(pid); return n ? `<span class="vh">: ${esc(n)}</span>` : ""; };
function pbtn(pid, addL, onL){ const p = P(); const on = !!(p && p.has(pid)); const a = addL || "+ Add to pool", o = onL || "✓ In pool"; return `<button type="button" class="pooladd${on ? " on" : ""}" data-pool="${pid}" aria-pressed="${on}"${addL ? ` data-ladd="${esc(a)}" data-lon="${esc(o)}"` : ""}>${esc(on ? o : a)}${vhName(pid)}</button>`; }''')
rep('''function poolBarInner(){
  const p = P(); if (!p) return "Loading your plan…";
  if (p.isSample()) return `<span>You're viewing the example plan. Adding an idea starts your own plan.</span><a class="btn primary" href="#plan">Plan your year →</a>`;
  if (p.isDraft()) return `<span class="pbtext"><span><strong>${p.count()}</strong> idea${p.count() === 1 ? "" : "s"} in your pool</span></span><a class="btn primary" href="#plan">Plan your year →</a>`;
  return `<span class="pbtext"><span>Picking for <strong>${esc(p.label())}</strong> · <strong>${p.count()}</strong> in pool</span></span><a class="btn primary" href="#plan">Plan your year →</a>`;
}
function poolBar(){ return `<ol class="howto"><li><b>Add ideas to your pool</b><span>Tap + Add to pool on anything your ${W().unit} wants to do.</span></li><li><b>Click Plan your year</b><span>Your pool shows up on the right side of the planner.</span></li><li><b>Map out your plan</b><span>Drag ideas onto dates for a quarter, 6 months, or a full year.</span></li></ol><div class="poolbar" id="poolbar">${poolBarInner()}</div>`; }''',
r'''let howOpen = false;
function poolBarInner(){
  const p = P();
  const act = `<span class="pbact"><button type="button" class="linkbtn" data-howto aria-expanded="${howOpen}" aria-controls="howtoSteps">How it works</button><a class="btn primary" href="#plan">Plan your year →</a></span>`;
  if (!p) return `<span class="pbtext"><span>Loading your plan…</span></span>${act}`;
  const n = p.count();
  if (p.isSample()) return `<span class="pbtext"><span>You're viewing the example plan. Adding an idea starts your own plan.</span></span>${act}`;
  if (!n) return `<span class="pbtext"><span>Open any idea for the full plan. Tap <strong>+ Add to pool</strong> on the ones your ${W().unit} wants, then plan your year.</span></span>${act}`;
  if (p.isDraft()) return `<span class="pbtext"><span><strong>${n}</strong> idea${n === 1 ? "" : "s"} in your pool</span></span>${act}`;
  return `<span class="pbtext"><span>Picking for <strong>${esc(p.label())}</strong> · <strong>${n}</strong> in pool</span></span>${act}`;
}
function poolBar(){ return `<div class="poolbar" id="poolbar">${poolBarInner()}</div><ol class="howto" id="howtoSteps"${howOpen ? "" : " hidden"}><li><b>Add ideas to your pool</b><span>Tap + Add to pool on anything your ${W().unit} wants to do.</span></li><li><b>Click Plan your year</b><span>Your pool shows up next to the calendar (above it on a phone).</span></li><li><b>Map out your plan</b><span>Drag ideas onto dates, or tap an idea and then tap a date. Plan a quarter, 6 months, or a full year.</span></li></ol>`; }''')
rep('''document.querySelectorAll("[data-pool]").forEach(b => { const on = !!(p && p.has(b.dataset.pool)); b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); b.textContent = on ? (b.dataset.lon || "✓ In pool") : (b.dataset.ladd || "+ Add to pool"); });''',
    '''document.querySelectorAll("[data-pool]").forEach(b => { const on = !!(p && p.has(b.dataset.pool)); b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); b.innerHTML = esc(on ? (b.dataset.lon || "✓ In pool") : (b.dataset.ladd || "+ Add to pool")) + vhName(b.dataset.pool); });''')
rep('''  const st = e.target.closest("[data-step]"); if (st) { e.preventDefault(); stepAdd(st); }
});''', '''  const st = e.target.closest("[data-step]"); if (st) { e.preventDefault(); stepAdd(st); return; }
  const hw = e.target.closest("[data-howto]"); if (hw) { howOpen = !howOpen; const ol = document.getElementById("howtoSteps"); if (ol) ol.hidden = !howOpen; document.querySelectorAll("[data-howto]").forEach(x => x.setAttribute("aria-expanded", howOpen)); return; }
  const rt = e.target.closest("[data-retry]"); if (rt) { render(curHash.slice(1), "top", false); return; }
});''')

# ---------------------------------------------------------------- home: pins claim
rep('''<p>${CAMPS.length} spots by drive time from South Jordan, with pins, costs, and a new-leader checklist.</p>''',
    '''<p>${CAMPS.length} spots by drive time from South Jordan, with costs, map pins for ${CAMPS.filter(c => c.np).length} of them, and a new-leader checklist.</p>''')

# ---------------------------------------------------------------- Activity ideas page
rep('''function quorum(){
  const chips = [["","All"]].concat(Object.entries(CATS)).map(([k,v]) => `<button type="button" class="chipf" data-cat="${k}" aria-pressed="${qf.cat === k}">${esc(v)}</button>`).join("");
  return `<div class="page${BIG ? " bigscreen" : ""}" id="ideasPage">
  <div><span class="eyebrow">Activity ideas</span><h1 class="h1" style="margin-top:6px">${W().Youth} activity ideas</h1></div>
  <p class="lead">Ideas for regular ${SIDE === "yw" ? "age-group" : "quorum"} nights. Add the ones your ${W().unit} wants to do to your pool for the year planner. Open any card to see what makes it great.</p>
  ${poolBar()}
  <div id="ideaBalance"></div>
  <div class="toolbar">
    <input class="inp" id="qs" type="search" placeholder="Search" aria-label="Search activities" value="${esc(qf.q)}" style="flex:1 1 220px">
    <label class="minechk"><input type="checkbox" id="qmine"${qf.mine ? " checked" : ""}> Only my pool</label>
    <div class="seg" id="qkind" role="group" aria-label="Show">${[["","All"],["single","Singles"],["series","Series"]].map(([k,v]) => `<button type="button" class="chipf" data-kind="${k}" aria-pressed="${qf.kind === k}">${v}</button>`).join("")}</div>
    <button type="button" class="chipf bigbtn" id="qbig" aria-pressed="${BIG}" title="Bigger cards for picking together on a TV">Big screen</button>
    ${SIDE === "ym" ? `<select class="sel" id="qt" aria-label="Focus"><option value="">Any focus</option>${Object.entries(TAGS).map(([k,v]) => `<option value="${k}"${qf.tag === k ? " selected" : ""}>${esc(v)}</option>`).join("")}</select>` : ""}
    ${fsyList().length ? `<select class="sel" id="qtopic" aria-label="Monthly topic"><option value="">All topics</option>${fsyList().map(t => `<option value="${esc(t.n)}"${String(qf.topic) === String(t.n) ? " selected" : ""}>Topic ${esc(t.n)}: ${esc(t.title)}${t.month ? ` (${esc(t.month)})` : ""}</option>`).join("")}</select>` : ""}
    <select class="sel" id="qq" aria-label="${W().Unit}"><option value="">${W().all}</option>${Object.entries(W().groups).map(([k,v]) => `<option value="${k}"${qf.quorum === k ? " selected" : ""}>${esc(v)}${SIDE === "yw" ? ({B:" (12+)",M:" (14+)",G:" (16+)"})[k] : ""}</option>`).join("")}</select>
  </div>
  <div class="toolbar" id="qcats">${chips}</div>
  <div id="qlist"></div></div>`;
}''', r'''let moreOpen = null; // Filters panel: open on wide screens unless the leader closed it
const wide = () => !!(window.matchMedia && matchMedia("(min-width:701px)").matches);
const filterCount = () => [qf.mine, qf.kind, qf.tag, qf.topic, qf.quorum].filter(Boolean).length;
function quorum(){
  const chips = [["","All"]].concat(Object.entries(CATS)).map(([k,v]) => `<button type="button" class="chipf" data-cat="${k}" aria-pressed="${qf.cat === k}">${esc(v)}</button>`).join("");
  const nf = filterCount(), open = wide() || (moreOpen === null ? false : moreOpen);
  return `<div class="page ideas${BIG ? " bigscreen" : ""}" id="ideasPage">
  <div><span class="eyebrow">Activity ideas</span><h1 class="h1" style="margin-top:6px">${W().Youth} activity ideas</h1></div>
  ${poolBar()}
  <div id="ideaBalance"></div>
  <div class="ideactl">
    <div class="toolbar"><input class="inp" id="qs" type="search" placeholder="Search, like sports, cooking or service" aria-label="Search activities" value="${esc(qf.q)}" style="flex:1 1 220px"></div>
    <details class="qmore" id="qmore"${open ? " open" : ""}><summary>Filters<span id="qnf">${nf ? ` (${nf} on)` : ""}</span></summary>
    <div class="toolbar">
      <div class="seg" id="qkind" role="group" aria-label="Show">${[["","All"],["single","One-night"],["series","Series"]].map(([k,v]) => `<button type="button" class="chipf" data-kind="${k}" aria-pressed="${qf.kind === k}">${v}</button>`).join("")}</div>
      <select class="sel" id="qq" aria-label="${W().Unit}"><option value="">${W().all}</option>${Object.entries(W().groups).map(([k,v]) => `<option value="${k}"${qf.quorum === k ? " selected" : ""}>${esc(v)}${SIDE === "yw" ? ({B:" (12+)",M:" (14+)",G:" (16+)"})[k] : ""}</option>`).join("")}</select>
      ${fsyList().length ? `<select class="sel" id="qtopic" aria-label="For the Strength of Youth monthly topic" title="For the Strength of Youth monthly topics"><option value="">Any FSY monthly topic</option>${fsyList().map(t => `<option value="${esc(t.n)}"${String(qf.topic) === String(t.n) ? " selected" : ""}>FSY topic ${esc(t.n)}: ${esc(t.title)}${t.month ? ` (${esc(t.month)})` : ""}</option>`).join("")}</select>` : ""}
      ${SIDE === "ym" ? Object.entries(TAGS).map(([k,v]) => `<button type="button" class="chipf" id="qt" data-tag="${k}" aria-pressed="${qf.tag === k}">${esc(v)}</button>`).join("") : ""}
      <label class="minechk"><input type="checkbox" id="qmine"${qf.mine ? " checked" : ""}> Only my pool</label>
      <button type="button" class="chipf bigbtn" id="qbig" aria-pressed="${BIG}" title="Bigger cards for picking together on a TV">Big screen (TV)</button>
    </div></details>
    <div class="toolbar" id="qcats" role="group" aria-label="Category">${chips}</div>
  </div>
  <div id="qlist"></div></div>`;
}''')

rep('''  const head = `<div class="balhead"><div><h2 style="margin:0">Your mix</h2><p class="balq">"And Jesus increased in wisdom and stature, and in favour with God and man." (Luke 2:52)</p></div><span class="balcount">${items.length} in pool</span></div>`;
  if (items.length < 5) return `<div class="box ideabal">${head}<p style="margin:0;color:var(--muted)">Add at least 5 ideas to your pool to see how balanced your year is. Aim for a strong mix of skills, service, spiritual, physical, and fun nights, and favor activities that check more than one box (marked ★).</p></div>`;
  const {rows, multi} = boxMixRows(items.map(a => a.boxes));
  return `<div class="box ideabal">${head}${rows}<p style="margin:0;font-size:.85rem;color:var(--muted)">Shaded band = suggested range. A night can count in more than one box. ${multi}% of your picks check 2 or more boxes (★).</p></div>`;''',
'''  if (!items.length) return "";
  const sum = `<summary class="balhead"><span><strong>Your mix</strong> <span class="balcount">· ${items.length} in pool</span></span><span class="balmore">${items.length < 5 ? "Check the balance" : "See the balance"}</span></summary>`;
  const quote = `<p class="balq">"And Jesus increased in wisdom and stature, and in favour with God and man." (Luke 2:52)</p>`;
  if (items.length < 5) return `<details class="box ideabal" id="mixBox"${mixOpen ? " open" : ""}>${sum}${quote}<p style="margin:0;color:var(--muted)">Add at least 5 ideas to your pool to see how balanced your year is. Aim for a strong mix of skills, service, spiritual, physical, and fun nights, and favor activities that check more than one box (marked ★).</p></details>`;
  const {rows, multi} = boxMixRows(items.map(a => a.boxes));
  return `<details class="box ideabal" id="mixBox"${mixOpen ? " open" : ""}>${sum}${quote}${rows}<p style="margin:0;font-size:.85rem;color:var(--muted)">Shaded band = suggested range. A night can count in more than one box. ${multi}% of your picks check 2 or more boxes (★).</p></details>`;''')
rep('function renderIdeaBalance(){', '''let mixOpen = false;
document.addEventListener("toggle", e => { if (e.target.id === "mixBox") mixOpen = e.target.open; if (e.target.id === "qmore" && !wide()) moreOpen = e.target.open; }, true);
function renderIdeaBalance(){''')

# cards: cost and length on every card, fewer badges
rep('''function singleCard(a){
  if (BIG) return `<div class="card bigc" style="--cat:var(--c-${a.c})"><a class="cardlink" href="#a-${a.id}"><h3>${esc(a.n)}</h3></a><p class="one">${esc(oneLine(a.sum || a.kick))}</p>${fsyTags(a.id)}${pbtn(a.id)}</div>`;
  return `
    <div class="card" style="--cat:var(--c-${a.c})"><div class="cardtop"><a class="cardlink" href="#a-${a.id}"><h3>${esc(a.n)}</h3></a>${pbtn(a.id)}</div><p>${esc(a.sum || a.kick)}</p>
    <div class="meta">${fsyTags(a.id)}${statusTag(a.id)}<span class="tag" style="color:var(--c-${a.c})">${CATS[a.c]}</span>${boxTags(a)}${ttags(a)}${grpTags(a)}${detailOf(a.id) && detailOf(a.id).ward ? `<span class="tag ward">Done in our ward</span>` : ""}</div></div>`;
}''', r'''const costTxt = c => c ? `About $${c}` : "Little or no cost";
const grpShort = a => { if (a.side === "both") return String(a.q).split("").filter(x => Q2G[x]).map(x => QN[x] + " + " + GN[Q2G[x]]).join(", "); const yw = a.side === "yw", ks = String(yw ? a.g : a.q).split("").filter(x => (yw ? GN : QN)[x]); return ks.length >= 3 ? (yw ? "All age groups" : "All quorums") : ks.map(x => (yw ? GN : QN)[x]).join(", "); };
const cardFacts = a => { const m = metaOf(a.id) || {}; return `<p class="cfacts">${[costTxt(a.cost), m.len, a.side === "both" ? "" : grpShort(a)].filter(Boolean).map(esc).join(" · ")}</p>`; };
const starTag = a => a.boxes.length > 1 ? `<span class="tag star" title="${esc("Counts toward " + a.boxes.map(b => BOXES[b][0]).join(" and "))}">★ ${a.boxes.length} boxes</span>` : "";
function singleCard(a){
  const fs = qf.topic ? fsyTags(a.id, qf.topic) : "";
  if (BIG) return `<div class="card bigc" style="--cat:var(--c-${a.c})"><a class="cardlink" href="#a-${a.id}"><h3>${esc(a.n)}</h3></a><p class="one">${esc(oneLine(a.sum || a.kick))}</p>${cardFacts(a)}${fs}${pbtn(a.id)}</div>`;
  const m = metaOf(a.id) || {};
  return `
    <div class="card" style="--cat:var(--c-${a.c})"><div class="cardtop"><a class="cardlink" href="#a-${a.id}"><h3>${esc(a.n)}</h3></a>${pbtn(a.id)}</div><p>${esc(a.sum || a.kick)}</p>${cardFacts(a)}
    <div class="meta"><span class="tag" style="color:var(--c-${a.c})">${CATS[a.c]}</span>${starTag(a)}${statusTag(a.id)}${m.ward ? `<span class="tag ward">Done in our ward</span>` : ""}${fs}</div></div>`;
}
/* search: names, summaries, category, boxes, focus tags, groups, plus common synonyms */
const SYN = (() => { const m = {}; [
  ["sport","sports","basketball","volleyball","soccer","football","baseball","softball","pickleball","dodgeball","frisbee","tennis","athletic","tournament","physical"],
  ["fitness","exercise","workout","running","5k","physical"],
  ["cook","cooking","food","meal","recipe","kitchen","bake","baking","bread","dutch oven","grill","chef"],
  ["camp","camping","campout","overnight","tent"],
  ["hike","hiking","trail","backpack","backpacking"],
  ["money","budget","budgeting","finance","finances","paycheck","credit","bank","saving"],
  ["job","jobs","career","careers","resume","interview"],
  ["service","serve","volunteer","justserve"],
  ["spiritual","gospel","scripture","testimony","temple","prayer","priesthood","faith"],
  ["craft","crafts","sew","sewing","paint","woodwork","leather","make"],
  ["fix","repair","repairs","maintenance","handy","tools"],
  ["car","cars","auto","tire","tires","vehicle","driving","driver"],
  ["emergency","first aid","disaster","72-hour","preparedness","cpr"],
  ["science","stem","engineering","robot","robotics","coding","code","computer","tech","technology","astronomy","rocket"],
  ["music","sing","singing","choir","hymn","instrument"],
  ["swim","swimming","boat","boating","canoe","kayak","paddleboard","raft","rafting"],
  ["fish","fishing","fly tying"],
  ["snow","winter","ski","skiing","sled","sledding","snowshoe","ice"],
  ["shoot","shooting","archery","marksmanship","rifle"],
  ["dance","dancing"],
  ["family history","genealogy","familysearch","ancestor","ancestors"],
  ["mission","missionary"]
].forEach(g => g.forEach(w => { m[w] = (m[w] || []).concat(g); })); return m; })();
const stemW = w => (w.length > 4 ? w.replace(/(ing|es|s)$/, "") : w.replace(/s$/, ""));
const reEsc = x => x.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const atWord = (hay, w) => new RegExp("(^|[^a-z0-9])" + reEsc(w)).test(hay);
function textMatch(hay, q){
  if (!q || hay.includes(q)) return true;
  const words = q.split(/\s+/).filter(Boolean);
  return words.every(t => { if (hay.includes(t)) return true; const st = stemW(t); if (st.length >= 3 && atWord(hay, st)) return true; const syn = SYN[t] || SYN[st]; return !!(syn && syn.some(x => atWord(hay, x))); });
}
const HAY = {};
const grpNames = a => (a.side === "yw" ? a.g.split("").map(x => GN[x]) : String(a.q).split("").map(x => QN[x])).filter(Boolean).join(" ");
const hayOf = a => { const k = SIDE + "|" + a.id; return HAY[k] || (HAY[k] = [a.n, a.sum, a.kick, CATS[a.c] || "", a.boxes.map(b => BOXES[b][0]).join(" "), a.tags.map(t => TAGS[t] || "").join(" "), grpNames(a)].join(" ").toLowerCase()); };''')
rep('''&& (!q || (a.n + " " + a.sum + " " + a.kick).toLowerCase().includes(q)) && hasTp(a.id));''', '''&& textMatch(hayOf(a), q) && hasTp(a.id));''')
rep('''    (!q || (s.n + " " + s.steps.join(" ") + " " + (s.note || "")).toLowerCase().includes(q)) &&''',
    '''    textMatch((s.n + " " + s.steps.join(" ") + " " + (s.note || "") + " " + (CATS[c] || "") + " series multi-week").toLowerCase(), q) &&''')
rep('''const emptyTxt = qf.mine ? "Nothing in your pool matches yet. Uncheck “Only my pool” to browse everything." : qf.kind === "series" && qf.tag ? "Series aren't tagged by focus yet. Pick Any focus to see them." : qf.topic ? "Nothing here is tagged with that monthly topic yet. Pick All topics or clear the other filters." : "Nothing matches. Clear the search or pick another category.";''',
    '''const emptyTxt = qf.mine ? "Nothing in your pool matches yet. Uncheck “Only my pool” to browse everything." : qf.kind === "series" && qf.tag ? "Series aren't tagged as Mission & life prep yet. Turn that filter off to see them." : qf.topic ? "Nothing here is tagged with that FSY monthly topic yet. Pick Any FSY monthly topic or clear the other filters." : q ? `Nothing matches “${qf.q.trim()}”. Try a broader word like sports, cooking or service, or pick a category above.` : "Nothing matches. Clear the search or pick another category.";''')
rep('''  document.getElementById("qlist").innerHTML = `<p class="count">${countTxt}</p>''', '''  const nfEl = document.getElementById("qnf"); if (nfEl) { const nf = filterCount(); nfEl.textContent = nf ? ` (${nf} on)` : ""; }
  setTimeout(watchCards, 0);
  document.getElementById("qlist").innerHTML = `<p class="count" role="status">${countTxt}</p>''')
rep('''  const qtSel = document.getElementById("qt"); if (qtSel) qtSel.addEventListener("change", e => { qf.tag = e.target.value; quorumList(); });''',
    '''  const qtBtn = document.getElementById("qt"); if (qtBtn) qtBtn.addEventListener("click", e => { qf.tag = qf.tag === e.currentTarget.dataset.tag ? "" : e.currentTarget.dataset.tag; e.currentTarget.setAttribute("aria-pressed", qf.tag === e.currentTarget.dataset.tag); quorumList(); });''')

# combined cards: cost and length line, no Vetted badge
rep('''<p><strong style="color:var(--fg)">Kick it up:</strong> ${esc(a.kick)}</p><div class="meta">${statusTag(a.id)}${pairTags(a.q)}<span class="tag">${money(a.cost)}</span></div></div>`; }).join("")}</div></div>`;''',
    '''<p><strong style="color:var(--fg)">Kick it up:</strong> ${esc(a.kick)}</p>${cardFacts(a)}<div class="meta">${statusTag(a.id)}${pairTags(a.q)}</div></div>`; }).join("")}</div></div>`;''')

# ---------------------------------------------------------------- activity page
act_start = s.index('function activity(id){')
act_end = s.index('function combined(){')
A_ = s[act_start:act_end]
A_ = A_.replace('esc(', 'T(')
for a_, b_ in [('T(s[1])', 'esc(s[1])'), ('T(s[0])', 'esc(s[0])'), ('T(((PHOTO_ALT[id] || [])[i]) || "Photo from " + a.n)', 'esc(((PHOTO_ALT[id] || [])[i]) || "Photo from " + a.n)'),
               ('T(d.where.label)', 'esc(d.where.label)'), ('T(a.n)', 'esc(a.n)'), ('T(a.sum)', 'esc(a.sum)')]:
    assert a_ in A_, a_
    A_ = A_.replace(a_, b_)
def repA(old, new):
    global A_
    assert A_.count(old) == 1, old
    A_ = A_.replace(old, new)
repA('''  const crumb = cx ? `<a href="#combined">Combined activities</a> / With the ${W().other}` : `<a href="#ideas">Activity ideas</a> / ${CATS[a.c]}`;''',
     '''  const crumb = backLink(cx ? "#combined" : "#ideas") + (cx ? `<span class="crumbcat">With the ${W().other}</span>` : `<span class="crumbcat">${CATS[a.c]}</span>`);''')
repA('''  <div class="crumb">${crumb}</div>
  <div><h1 class="h1">${esc(a.n)}</h1>''', '''  <nav class="crumb" aria-label="Breadcrumb">${crumb}</nav>
  <div><h1 class="h1">${esc(a.n)}</h1>''')
repA('''${statusTag(a.id)}${boxTags(a)}</div></div>
  <div class="detail">''', '''${statusTag(a.id)}${boxTags(a)}</div></div>
  ${quickBar(a, d)}
  <div class="detail">''')
repA('''      <div class="box"><h2>Photos</h2>${d.photos && d.photos.length ? `<div class="photos">${d.photos.map((ph, i) => `<img src="${ph}" alt="${esc(((PHOTO_ALT[id] || [])[i]) || "Photo from " + a.n)}">`).join("")}</div>` : `<p class="empty" style="margin:0">No photos yet. <a href="#submit">Send pictures</a> from when your ward ran this and they'll go here.</p>`}</div>''',
     '''      ${d.photos && d.photos.length ? `<div class="box"><h2>Photos</h2><div class="photos">${d.photos.map((ph, i) => `<img src="${ph}" alt="${esc(((PHOTO_ALT[id] || [])[i]) || "Photo from " + a.n)}" loading="lazy" decoding="async"${ph === "img/quarry.webp" ? ' width="__W__" height="__H__"' : ""}>`).join("")}</div><p class="photoline">Have another photo of this activity? <a href="#submit">Send it</a>.</p></div>` : `<p class="photoline">Have a photo of this activity? <a href="#submit">Send it</a>.</p>`}'''.replace('__W__', str(W0)).replace('__H__', str(H0)))
s = s[:act_start] + r'''/* "← Back to ideas": goes back in history (keeping your place in the list) when that is where you came from */
const BACKTXT = {"#ideas":"← Back to ideas","#combined":"← Back to combined activities","#campouts":"← Back to campout ideas"};
const backLink = href => `<a class="backlink" href="${href}" data-back>${BACKTXT[href]}</a>`;
function quickBar(a, d){
  const m = metaOf(a.id) || {};
  const len = d && d.length ? d.length : m.len;
  return `<div class="quick"><p>${[money(a.cost).replace(/^./, c => c.toUpperCase()), len, grpShort(a)].filter(Boolean).map(esc).join(" · ")}</p>${pbtn(a.id)}</div>`;
}
''' + A_ + s[act_end:]

# ---------------------------------------------------------------- campout page
c_start = s.index('function campDetail(id){')
c_end = s.index('function series(){')
C_ = s[c_start:c_end]
C_ = C_.replace('esc(', 'T(')
for a_, b_ in [('T(p.c)', 'esc(p.c)'), ('T(x[1])', 'esc(x[1])'), ('T(x[0])', 'esc(x[0])'), ('T(p.u)', 'esc(p.u)'), ('T(p[0])', 'esc(p[0])'), ('T(c.n)', 'esc(c.n)'), ('T(p.a)', 'esc(p.a)'), ('T(p.l)', 'esc(p.l)'), ('T(d.n)', 'esc(d.n)')]:
    assert a_ in C_, a_
    C_ = C_.replace(a_, b_)
def repC(old, new):
    global C_
    assert C_.count(old) == 1, old
    C_ = C_.replace(old, new)
repC('''  const c = CAMPS.find(x => x.id === id); if (!c) return notFound();''',
     '''  const c0 = CAMPS.find(x => x.id === id); if (!c0) return notFound();
  const c = Object.assign({}, c0, DET["c/" + id] || {});''')
repC('''  <div class="crumb"><a href="#campouts">Campout ideas</a> / ${c.track === "new" ? "Reservable" : "First come"}</div>''',
     '''  <nav class="crumb" aria-label="Breadcrumb">${backLink("#campouts")}<span class="crumbcat">${c.track === "new" ? "Reservable" : "First come"}</span></nav>''')
repC('''  ${c.stop ? `<div class="box safety">''', '''  <div class="quick"><p>${[c.drive + " Friday drive", c.cost].map(esc).join(" · ")}</p>${pbtn(CAMPMAP[c.id])}</div>
  ${c.stop ? `<div class="box safety">''')
s = s[:c_start] + C_ + s[c_end:]

# camping list + leaders: plain-text sites become links
rep('<li>Check fire restrictions that week (utahfireinfo.gov)</li>', '<li>Check fire restrictions that week (<a href="https://utahfireinfo.gov" target="_blank" rel="noopener">utahfireinfo.gov</a>)</li>')
rep('<li>Church camp reservations: camping.ChurchofJesusChrist.org (', '<li>Church camp reservations: <a href="https://camping.churchofjesuschrist.org" target="_blank" rel="noopener">camping.ChurchofJesusChrist.org</a> (')

# ---------------------------------------------------------------- router
old_router = s[s.index('/* ---------- router ---------- */'):s.index('function wireQuorum(){')]
new_router = r'''/* ---------- router ---------- */
// Scroll: Back/Forward returns you to where you were on that page; a fresh click starts at the top.
let curHash = null, prevHash = null, firstRoute = true, navTo = null, navAt = 0;
const SCROLL = {};
try { history.scrollRestoration = "manual"; } catch (e) {}
const markNav = href => { navTo = href; navAt = Date.now(); };
document.addEventListener("click", e => { const a = e.target.closest && e.target.closest('a[href^="#"]'); if (a && !a.classList.contains("skip")) markNav(a.getAttribute("href")); }, true);
document.addEventListener("click", e => {
  const b = e.target.closest("a[data-back]"); if (!b) return;
  if (prevHash === b.getAttribute("href")) { e.preventDefault(); navTo = null; history.back(); }
});
const navKey = h => (h === "home" || !h) ? "home" : (h === "ideas" || h === "quorum" || h.startsWith("a-")) ? "ideas" : (h === "campouts" || h === "camping" || h.startsWith("c-")) ? "campouts" : h.startsWith("x-") ? "combined" : h;
const setNavCurrent = key => document.querySelectorAll("#links a[data-r]").forEach(a => a.setAttribute("aria-current", a.dataset.r === key ? "page" : "false"));
function route(){
  const h = (location.hash || "#home").slice(1);
  const first = firstRoute, fresh = first || (navTo === "#" + h && Date.now() - navAt < 3000);
  navTo = null; firstRoute = false;
  if (curHash !== null && curHash !== "#" + h) { SCROLL[curHash] = window.scrollY; prevHash = curHash; }
  curHash = "#" + h;
  render(h, fresh ? "top" : "restore", first);
}
function loadingPage(h, failed){
  let back = "#ideas", name = "", sub = "", qb = "";
  if (h.startsWith("c-")) { const c = CAMPS.find(x => x.id === h.slice(2)); back = "#campouts"; name = c ? c.n : ""; }
  else { const a = ACT[h.startsWith("x-") ? h : h.slice(2)]; if (a) { back = a.side === "both" ? "#combined" : "#ideas"; name = a.n; sub = a.sum; qb = quickBar(a, null); } }
  return `<div class="page">
  <nav class="crumb" aria-label="Breadcrumb">${backLink(back)}</nav>
  <div><h1 class="h1">${esc(name)}</h1>${sub ? `<p class="lead" style="margin-top:10px">${esc(sub)}</p>` : ""}</div>
  ${qb}
  ${failed ? `<div class="box safety" role="alert"><h2>This page didn't load</h2><p style="margin:0">Check your connection, then try again.</p><div><button type="button" class="btn primary" data-retry>Try again</button></div></div>` : `<p class="loading" role="status">Loading the full plan…</p>`}
  </div>`;
}
function render(h, mode, first){
  const nav = document.getElementById("nav"); if (nav && nav.classList.contains("open")) setMenu(false);
  const isPlan = h === "plan" || /^(plan|view)=/.test(h);
  document.getElementById("planner").hidden = !isPlan; app.hidden = isPlan;
  if (isPlan) { setNavCurrent("plan"); const st = document.getElementById("siteToast"); if (st) st.hidden = true; settle(h, mode, first); return; }
  if (h.startsWith("a-")) { const t = ACT[h.slice(2)]; if (t && t.side !== "both" && t.side !== SIDE) { const tw = typeof twinOf === "function" ? twinOf(t, SIDE) : null; if (tw) { history.replaceState(null, "", "#a-" + tw.id); curHash = "#a-" + tw.id; return render("a-" + tw.id, mode, first); } setSide(t.side, false); } }
  const need = needKey(h);
  if (need && !(need in DET)) {
    app.innerHTML = loadingPage(h, false);
    setNavCurrent(navKey(h));
    settle(h, "top", first);
    loadDet(need).then(() => { if (curHash === "#" + h) render(h, mode, first); }, () => { if (curHash === "#" + h) { app.innerHTML = loadingPage(h, true); } });
    return;
  }
  let html;
  if (h === "home" || !h) html = home();
  else if (h === "ideas" || h === "quorum") html = quorum();
  else if (h.startsWith("a-")) html = activity(h.slice(2));
  else if (h === "combined") html = combined();
  else if (h === "campouts" || h === "camping") html = camping();
  else if (h.startsWith("x-")) html = activity(h);
  else if (h.startsWith("c-")) html = campDetail(h.slice(2));
  else if (h === "money") html = moneyPage();
  else if (h === "series") html = series();
  else if (h === "leaders") html = leaders();
  else if (h === "privacy") html = privacy();
  else if (h === "submit") html = submit();
  else html = notFound();
  app.innerHTML = html;
  setNavCurrent(navKey(h));
  if (h === "ideas" || h === "quorum") wireQuorum();
  if (h === "submit") wireSubmit();
  if (h === "money") wireMoney();
  if (h === "combined") watchCards();
  settle(h, mode, first);
}
// scroll (top, or back to the saved spot) and move keyboard focus to the new page's heading
function settle(h, mode, first){
  window.scrollTo(0, mode === "restore" ? (SCROLL["#" + h] || 0) : 0);
  app.querySelectorAll(".tblwrap").forEach(t => { t.tabIndex = 0; t.setAttribute("role", "region"); t.setAttribute("aria-label", "Table (scrolls sideways on small screens)"); });
  if (first) return;
  const t = (h === "plan" || /^(plan|view)=/.test(h)) ? document.querySelector("#planner h1") : app.querySelector("h1");
  if (t) { t.tabIndex = -1; t.focus({preventScroll:true}); }
}
/* phones: Menu button opens the nav links */
function setMenu(open){
  const nav = document.getElementById("nav"), b = document.getElementById("menuBtn"); if (!nav || !b) return;
  nav.classList.toggle("open", open); b.setAttribute("aria-expanded", String(open));
}
document.addEventListener("click", e => {
  if (e.target.closest("#menuBtn")) { setMenu(!document.getElementById("nav").classList.contains("open")); return; }
  const nav = document.getElementById("nav");
  if (nav && nav.classList.contains("open") && !e.target.closest("#nav")) setMenu(false);
});
document.addEventListener("keydown", e => { if (e.key === "Escape") { const nav = document.getElementById("nav"); if (nav && nav.classList.contains("open")) { setMenu(false); document.getElementById("menuBtn").focus(); } } });
/* skip link: hash routing, so focus the page heading instead of changing the URL */
document.addEventListener("click", e => {
  const sk = e.target.closest("a.skip"); if (!sk) return;
  e.preventDefault();
  const t = (app.hidden ? document.querySelector("#planner h1") : app.querySelector("h1")) || app;
  t.tabIndex = -1; t.focus();
});
'''
s = s.replace(old_router, new_router)
assert s.count('function render(h, mode, first)') == 1

# filters panel follows screen width
rep('''function wireQuorum(){
  quorumList();''', '''function wireQuorum(){
  quorumList();
  const qm = document.getElementById("qmore");
  if (qm && window.matchMedia && !wireQuorum._mq) { wireQuorum._mq = matchMedia("(min-width:701px)"); const f = () => { const d = document.getElementById("qmore"); if (d) d.open = wide() || !!moreOpen; }; wireQuorum._mq.addEventListener ? wireQuorum._mq.addEventListener("change", f) : wireQuorum._mq.addListener(f); }''')

# side switch: programmatic hash change is a fresh navigation
rep('''      setSide(s, false);
      if (location.hash === target) route(); else location.hash = target;''', '''      setSide(s, false);
      markNav(target);
      if (location.hash === target) route(); else location.hash = target;''')

# prefetch: nothing big to prefetch any more; nothing else needed

open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(s)
# activity names for the private /tracker page (ids exactly as the planner stores them)
src0 = open(SRC_FILE, encoding='utf-8').read()
NAMES = {}
def nm(i, n, side):
    if not ID_OK.match(i): sys.exit('bad id ' + i)
    NAMES[i] = {'n': n, 'side': side}
_i = src0.index('const RAW = ['); _blk = src0[_i:src0.index('];', _i)]
for i, n, c in re.findall(r'\["([^"]+)","((?:[^"\\]|\\.)*)","(\w+)"', _blk):
    nm(i, json.loads('"' + n + '"'), 'both' if c == 'cp' and i != 'c_apcamp' else 'ym')
_i = src0.index('const SERIES = [\n'); 
for i, n in re.findall(r'id:"(\w+)",n:"([^"]+)"', src0[_i:src0.index('];', _i)]): nm(i, n, 'both')
for x in data('SERIES'): nm(x['id'], x['n'], x.get('side') or 'both')
for r in data('A'): nm(r[0], r[1], 'ym')
for r in data('AW'): nm(r[0], r[1], 'yw')
for r in data('COMBINED'): nm('x-' + r[0], r[1], 'both')
nm('c_ywcamp', 'Young Women camp', 'yw')
assert len(NAMES) > 300, len(NAMES)
open(os.path.join(OUT, 'data/names.json'), 'w', encoding='utf-8').write(dump(NAMES))
# Pages Functions run only on these paths; everything else is served as a static file (free, no Function call)
open(os.path.join(OUT, '_routes.json'), 'w').write(json.dumps({"version": 1, "include": ["/api/*", "/p/*", "/v/*", "/tracker"], "exclude": []}, indent=2) + "\n")
# Cloudflare Pages headers: data files keep Pages' default (revalidate every time) so a hand edit is never served stale
open(os.path.join(OUT, '_headers'), 'w').write('''/img/*
  Cache-Control: public, max-age=86400
''')
print('ok', 'index.html', len(s.encode()), 'files', len(files), 'DATA_V', DATA_V, 'quarry', W0, H0)
