import os, re, shutil, html, json, base64
from urllib.parse import quote
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

ROOT = "sequences"
serie = html.escape(os.environ.get("SERIE", "Stills"))
PASSWORD = os.environ.get("SITE_PASSWORD", "")
ITER = 200000
exts = (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff")

# (numéro d'épisode, première séquence, dernière séquence)
EPISODES = [
    (1, 1, 26),
    (2, 27, 57),
    (3, 58, 75),
    (4, 76, 96),
    (5, 97, 116),
    (6, 117, 139),
    (7, 140, 161),
    (8, 162, 179),
    (9, 180, 201),
    (10, 202, 220),
    (11, 221, 237),
    (12, 238, 253),
    (13, 254, 265),
    (14, 266, 281),
    (15, 282, 295),
    (16, 296, 309),
    (17, 310, 324),
    (18, 325, 340),
    (19, 341, 354),
    (20, 355, 370),
]
RANGES = {ep: (a, b) for ep, a, b in EPISODES}

# Séquences à ranger dans un dossier à part : numéro -> nom du dossier
SPECIAL_SEQ = {0: "TEASER", 1000: "SAMIRA"}
# Ordre d'affichage des dossiers spéciaux sur l'accueil
SPECIAL_ORDER = ["TEASER", "SAMIRA", "SANS_CLAP"]

def natural(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]

def folder_key(name):
    return natural(name)

def special_key(name):
    i = SPECIAL_ORDER.index(name) if name in SPECIAL_ORDER else len(SPECIAL_ORDER)
    return (i, natural(name))

def label(name):
    return html.escape(name.replace("_", " "))

def short(name):
    if name.upper().startswith("SEQ_"):
        return html.escape(name[4:])
    words = [w for w in name.split("_") if w]
    if len(words) > 1:
        return html.escape("".join(w[0] for w in words).upper())
    return html.escape(name[:2].upper())

def display(folder):
    m = re.match(r"^SEQ_(\d+)", folder, re.I)
    if m:
        n = int(m.group(1))
        if n in SPECIAL_SEQ:
            return SPECIAL_SEQ[n]
    return folder

def episode_of(name):
    m = re.match(r"^SEQ_(\d+)", name, re.I)
    if not m:
        return None
    n = int(m.group(1))
    for ep, a, b in EPISODES:
        if a <= n <= b:
            return ep
    return 0

def edir(ep):
    return f"EP_{ep:02d}" if ep else "AUTRES"

def elabel(ep):
    return f"ÉPISODE {ep:02d}" if ep else "AUTRES SÉQUENCES"

def encrypt(text):
    salt = os.urandom(16)
    iv = os.urandom(12)
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER)
    key = kdf.derive(PASSWORD.encode())
    ct = AESGCM(key).encrypt(iv, text.encode("utf-8"), None)
    b = lambda x: base64.b64encode(x).decode()
    return {"s": b(salt), "i": b(iv), "c": b(ct), "n": ITER}

CSS = """
body{font-family:system-ui,sans-serif;background:#111;color:#eee;margin:0;padding:24px}
h1{margin:0 0 24px}
a{color:#aaa;text-decoration:none}
.back{display:inline-block;margin-bottom:16px;color:#ccc;font-size:14px}
.back:hover{color:#fff}
small{color:#888;font-weight:normal;font-size:14px}
.home{padding-right:38px}
.guidelink{display:inline-block;margin:-12px 0 20px;color:#8ab4ff;font-size:14px}
.folders{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:16px}
.folder{background:#1a1a1a;border-radius:8px;overflow:hidden;display:block;color:#eee}
.folder:hover{background:#242424}
.folder img{width:100%;aspect-ratio:16/9;object-fit:cover;display:block}
.folder .info{padding:10px 12px}
.folder .name{font-weight:600;font-size:16px;display:block}
.folder .count{color:#888;font-size:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}
.grid a{font-size:12px;cursor:zoom-in}
.grid img{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:4px;display:block}
.gsearch{position:sticky;top:0;background:#111;padding:8px 0 12px;z-index:5}
.gsearch input{width:100%;max-width:260px;box-sizing:border-box;padding:12px;font-size:16px;
    border-radius:6px;border:1px solid #333;background:#1a1a1a;color:#eee;outline:none}
.gsearch input:focus{border-color:#666}
#gres{margin-top:8px;font-size:14px;color:#8ab4ff;min-height:20px}
.epb{margin-bottom:26px}
.epb h2{font-size:18px;margin:0 0 10px}
.epb h2 a{color:#eee}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{min-width:40px;box-sizing:border-box;text-align:center;padding:7px 9px;border-radius:6px;
    background:#2a2a2a;color:#eee;font-size:13px}
a.chip:hover{background:#3a3a3a}
.chip.off{background:#161616;color:#555}
.chip.hit{outline:2px solid #2f6feb;background:#1d3a6e;color:#fff}
#lb{display:none;position:fixed;inset:0;background:rgba(0,0,0,.95);z-index:100;
    align-items:center;justify-content:center;flex-direction:column;touch-action:pan-y}
#lb.open{display:flex}
#lb img{max-width:96vw;max-height:84vh;object-fit:contain;user-select:none}
#lb .cap{color:#ccc;font-size:13px;margin-top:12px;text-align:center;padding:0 16px}
#lb button{position:absolute;background:none;border:none;color:#fff;cursor:pointer;
    font-size:44px;line-height:1;padding:16px;opacity:.7}
#lb button:hover{opacity:1}
#lb .prev{left:4px;top:50%;transform:translateY(-50%)}
#lb .next{right:4px;top:50%;transform:translateY(-50%)}
#lb .close{right:8px;top:4px;font-size:36px}
#rail{position:fixed;right:3px;top:50%;transform:translateY(-50%);width:32px;
    display:flex;flex-direction:column;align-items:center;padding:6px 0;
    background:rgba(40,40,40,.65);border-radius:16px;z-index:50;
    touch-action:none;user-select:none;-webkit-user-select:none;cursor:pointer}
#rail span{flex:1;min-height:0;width:100%;display:flex;align-items:center;justify-content:center;
    font-size:11px;color:#999;overflow:hidden;white-space:nowrap}
#rail span.act{color:#fff;font-weight:700}
#bubble{position:fixed;right:52px;top:50%;transform:translateY(-50%);min-width:90px;
    padding:12px 18px;border-radius:12px;background:rgba(0,0,0,.88);color:#fff;
    font-size:26px;font-weight:700;text-align:center;opacity:0;pointer-events:none;
    transition:opacity .15s;z-index:60}
#bubble.on{opacity:1}
@media (hover:hover) and (pointer:fine){
  #rail,#bubble{display:none}
  .home{padding-right:0}
}
#gate{position:fixed;inset:0;display:none;align-items:center;justify-content:center}
#gate form{position:relative;display:inline-block}
#gate input{width:240px;box-sizing:border-box;padding:12px 44px;font-size:16px;text-align:center;
    border-radius:6px;border:1px solid #333;background:#1a1a1a;color:#eee;outline:none}
#gate input:focus{border-color:#666}
#gate input.bad{border-color:#f85149}
#gate button{position:absolute;right:2px;top:0;bottom:0;width:42px;background:none;border:none;
    color:#888;font-size:22px;cursor:pointer}
#gate button:hover{color:#ddd}
"""

LIGHTBOX_HTML = (
    '<div id="lb"><button class="close" aria-label="Fermer">&times;</button>'
    '<button class="prev" aria-label="Précédent">&#8249;</button>'
    '<img id="lb-img" alt="">'
    '<button class="next" aria-label="Suivant">&#8250;</button>'
    '<div class="cap" id="lb-cap"></div></div>'
)

SHELL = """<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<link rel="icon" href="data:,">
<title>%%TITLE%%</title><style>%%CSS%%</style></head><body>
<div id="gate"><form id="f"><input type="password" id="pw" autocomplete="current-password" aria-label="Mot de passe" enterkeyhint="go"><button type="submit" aria-label="Valider">&rarr;</button></form></div>
<div id="app">%%BODY%%</div>
<script>
var D = %%DATA%%;
var app = document.getElementById('app');
var gate = document.getElementById('gate');
var pw = document.getElementById('pw');

function b64(s){ return Uint8Array.from(atob(s), function(c){ return c.charCodeAt(0); }); }

async function dec(p){
  var enc = new TextEncoder();
  var km = await crypto.subtle.importKey('raw', enc.encode(p), 'PBKDF2', false, ['deriveKey']);
  var key = await crypto.subtle.deriveKey(
    {name:'PBKDF2', salt:b64(D.s), iterations:D.n, hash:'SHA-256'},
    km, {name:'AES-GCM', length:256}, false, ['decrypt']);
  var pt = await crypto.subtle.decrypt({name:'AES-GCM', iv:b64(D.i)}, key, b64(D.c));
  return JSON.parse(new TextDecoder().decode(pt));
}

function initLb(){
  var links = Array.prototype.slice.call(app.querySelectorAll('.grid a'));
  var lb = app.querySelector('#lb');
  if (!links.length || !lb) return;
  var img = lb.querySelector('#lb-img');
  var cap = lb.querySelector('#lb-cap');
  var cur = 0;
  function show(i){
    cur = (i + links.length) % links.length;
    img.src = links[cur].getAttribute('href');
    cap.textContent = links[cur].getAttribute('data-name') + '  —  ' + (cur + 1) + ' / ' + links.length;
    var n = new Image(); n.src = links[(cur + 1) % links.length].getAttribute('href');
    var p = new Image(); p.src = links[(cur - 1 + links.length) % links.length].getAttribute('href');
  }
  function open(i){ show(i); lb.classList.add('open'); document.body.style.overflow = 'hidden'; }
  function close(){ lb.classList.remove('open'); document.body.style.overflow = ''; img.src = ''; }
  links.forEach(function(a, i){
    a.addEventListener('click', function(e){ e.preventDefault(); open(i); });
  });
  lb.querySelector('.close').addEventListener('click', close);
  lb.querySelector('.prev').addEventListener('click', function(e){ e.stopPropagation(); show(cur - 1); });
  lb.querySelector('.next').addEventListener('click', function(e){ e.stopPropagation(); show(cur + 1); });
  lb.addEventListener('click', function(e){ if (e.target === lb) close(); });
  document.addEventListener('keydown', function(e){
    if (!lb.classList.contains('open')) return;
    if (e.key === 'Escape') close();
    else if (e.key === 'ArrowLeft') show(cur - 1);
    else if (e.key === 'ArrowRight') show(cur + 1);
  });
  var x0 = null;
  lb.addEventListener('touchstart', function(e){ x0 = e.touches[0].clientX; }, {passive:true});
  lb.addEventListener('touchend', function(e){
    if (x0 === null) return;
    var dx = e.changedTouches[0].clientX - x0;
    if (Math.abs(dx) > 50) show(dx < 0 ? cur + 1 : cur - 1);
    x0 = null;
  });
}

function initRail(){
  var rail = app.querySelector('#rail');
  var bubble = app.querySelector('#bubble');
  if (!rail || !bubble) return;
  var items = Array.prototype.slice.call(rail.querySelectorAll('span'));
  var tiles = items.map(function(s){ return document.getElementById(s.getAttribute('data-t')); });
  var active = false, last = -1, step = 1;

  function layout(){
    var h = rail.clientHeight / items.length;
    step = Math.max(1, Math.ceil(16 / h));
    items.forEach(function(s, k){
      s.style.visibility = (k % step === 0) ? 'visible' : 'hidden';
    });
  }
  function mark(i){
    var m = Math.floor(i / step) * step;
    items.forEach(function(s, k){ s.classList.toggle('act', k === m); });
  }
  function idx(y){
    var r = rail.getBoundingClientRect();
    var i = Math.floor((y - r.top) / r.height * items.length);
    return Math.max(0, Math.min(items.length - 1, i));
  }
  function move(y){
    var i = idx(y);
    bubble.style.top = Math.max(40, Math.min(window.innerHeight - 40, y)) + 'px';
    bubble.style.transform = 'translateY(-50%)';
    if (i !== last) {
      last = i;
      var t = tiles[i];
      if (t) window.scrollTo(0, t.getBoundingClientRect().top + window.pageYOffset - 16);
      bubble.textContent = items[i].getAttribute('data-full');
      mark(i);
    }
    bubble.classList.add('on');
  }
  function end(){ active = false; last = -1; bubble.classList.remove('on'); }

  rail.addEventListener('pointerdown', function(e){
    active = true;
    try { rail.setPointerCapture(e.pointerId); } catch(err) {}
    move(e.clientY);
    e.preventDefault();
  });
  rail.addEventListener('pointermove', function(e){ if (active) move(e.clientY); });
  rail.addEventListener('pointerup', end);
  rail.addEventListener('pointercancel', end);

  var ticking = false;
  function onScroll(){
    if (ticking || active) return;
    ticking = true;
    requestAnimationFrame(function(){
      var cur = 0;
      for (var k = 0; k < tiles.length; k++) {
        if (tiles[k] && tiles[k].getBoundingClientRect().top <= 140) cur = k;
      }
      mark(cur);
      ticking = false;
    });
  }
  window.addEventListener('scroll', onScroll, {passive:true});
  window.addEventListener('resize', function(){ layout(); onScroll(); });
  layout();
  onScroll();
}

function initGuide(){
  var gq = app.querySelector('#gq');
  if (!gq) return;
  var res = app.querySelector('#gres');
  var chips = Array.prototype.slice.call(app.querySelectorAll('.chip'));
  function run(){
    chips.forEach(function(c){ c.classList.remove('hit'); });
    var v = gq.value.replace(/[^0-9]/g, '');
    if (v === '') { res.textContent = ''; return; }
    var n = String(parseInt(v, 10));
    var m = chips.filter(function(c){ return c.getAttribute('data-n') === n; });
    if (!m.length) { res.textContent = 'Séquence ' + n + ' : aucun épisode dans la liste.'; return; }
    m.forEach(function(c){ c.classList.add('hit'); });
    var off = m[0].classList.contains('off');
    res.textContent = 'Séquence ' + n + ' → ' + m[0].getAttribute('data-ep') + (off ? ' (pas encore de stills)' : '');
    m[0].scrollIntoView({block:'center', behavior:'smooth'});
  }
  gq.addEventListener('input', run);
  app.querySelector('#gf').addEventListener('submit', function(e){ e.preventDefault(); run(); });
}

function initAll(){ initLb(); initRail(); initGuide(); }

function unlock(o, p){
  try { sessionStorage.setItem('sp', p); } catch(e) {}
  gate.style.display = 'none';
  document.title = o.t;
  app.innerHTML = o.b;
  app.style.display = 'block';
  initAll();
}

async function tryPw(p, silent){
  try {
    unlock(await dec(p), p);
  } catch(e) {
    gate.style.display = 'flex';
    if (!silent) { pw.classList.add('bad'); pw.value = ''; }
    pw.focus();
  }
}

if (!D) {
  initAll();
} else {
  app.style.display = 'none';
  var saved = null;
  try { saved = sessionStorage.getItem('sp'); } catch(e) {}
  if (saved) {
    tryPw(saved, true);
  } else {
    gate.style.display = 'flex';
    pw.focus();
  }
  document.getElementById('f').addEventListener('submit', function(e){
    e.preventDefault();
    pw.classList.remove('bad');
    tryPw(pw.value, false);
  });
}
</script></body></html>"""

def page(title, body):
    if PASSWORD:
        data_js = json.dumps(encrypt(json.dumps({"t": title, "b": body})))
        inner = ""
        shell_title = "•"
    else:
        data_js = "null"
        inner = body
        shell_title = title
    return (SHELL.replace("%%TITLE%%", shell_title)
                 .replace("%%CSS%%", CSS)
                 .replace("%%DATA%%", data_js)
                 .replace("%%BODY%%", inner))

def write(path, title, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(page(title, body))

def tile(tid, href, img, name, count):
    return (
        f'<a class="folder" id="{tid}" href="{href}">'
        f'<img loading="lazy" src="{img}">'
        f'<div class="info"><span class="name">{name}</span>'
        f'<span class="count">{count}</span></div></a>'
    )

def rail_html(items):
    if not items:
        return ""
    spans = "".join(
        f'<span data-t="{t}" data-full="{full}">{sh}</span>' for t, sh, full in items
    )
    return (
        f'<div id="rail" style="height:min(80vh,{len(items) * 28}px)">{spans}</div>'
        '<div id="bubble"></div>'
    )

def chip(n, letter, name, eplabel):
    lab = f"{n}{letter}"
    ep_attr = html.escape(eplabel, quote=True)
    if name:
        return (
            f'<a class="chip" data-n="{n}" data-ep="{ep_attr}" '
            f'href="../{ROOT}/{quote(name)}/">{lab}</a>'
        )
    return f'<span class="chip off" data-n="{n}" data-ep="{ep_attr}">{lab}</span>'

shutil.rmtree("_site", ignore_errors=True)
os.makedirs("_site")

# data : nom affiché -> liste de (dossier d'origine, fichier)
data = {}
if os.path.isdir(ROOT):
    shutil.copytree(ROOT, f"_site/{ROOT}")
    for folder in os.listdir(ROOT):
        d = os.path.join(ROOT, folder)
        if not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            if f.lower().endswith(exts):
                data.setdefault(display(folder), []).append((folder, f))
    for k in data:
        data[k].sort(key=lambda x: natural(x[1]))

groups = {}
specials = []
for name in sorted(data, key=folder_key):
    ep = episode_of(name)
    if ep is None:
        specials.append(name)
    else:
        groups.setdefault(ep, []).append(name)
specials.sort(key=special_key)

def first_img(name, prefix):
    src, f = data[name][0]
    return f"{prefix}{ROOT}/{quote(src)}/{quote(f)}"

# Pages de séquence (les stills)
for name, items in data.items():
    ep = episode_of(name)
    if ep is None:
        back = '<a class="back" href="../../">&larr; Retour</a>'
    else:
        back = (
            f'<a class="back" href="../../episodes/{edir(ep)}/">'
            f'&larr; {html.escape(elabel(ep))}</a>'
        )
    thumbs = "".join(
        f'<a href="../{quote(src)}/{quote(f)}" data-name="{html.escape(f, quote=True)}">'
        f'<img loading="lazy" src="../{quote(src)}/{quote(f)}"><span>{html.escape(f)}</span></a>'
        for src, f in items
    )
    body = (
        back
        + f'<h1>{label(name)} <small>({len(items)} stills)</small></h1>'
        + f'<div class="grid">{thumbs}</div>'
        + LIGHTBOX_HTML
    )
    write(f"_site/{ROOT}/{name}/index.html", f"{label(name)} – {serie}", body)

# Pages d'épisode (les séquences)
for ep, names in groups.items():
    tiles = ""
    rail_items = []
    for name in names:
        tid = "t-" + html.escape(name)
        tiles += tile(
            tid,
            f"../../{ROOT}/{quote(name)}/",
            first_img(name, "../../"),
            label(name),
            f"{len(data[name])} stills",
        )
        rail_items.append((tid, short(name), label(name)))
    n_stills = sum(len(data[n]) for n in names)
    rng = f"séq. {RANGES[ep][0]} à {RANGES[ep][1]} · " if ep in RANGES else ""
    body = (
        '<div class="home">'
        '<a class="back" href="../../">&larr; Retour aux épisodes</a>'
        f'<h1>{html.escape(elabel(ep))} '
        f'<small>({rng}{len(names)} séq. · {n_stills} stills)</small></h1>'
        f'<div class="folders">{tiles}</div></div>' + rail_html(rail_items)
    )
    write(f"_site/episodes/{edir(ep)}/index.html", f"{elabel(ep)} – {serie}", body)

# Guide des séquences
seqmap = {}
for name in data:
    m = re.match(r"^SEQ_(\d+)([A-Z]?)$", name, re.I)
    if m:
        seqmap.setdefault(int(m.group(1)), []).append((name, m.group(2).upper()))

guide = ""
for ep, a, b in EPISODES:
    el = elabel(ep)
    chips = ""
    for n in range(a, b + 1):
        entries = seqmap.get(n)
        if entries:
            for name, letter in sorted(entries, key=lambda x: x[1]):
                chips += chip(n, letter, name, el)
        else:
            chips += chip(n, "", None, el)
    title = html.escape(el)
    if ep in groups:
        title = f'<a href="../episodes/{edir(ep)}/">{title}</a>'
    guide += (
        f'<section class="epb"><h2>{title} '
        f'<small>séquences {a} à {b}</small></h2>'
        f'<div class="chips">{chips}</div></section>'
    )

others = ""
for n in sorted(seqmap):
    for name, letter in sorted(seqmap[n], key=lambda x: x[1]):
        if episode_of(name) == 0:
            others += chip(n, letter, name, elabel(0))
if others:
    guide += (
        '<section class="epb"><h2>AUTRES SÉQUENCES</h2>'
        f'<div class="chips">{others}</div></section>'
    )

if specials:
    sp = ""
    rev = {v: k for k, v in SPECIAL_SEQ.items()}
    for name in specials:
        dn = rev.get(name, "")
        sp += (
            f'<a class="chip" data-n="{dn}" data-ep="{label(name)}" '
            f'href="../{ROOT}/{quote(name)}/">{label(name)}</a>'
        )
    guide += f'<section class="epb"><h2>DOSSIERS SPÉCIAUX</h2><div class="chips">{sp}</div></section>'

guide_body = (
    '<a class="back" href="../">&larr; Retour aux épisodes</a>'
    '<h1>Guide des séquences</h1>'
    '<div class="gsearch"><form id="gf">'
    '<input id="gq" type="text" inputmode="numeric" placeholder="n° de séquence" autocomplete="off">'
    '</form><div id="gres"></div></div>'
    + guide
)
write("_site/guide/index.html", f"Guide – {serie}", guide_body)

# Accueil (les épisodes, puis les dossiers spéciaux)
tiles = ""
rail_items = []
for ep in sorted(groups, key=lambda e: (e == 0, e)):
    names = groups[ep]
    n_stills = sum(len(data[n]) for n in names)
    tid = "t-" + edir(ep)
    tiles += tile(
        tid,
        f"episodes/{edir(ep)}/",
        first_img(names[0], ""),
        html.escape(elabel(ep)),
        f"{len(names)} séq. · {n_stills} stills",
    )
    rail_items.append((tid, f"{ep:02d}" if ep else "+", html.escape(elabel(ep))))

for name in specials:
    tid = "t-" + html.escape(name)
    tiles += tile(
        tid,
        f"{ROOT}/{quote(name)}/",
        first_img(name, ""),
        label(name),
        f"{len(data[name])} stills",
    )
    rail_items.append((tid, short(name), label(name)))

home = (
    f'<div class="home"><h1>{serie}</h1>'
    '<a class="guidelink" href="guide/">Guide des séquences &rarr;</a>'
    f'<div class="folders">{tiles}</div></div>'
    + rail_html(rail_items)
)
with open("_site/index.html", "w", encoding="utf-8") as fh:
    fh.write(page(f"{serie} – Stills", home))
