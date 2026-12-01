#!/usr/bin/env python3
"""Rebuild the Brand Guardian gallery from the engine folders and (optionally) redeploy.

  python build_gallery.py            # build only  -> ./site
  python build_gallery.py --deploy   # build, then deploy to Vercel (commit + push to GitHub AyandaTP/brand-guardian-gallery; Vercel auto-deploys)
"""
import hashlib, html, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
APPROVALS = Path(r"C:\Users\past9\Desktop\projects\brand-guardian\engine-visual-v3\visual-v3\approvals\2026-12-01")
DL = Path(r"C:\Users\past9\Downloads\Brand Guardian\visual-v3")
DL_SLIDES = DL / "round-4" / "slides"
SITE = HERE / "site"
PROJECT = "brand-guardian-gallery"
LIVE_URL = "https://brand-guardian-gallery.vercel.app"

BRANDS = [("guavas", "Guavas"), ("creek-collection", "The Creek Collection"), ("creek-retreats", "Creek Retreats")]
LABELS = {
 "w49-post-a-guide": "Guide", "w49-post-b-myth": "Myth-buster", "w49-post-c-sme-question": "SME question",
 "w49-post-d-invoice-finance": "Invoice finance explainer", "w49-post-e-team": "Team story",
 "r5-guavas-2": "Asset finance explainer", "r5-guavas-3": "Checklist: five questions", "r5-guavas-4": "Process: what happens next",
 "r5b-guavas-1": "Lender panel", "sample-guavas-why-a-clear-use-of-funds-makes-a-finance-reque": "Use of funds explainer",
 "r5-creek-collection-1": "Brand introduction", "r5-creek-collection-2": "Why guests return", "r5-creek-collection-3": "Guide: family holiday in one house",
 "r5-creek-collection-4": "How we look after every house", "r5-creek-collection-5": "Coastal cottage or mountain chalet", "creek-collection-v3": "Photo carousel",
 "r5-creek-retreats-2": "Choosing a country for your offsite", "r5-creek-retreats-3": "Guide: a strategy day away", "r5-creek-retreats-4": "Guide: planning a board retreat",
 "r5-creek-retreats-5": "Private house or venue", "r5b-retreats-1": "What an offsite needs from its house",
 "sample-creek-retreats-why-a-team-offsite-works-better-in-one": "Team offsite: house or hotel", "creek-retreats-v3": "Cover and stat carousel",
}

def norm_key(name):
    return re.sub(r"-2$", "", name) if name.startswith("w49-") else name

def fhash(p): return hashlib.sha1(Path(p).read_bytes()).hexdigest()
def slides_of(d):
    return sorted(p for p in Path(d).glob("[0-9][0-9].png"))

def collect():
    cands = {}
    for d in APPROVALS.iterdir():
        if not d.is_dir() or "archive" in d.name: continue
        sl = slides_of(d)
        if not sl: continue
        try: inp = json.loads((d / "input.json").read_text(encoding="utf8"))
        except Exception: inp = {}
        brand = inp.get("brand") or ("guavas" if "guavas" in d.name else "creek-retreats" if "retreat" in d.name else "creek-collection")
        title = (inp.get("slides") or [{}])[0].get("headline", "")
        cap = (d / "caption.txt")
        c = dict(key=norm_key(d.name), brand=brand, title=title, slides=sl, mtime=max(p.stat().st_mtime for p in sl),
                 preview=(d / "linkedin-preview.png") if (d / "linkedin-preview.png").exists() else None,
                 copy=cap.read_text(encoding="utf8").strip() if cap.exists() else "", src=str(d))
        cands.setdefault(c["key"], []).append(c)
    if DL_SLIDES.exists():  # latest round-4 folder in Downloads
        for d in DL_SLIDES.iterdir():
            sl = slides_of(d)
            if not sl: continue
            k = norm_key(d.name)
            base = next(iter(cands.get(k, [])), None)
            brand = base["brand"] if base else ("guavas" if "w49" in d.name else "creek-retreats" if "retreat" in d.name else "creek-collection")
            c = dict(key=k, brand=brand, title=base["title"] if base else d.name, slides=sl,
                     mtime=max(p.stat().st_mtime for p in sl), preview=None, copy="", src=str(d))
            cands.setdefault(k, []).append(c)
    posts, seen = [], set()
    for k, lst in cands.items():
        best = max(lst, key=lambda c: c["mtime"])
        for o in lst:  # inherit preview/copy from any version of the same post if best lacks them
            if o is not best:
                best["preview"] = best["preview"] or o["preview"] if o["preview"] and o["mtime"] >= best["mtime"] - 600 else best["preview"]
                best["copy"] = best["copy"] or (o["copy"] if o["mtime"] >= best["mtime"] - 600 else "")
        sig = tuple(fhash(p) for p in best["slides"])
        if sig in seen: continue
        seen.add(sig); best["label"] = LABELS.get(k, "Post"); posts.append(best)
    return posts

def to_webp(src, dst, maxw, q):
    im = Image.open(src).convert("RGB")
    if im.width > maxw: im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True); im.save(dst, "WEBP", quality=q, method=6)
    return im.size

def build():
    posts = collect()
    if SITE.exists(): shutil.rmtree(SITE)
    (SITE / "img").mkdir(parents=True)
    data = []
    for brand, bname in BRANDS:
        bp = sorted((p for p in posts if p["brand"] == brand), key=lambda p: -p["mtime"])
        for i, p in enumerate(bp):
            slug = f"{brand}-{i+1:02d}-{re.sub('[^a-z0-9]+','-',p['key'].lower())[:30].strip('-')}"
            slides = []
            for n, s in enumerate(p["slides"], 1):
                w, h = to_webp(s, SITE / "img" / f"{slug}-s{n}.webp", 1080, 80); slides.append(dict(src=f"img/{slug}-s{n}.webp", w=w, h=h))
            data.append(dict(brand=brand, id=slug, slides=slides))  # images only: no copy, captions or previews
    stamp = time.strftime("%a %d %b, %H:%M")
    (SITE / "data.js").write_text("window.GALLERY=" + json.dumps(dict(brands=BRANDS, posts=data, built=stamp), ensure_ascii=False) + ";", encoding="utf8")
    for f in ("index.html", "style.css", "app.js"): shutil.copy(HERE / "template" / f, SITE / f)
    (SITE / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
    (HERE / "vercel.json").write_text(json.dumps({"outputDirectory": "site", "headers": [{"source": "/(.*)", "headers": [{"key": "X-Robots-Tag", "value": "noindex, nofollow"}]},
        {"source": "/img/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=3600"}]}]}))
    ni = sum(len(p["slides"]) for p in data)
    mb = sum(f.stat().st_size for f in SITE.rglob("*") if f.is_file()) / 1e6
    print(f"built {len(data)} posts, {ni} images, {mb:.1f} MB -> {SITE}")

def deploy():
    """Commit the rebuilt site and push: Vercel (Guavas account ap-5841, project brand-guardian-gallery) deploys from git."""
    env = dict(os.environ, GH_GUARD_ACCOUNT="AyandaTP", GIT_TERMINAL_PROMPT="0")
    run = lambda *a: subprocess.run(a, cwd=HERE, env=env, capture_output=True, text=True)
    run("git", "add", "-A", ".")
    c = run("git", "commit", "-m", "Gallery update " + time.strftime("%Y-%m-%d %H:%M"))
    print((c.stdout or c.stderr).strip()[:300])
    r = run("git", "push", "origin", "main")
    print((r.stdout + r.stderr).strip()[-400:])
    if r.returncode: sys.exit(r.returncode)
    print("pushed; Vercel deploys in about 30 seconds ->", LIVE_URL)

if __name__ == "__main__":
    build()
    if "--deploy" in sys.argv: deploy()
