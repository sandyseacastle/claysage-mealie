"""Check that the theme really applies to a running Mealie (use a throwaway, seeded instance).

  python tests/check_theme.py --mode docker    --base http://localhost:9925   # through the nginx override
  python tests/check_theme.py --mode userstyle --base http://localhost:9000   # plain Mealie, userstyle CSS added

docker:    the link is injected, the stylesheet and fonts are served, the bundled fonts load.
userstyle: the userstyle CSS is added to a Mealie with default colours; it must turn it sage and clay,
           both when it arrives before the app (as Stylus does) and after it (worst case).
Add --shots DIR to save screenshots. Needs: pip install playwright httpx && playwright install chromium
"""
import argparse, json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--mode", choices=["docker", "userstyle"], required=True)
ap.add_argument("--base", default="http://localhost:9000")
ap.add_argument("--shots")
ap.add_argument("--chrome", help="path to a Chrome/Chromium binary (default: Playwright's own)")
a = ap.parse_args()
SEED = json.load(open(Path(__file__).with_name("seed.json")))
RECIPE = SEED["slugs"]["mushroom-ragu"]
res = []

def check(name, ok, extra=""):
    res.append(ok); print(("PASS" if ok else "FAIL"), name, extra)

def user_css():
    text = (ROOT / "dist" / "mealie-clay-and-sage.user.css").read_text()
    # Chrome ignores @-moz-document; Stylus unwraps it. Do the same here.
    m = re.search(r"@-moz-document[^{]*\{(.*)\}\s*$", text, re.S)
    return m.group(1)

def rgb(pg, sel, prop):
    return pg.evaluate("([s,p])=>getComputedStyle(document.querySelector(s))[p]", [sel, prop])

def var(pg, name):
    # "74,102,66" and "74,102,66" are the same colour
    return pg.evaluate("n=>getComputedStyle(document.querySelector('.v-application')).getPropertyValue(n).trim()", name).replace(" ", "")

with sync_playwright() as p:
    kw = {"executable_path": a.chrome} if a.chrome else {}
    b = p.chromium.launch(headless=True, args=["--no-sandbox"], **kw)
    for scheme in ("light", "dark"):
        ctx = b.new_context(viewport={"width": 1280, "height": 800}, color_scheme=scheme)
        ctx.add_init_script(f"localStorage.setItem('vueuse-color-scheme','{scheme}')")
        ctx.request.post(f"{a.base}/api/auth/token", form={"username": "changeme@example.com", "password": "MyPassword"})
        failed = []
        pg = ctx.new_page()
        pg.on("response", lambda r: failed.append(r.url) if r.status >= 400 and "/theme/" in r.url else None)
        if a.mode == "userstyle":
            # what Stylus does: add the style as soon as the document exists, before the app runs
            ctx.add_init_script("""(()=>{const css=%s;const add=()=>{if(!document.documentElement)return false;const s=document.createElement('style');s.textContent=css;document.documentElement.append(s);return true};if(!add()){new MutationObserver((_,o)=>{if(add())o.disconnect()}).observe(document,{childList:true})}})()""" % json.dumps(user_css()))
        pg.goto(f"{a.base}/g/home/r/{RECIPE}", wait_until="networkidle"); pg.wait_for_timeout(1200)
        L = scheme == "light"
        if a.mode == "docker":
            html = pg.content()
            check(f"[{scheme}] stylesheet link is in the page", "/theme/mealie-clay-and-sage.css" in html)
            check(f"[{scheme}] no theme file answered with an error", not failed, str(failed))
            fonts = pg.evaluate("async()=>{await document.fonts.ready;return [...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family)}")
            check(f"[{scheme}] bundled Figtree and Newsreader load", "Figtree Variable" in fonts and "Newsreader Variable" in fonts, str(sorted(set(fonts))))
            check(f"[{scheme}] UI text uses Figtree", "Figtree" in rgb(pg, ".v-btn", "fontFamily"))
            check(f"[{scheme}] recipe title uses Newsreader", "Newsreader" in rgb(pg, ".v-card-title.text-h5", "fontFamily"), rgb(pg, ".v-card-title.text-h5", "fontFamily")[:40])
        else:
            check(f"[{scheme}] userstyle makes primary sage/pale sage", var(pg, "--v-theme-primary") == ("74,102,66" if L else "169,199,155"), var(pg, "--v-theme-primary"))
            check(f"[{scheme}] userstyle makes accent clay/apricot", var(pg, "--v-theme-accent") == ("168,66,28" if L else "240,153,106"), var(pg, "--v-theme-accent"))
        check(f"[{scheme}] page background is warm paper / warm dark", var(pg, "--v-theme-background") == ("251,248,243" if L else "27,23,20"), var(pg, "--v-theme-background"))
        check(f"[{scheme}] recipe title is a serif", "Newsreader" in rgb(pg, ".v-card-title.text-h5", "fontFamily") or "Georgia" in rgb(pg, ".v-card-title.text-h5", "fontFamily") or "Palatino" in rgb(pg, ".v-card-title.text-h5", "fontFamily") or "Iowan" in rgb(pg, ".v-card-title.text-h5", "fontFamily"), rgb(pg, ".v-card-title.text-h5", "fontFamily")[:40])
        if a.shots:
            Path(a.shots).mkdir(parents=True, exist_ok=True)
            for name, path in (("recipe", f"/g/home/r/{RECIPE}"), ("home", "/g/home"), ("planner", "/household/mealplan/planner/view"), ("shopping", f"/shopping-lists/{SEED['list']}")):
                pg.goto(a.base + path, wait_until="networkidle"); pg.wait_for_timeout(1200)
                pg.screenshot(path=f"{a.shots}/{a.mode}-{name}-{scheme}.png")
        if a.mode == "userstyle":
            # worst case: the CSS arrives after the app has rendered
            pg2 = ctx.new_page(); ctx2 = None
            pg2.goto(f"{a.base}/g/home", wait_until="networkidle"); pg2.wait_for_timeout(800)
            pg2.add_style_tag(content=user_css()); pg2.wait_for_timeout(300)
            check(f"[{scheme}] added late, primary is still sage", var(pg2, "--v-theme-primary") == ("74,102,66" if L else "169,199,155"), var(pg2, "--v-theme-primary"))
        ctx.close()
    b.close()
print(f"\n{sum(res)}/{len(res)} passed"); sys.exit(0 if all(res) else 1)
