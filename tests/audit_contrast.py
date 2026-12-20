"""Measure real rendered text contrast on Mealie pages (computed colours, composited over ancestors)."""
import os
from pathlib import Path
import argparse, json, re, sys, collections
from playwright.sync_api import sync_playwright

BASE = os.environ.get("MEALIE_URL", "http://localhost:9000")
SEED = json.load(open(Path(__file__).with_name("seed.json")))
R = SEED["slugs"]["mushroom-ragu"]
PAGES = {
    "home": "/g/home", "recipe": f"/g/home/r/{R}", "mealplan": "/household/mealplan/planner/view",
    "shopping": f"/shopping-lists/{SEED['list']}", "cookbooks": "/g/home/cookbooks",
    "profile": "/user/profile", "admin": "/admin/site-settings",
}
ap = argparse.ArgumentParser(); ap.add_argument("--css"); ap.add_argument("--label", default="run"); ap.add_argument("--pages"); ap.add_argument("--width", type=int, default=1440)
a = ap.parse_args()
if a.pages: PAGES = {k: v for k, v in PAGES.items() if k in a.pages.split(',')}

JS = r"""() => {
  const out = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  while (walker.nextNode()) {
    const t = walker.currentNode; const txt = t.textContent.trim();
    if (!txt) continue;
    const el = t.parentElement; if (!el || seen.has(el)) continue; seen.add(el);
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none') continue;
    const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue;
    if (r.bottom < 0 || r.right < 0 || r.top > innerHeight*4) continue;
    if (el.closest('.v-btn--disabled, .v-card--disabled, [disabled], .v-input--disabled, .d-none, script, style')) continue;
    // ancestor chain
    const chain = []; let op = 1, hasImg = false;
    for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
      const c = getComputedStyle(n);
      op *= parseFloat(c.opacity);
      if (c.backgroundImage && c.backgroundImage !== 'none') hasImg = true;
      chain.push(c.backgroundColor);
      if (/^rgb\(/.test(c.backgroundColor)) break;
    }
    const cls = (el.getAttribute('class') || '').split(/\s+/).filter(x => x && !/^v-(theme|locale|btn--|card--|list-item--|field--|input--)/.test(x)).slice(0, 4).join('.');
    out.push({ text: txt.slice(0, 32), tag: el.tagName.toLowerCase(), cls, color: cs.color, size: parseFloat(cs.fontSize), weight: parseInt(cs.fontWeight) || 400, chain, op, hasImg });
  }
  return out;
}"""

def parse(c):
    c = c.strip()
    m = re.match(r"rgba?\(([\d.]+)[, ]+([\d.]+)[, ]+([\d.]+)(?:[,/ ]+([\d.]+%?))?\)", c)
    if m:
        al = m.group(4); al = 1.0 if al is None else (float(al[:-1]) / 100 if al.endswith('%') else float(al))
        return (float(m.group(1)), float(m.group(2)), float(m.group(3)), al)
    m = re.match(r"color\(srgb ([\d.]+) ([\d.]+) ([\d.]+)(?: / ([\d.]+%?))?\)", c)
    if m:
        al = m.group(4); al = 1.0 if al is None else (float(al[:-1]) / 100 if al.endswith('%') else float(al))
        return (float(m.group(1)) * 255, float(m.group(2)) * 255, float(m.group(3)) * 255, al)
    return (0, 0, 0, 0)

def over(top, bot):
    ta = top[3]
    return tuple(top[i] * ta + bot[i] * (1 - ta) for i in range(3)) + (1.0,)

def lum(rgb):
    f = lambda v: (v / 255) / 12.92 if v / 255 <= 0.04045 else (((v / 255) + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(rgb[0]) + 0.7152 * f(rgb[1]) + 0.0722 * f(rgb[2])

def contrast(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)

results = {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=["--no-sandbox"])
    for mode in ("light", "dark"):
        page_bg = (255, 255, 255, 1) if mode == "light" else (30, 30, 30, 1)
        ctx = b.new_context(viewport={"width": a.width, "height": 900}, color_scheme=mode)
        ctx.add_init_script(f"localStorage.setItem('vueuse-color-scheme','{mode}')")
        if a.css:
            def handle(route, request=None, css=None):
                r = route.request
                if r.url.endswith("/mealie-theme.css"): route.fulfill(path=a.css, content_type="text/css")
                elif r.resource_type == "document":
                    resp = route.fetch(); body = resp.text().replace("</head>", '<link rel="stylesheet" href="/mealie-theme.css"></head>', 1)
                    h = {k: v for k, v in resp.headers.items() if k.lower() not in ("content-encoding", "content-length")}
                    route.fulfill(status=resp.status, headers=h, body=body)
                else: route.continue_()
            ctx.route("**/*", handle)
        ctx.request.post(f"{BASE}/api/auth/token", form={"username": "changeme@example.com", "password": "MyPassword"})
        for name, path in PAGES.items():
            pg = ctx.new_page(); pg.goto(BASE + path, wait_until="networkidle"); pg.wait_for_timeout(900)
            items = pg.evaluate(JS)
            # the page background we assume under everything that is fully transparent
            bg_doc = pg.evaluate("() => getComputedStyle(document.querySelector('.v-application')).backgroundColor")
            base = parse(bg_doc)
            for it in items:
                if it["hasImg"]: continue
                bg = (base[0], base[1], base[2], 1.0)
                for c in reversed(it["chain"]):
                    bg = over(parse(c), bg)
                fg = parse(it["color"]); fg = (fg[0], fg[1], fg[2], fg[3] * it["op"])
                fg = over(fg, bg)
                cr = contrast(fg, bg)
                large = it["size"] >= 24 or (it["size"] >= 18.66 and it["weight"] >= 700)
                need = 3.0 if large else 4.5
                results.setdefault((mode, name), []).append((cr, need, it))
            pg.close()
        ctx.close()
    b.close()

tot = fails = 0; agg = collections.OrderedDict()
for (mode, name), rows in results.items():
    for cr, need, it in rows:
        tot += 1
        if cr < need:
            fails += 1
            key = (mode, name, it["tag"] + ("." + it["cls"] if it["cls"] else ""), it["text"])
            agg[key] = round(cr, 2)
print(f"[{a.label}] text elements checked: {tot}   below WCAG AA: {fails}")
grp = {}
for (mode, name, sel, text), cr in agg.items():
    g = grp.setdefault((mode, sel), {"min": 99, "n": 0, "pages": set(), "ex": text})
    g["n"] += 1; g["pages"].add(name)
    if cr < g["min"]: g["min"] = cr; g["ex"] = text
for (mode, sel), g in sorted(grp.items(), key=lambda kv: kv[1]["min"]):
    print(f"  {g['min']:5.2f}  {mode:5} x{g['n']:<3} {sel[:44]:44} '{g['ex'][:22]}' [{','.join(sorted(g['pages']))[:30]}]")
json.dump({"total": tot, "fails": fails}, open(f"/tmp/audit_{a.label}.json", "w"))
