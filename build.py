#!/usr/bin/env python3
"""Static site builder for Blakes Sheds.

Usage:  python3 build.py          (needs Python 3.9+ and Pillow)
Output: ./site/  -- pure static files, upload the CONTENTS of this folder.

The indexing switch lives in site.config.json ("indexable"). See README.
"""
import datetime, html, json, os, re, shutil, sys
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
OUT = os.path.join(ROOT, "site")
CFG = json.load(open(os.path.join(ROOT, "site.config.json")))
INDEXABLE = bool(CFG["indexable"])
ORIGIN = CFG["canonical_origin"].rstrip("/")
YEAR = datetime.date.today().year
OLD = json.load(open(os.path.join(SRC, "old-site-images.json")))

# ---------------------------------------------------------------- business facts (all from the current site)
BIZ_DIRECTIONS = "https://www.google.com/maps/dir/?api=1&amp;destination=Salop+Street+Dudley+DY1+3AY"
BIZ = {
    "name": "Blakes Sheds and Fencing",
    "legal": "Blakes Sheds and Fencing LTD",
    "street": "Salop Street",
    "town": "Dudley",
    "region": "West Midlands",
    "postcode": "DY1 3AY",
    "phone": "01384 456800",
    "phone_e164": "+441384456800",
    "email": "blakesshedsandfencing.info@yahoo.com",
    "facebook": "https://www.facebook.com/blakessheds",
    "maps": "https://www.google.com/maps/search/?api=1&query=Salop+Street+Dudley+DY1+3AY",
    "tagline": "We create custom size summer houses, sheds, pigeon boxes and hutches of all sizes that withstand all weathers.",
}
DISCLAIMER = ("We cover the whole of the West Midlands. All products that we produce are customisable in size and made "
              "to the specifications of the customer, meaning you can buy as big or small as your heart desires. "
              "All products shown on this website have been specifically painted or varnished for the purpose of this website.")
DISCLAIMER_NOTE = "Any orders will be dispatched without a painted or varnished finish."

SIGN = "wp-17280515261226748160811131144188.jpg"   # 'Blakes Sheds and Fencing' sign
LOGO = "wp-17280515262152843670787231429092.jpg"   # log-cabin logo
HERO = "wp-17267418495306533152314117442178.jpg"
# Social-media images removed at Gary's request (9 Dec 2026): the "Like us on Facebook" badge and four
# screenshots of Facebook posts from the old home page. Kept out of the build, the output and the repo.
SOCIAL_IMAGES = [
    "wp-17290728918388338695361520620161.jpg",
    "wp-17289043379336750595372467541608.jpg",
    "wp-1729074681484351853812567046133.jpg",
    "wp-17290746815326004912477789303403.jpg",
    "wp-17290746816404571192699521059204.jpg",
]

# Product categories: (old WP page key, new slug, name, short name, intro sentence)
CATS = [
    ("summer-houses", "summer-houses", "Summer houses", "Summer houses",
     "Summer houses and garden rooms, built to the size you need."),
    ("sheds", "sheds", "Sheds", "Sheds",
     "Garden sheds made to measure, from compact storage to large workshops."),
    ("pigeon-lofts", "pigeon-lofts", "Pigeon lofts", "Pigeon lofts",
     "Pigeon lofts built to your specification, any size."),
    ("elementor-1821", "play-houses", "Play houses", "Play houses",
     "Timber play houses for the garden, made to your size."),
    ("dog-kennels-and-rabbit-hutches", "dog-kennels-and-rabbit-hutches", "Dog kennels and rabbit hutches",
     "Kennels and hutches", "Dog kennels and rabbit hutches of all sizes."),
    ("fencing-and-gates", "fencing-and-gates", "Fencing and gates", "Fencing and gates",
     "Timber fencing and gates."),
]
# images the old Services page used for each category (in the same order as CATS)
SERVICE_IMG = {
    "summer-houses": "wp-17259665819423325480773876254338.jpg",
    "sheds": "wp-17210322021895463366210387965928.jpg",
    "pigeon-lofts": "wp-1726045425530559658051676783230.jpg",
    "play-houses": "wp-17296756569581990933390320209262.jpg",
    "dog-kennels-and-rabbit-hutches": "wp-17260455591813089443237411086174.jpg",
    "fencing-and-gates": "wp-17260450995891933704004972566643.jpg",
}

# ---------------------------------------------------------------- images
ALT = {}
for page, items in OLD.items():
    for it in items:
        if it["alt"] and it["file"] not in ALT:
            ALT[it["file"]] = it["alt"]

NAME = {}       # original file -> new base name
COUNTER = {}
def assign(orig, base):
    if orig in NAME:
        return NAME[orig]
    if base.endswith("-"):
        COUNTER[base] = COUNTER.get(base, 0) + 1
        base = f"{base}{COUNTER[base]:02d}"
    NAME[orig] = base
    return base

assign(LOGO, "blakes-sheds-logo")
assign(SIGN, "blakes-sheds-and-fencing-sign")
home_imgs = [it["file"] for it in OLD["home"]]
# home page photos, by file name (positions in the old list change when images are removed)
HOME_ABOUT_1 = "wp-17210322010626255670981885085617.jpg"
HOME_ABOUT_2 = "wp-17210322021525293263606628648457.jpg"
HOME_INTERIOR = "wp-17210322019094719061438649059031.jpg"
# home page: two about-us photos, four Facebook posts, garden-room interior
assign(HOME_ABOUT_1, "summer-house-garden-room")
assign(HOME_ABOUT_2, "about-us-garden-building")
assign(HOME_INTERIOR, "garden-room-interior")
GALLERY = {}
for old, slug, *_ in CATS:
    files = [it["file"] for it in OLD[old] if it["file"] not in (SIGN, LOGO) and it["file"] not in SOCIAL_IMAGES]
    GALLERY[slug] = files
    for f in files:
        assign(f, slug + "-")
for f in SERVICE_IMG.values():
    assert f in NAME, f

SHOWCASE = [
    "wp-17268279737601275769777509157660.jpg",  # summer house with glazed double doors
    "wp-17267418503907543353737975788494.jpg",  # pigeon loft
    "wp-17260453082939127814044054641739.jpg",  # playhouse
    "wp-17260450996373273065659401515803.jpg",  # fencing
]
for f in SHOWCASE:
    assert f in NAME, f

WIDTHS = [480, 720, 960, 1600]
INFO = {}       # base -> dict(w,h, variants)

def process_images():
    out = os.path.join(OUT, "images")
    os.makedirs(out, exist_ok=True)
    for orig, base in NAME.items():
        im = Image.open(os.path.join(SRC, "originals", orig))
        im = ImageOps.exif_transpose(im).convert("RGB")      # also drops EXIF/GPS metadata
        W, H = im.size
        widths = sorted({min(w, W) for w in WIDTHS})
        for w in widths:
            h = round(H * w / W)
            r = im if w == W else im.resize((w, h), Image.LANCZOS)
            p = os.path.join(out, f"{base}-{w}.webp")
            if not os.path.exists(p):
                r.save(p, "WEBP", quality=80, method=6)
        fw = min(1600, W)
        p = os.path.join(out, f"{base}.jpg")
        if not os.path.exists(p):
            r = im if fw == W else im.resize((fw, round(H * fw / W)), Image.LANCZOS)
            r.save(p, "JPEG", quality=82, optimize=True, progressive=True)
        INFO[base] = {"w": W, "h": H, "widths": widths, "jw": fw, "jh": round(H * fw / W)}
    # remove generated copies of photos that are no longer used (e.g. removed social-media images)
    keep = set(NAME.values())
    for fn in os.listdir(out):
        stem = os.path.splitext(fn)[0]
        stem = re.sub(r"-\d+$", "", stem) if stem not in keep else stem
        if fn != "og" and stem not in keep:
            os.remove(os.path.join(out, fn))
            print("removed stale image", fn)

def alt_of(orig):
    return ALT.get(orig, "")

def picture(orig, sizes, cls="", eager=False, alt=None):
    base = NAME[orig]
    i = INFO[base]
    a = html.escape(alt if alt is not None else alt_of(orig), quote=True)
    srcset = ", ".join(f"/images/{base}-{w}.webp {w}w" for w in i["widths"])
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    c = f' class="{cls}"' if cls else ""
    return (f'<picture><source type="image/webp" srcset="{srcset}" sizes="{sizes}">'
            f'<img src="/images/{base}.jpg" width="{i["jw"]}" height="{i["jh"]}" alt="{a}"{c} {load} decoding="async"></picture>')

def largest(orig):
    i = INFO[NAME[orig]]
    return f"/images/{NAME[orig]}-{i['widths'][-1]}.webp"

# ---------------------------------------------------------------- icons (Lucide, ISC licence)
def icon(name, size=20):
    paths = {
        "phone": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/>',
        "mail": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
        "pin": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
        "arrow": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
        "arrow-left": '<path d="M19 12H5"/><path d="m12 19-7-7 7-7"/>',
        "menu": '<line x1="4" x2="20" y1="7" y2="7"/><line x1="4" x2="20" y1="12" y2="12"/><line x1="4" x2="20" y1="17" y2="17"/>',
        "close": '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
        "chev": '<path d="m6 9 6 6 6-6"/>',
        "ruler": '<path d="M21.3 15.3a2.4 2.4 0 0 1 0 3.4l-2.6 2.6a2.4 2.4 0 0 1-3.4 0L2.7 8.7a2.41 2.41 0 0 1 0-3.4l2.6-2.6a2.41 2.41 0 0 1 3.4 0Z"/><path d="m14.5 12.5 2-2"/><path d="m11.5 9.5 2-2"/><path d="m8.5 6.5 2-2"/><path d="m17.5 15.5 2-2"/>',
        "eye": '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
        "hand": '<path d="M11 12h2a2 2 0 1 0 0-4h-3c-.6 0-1.1.2-1.4.6L3 14"/><path d="m7 18 1.6-1.4c.3-.4.8-.6 1.4-.6h4c1.1 0 2.1-.4 2.8-1.2l4.6-4.4a2 2 0 0 0-2.75-2.91l-4.2 3.9"/><path d="m2 13 6 6"/>',
        "facebook": '<path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/>',
        "chev-left": '<path d="m15 18-6-6 6-6"/>',
        "chev-right": '<path d="m9 18 6-6-6-6"/>',
        "truck": '<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>',
    }
    return (f'<svg class="i" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{paths[name]}</svg>')

# ---------------------------------------------------------------- layout
NAV_PRODUCTS = [(f"/{slug}/", name) for _, slug, name, *_ in CATS]

def header(current):
    items = "".join(
        f'<li><a href="{u}"{" aria-current=\"page\"" if u == current else ""}>{html.escape(n)}</a></li>' for u, n in NAV_PRODUCTS)
    def cur(u):
        return ' aria-current="page"' if u == current else ""
    prod_active = ' data-active' if current in dict(NAV_PRODUCTS) else ""
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="site-header" data-header>
  <div class="wrap header-inner">
    <a class="brand" href="/">
      <img src="/images/blakes-sheds-logo-480.webp" width="60" height="48" alt="" class="brand-logo">
      <span class="brand-text"><span class="brand-name">Blakes Sheds</span><span class="brand-sub">and Fencing &middot; Dudley</span></span>
    </a>
    <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav" data-nav-toggle>
      <span class="nav-toggle-open">{icon("menu", 22)}</span><span class="nav-toggle-close">{icon("close", 22)}</span>
      <span class="sr-only">Menu</span>
    </button>
    <nav class="site-nav" id="site-nav" aria-label="Main">
      <ul class="nav-list">
        <li><a href="/"{cur("/")}>Home</a></li>
        <li class="has-sub"{prod_active}>
          <button type="button" class="sub-toggle" aria-expanded="false" aria-controls="nav-products" data-sub-toggle>Products {icon("chev", 16)}</button>
          <ul class="sub" id="nav-products">{items}</ul>
        </li>
        <li><a href="/services/"{cur("/services/")}>Services</a></li>
        <li><a href="/contact-us/"{cur("/contact-us/")}>Contact us</a></li>
      </ul>
      <div class="nav-actions">
        <a class="social-btn" href="{BIZ["facebook"]}" rel="noopener" aria-label="Blakes Sheds on Facebook">{icon("facebook", 20)}</a>
        <a class="btn btn-gold btn-sm nav-call" href="tel:{BIZ["phone_e164"]}">{icon("phone", 16)} {BIZ["phone"]}</a>
      </div>
    </nav>
  </div>
</header>'''

def footer():
    prods = "".join(f'<li><a href="{u}">{html.escape(n)}</a></li>' for u, n in NAV_PRODUCTS)
    return f'''<footer class="site-footer">
  <div class="wrap footer-grid">
    <div class="footer-brand">
      <img src="/images/blakes-sheds-logo-480.webp" width="96" height="77" alt="Blakes Sheds logo" loading="lazy">
      <p>{html.escape(BIZ["tagline"])}</p>
      <a class="social-btn social-btn-labelled" href="{BIZ["facebook"]}" rel="noopener">{icon("facebook", 20)}<span>Follow us on Facebook</span></a>
    </div>
    <div>
      <h2 class="footer-h">Products</h2>
      <ul class="footer-links">{prods}</ul>
    </div>
    <div>
      <h2 class="footer-h">Visit or get in touch</h2>
      <address class="footer-contact">
        <a href="{BIZ["maps"]}" rel="noopener">{icon("pin", 18)}<span>{BIZ["street"]}, {BIZ["town"]},<br>{BIZ["region"]} {BIZ["postcode"]}</span></a>
        <a href="tel:{BIZ["phone_e164"]}">{icon("phone", 18)}<span>{BIZ["phone"]}</span></a>
        <a href="mailto:{BIZ["email"]}">{icon("mail", 18)}<span>{BIZ["email"]}</span></a>
        <a href="{BIZ["facebook"]}" rel="noopener">{icon("facebook", 18)}<span>Blakes Sheds on Facebook</span></a>
      </address>
    </div>
  </div>
  <div class="wrap footer-base">
    <p>&copy; {YEAR} {BIZ["legal"]}. All rights reserved.</p>
    <p><a href="/services/">Services</a> <span aria-hidden="true">&middot;</span> <a href="/privacy-policy/">Privacy policy</a> <span aria-hidden="true">&middot;</span> Website by <a href="https://agentengines.co.uk" rel="noopener">AgentEngines</a></p>
  </div>
</footer>'''

def local_business_ld():
    return {
        "@type": "HomeAndConstructionBusiness",
        "@id": ORIGIN + "/#business",
        "name": BIZ["name"],
        "legalName": BIZ["legal"],
        "url": ORIGIN + "/",
        "logo": ORIGIN + "/images/blakes-sheds-logo.jpg",
        "image": ORIGIN + "/images/blakes-sheds-and-fencing-sign.jpg",
        "description": BIZ["tagline"],
        "telephone": BIZ["phone_e164"],
        "email": BIZ["email"],
        "address": {"@type": "PostalAddress", "streetAddress": BIZ["street"], "addressLocality": BIZ["town"],
                    "addressRegion": BIZ["region"], "postalCode": BIZ["postcode"], "addressCountry": "GB"},
        "areaServed": {"@type": "AdministrativeArea", "name": "West Midlands"},
        "sameAs": [BIZ["facebook"]],
    }

def page(path, title, desc, body, og_img, current=None, crumbs=None, extra_ld=None, is404=False, preload=""):
    canonical = ORIGIN + path
    robots = "index, follow, max-image-preview:large" if INDEXABLE and not is404 else "noindex, nofollow"
    graph = [local_business_ld()]
    if path == "/":
        graph.append({"@type": "WebSite", "@id": ORIGIN + "/#website", "url": ORIGIN + "/", "name": "Blakes Sheds",
                      "publisher": {"@id": ORIGIN + "/#business"}, "inLanguage": "en-GB"})
    if crumbs:
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": ORIGIN + u} for i, (n, u) in enumerate(crumbs)]})
    if extra_ld:
        graph += extra_ld
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    og = ORIGIN + og_img
    t = html.escape(title, quote=True)
    d = html.escape(desc, quote=True)
    canon = "" if is404 else f'<link rel="canonical" href="{canonical}">\n'
    doc = f'''<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<meta name="description" content="{d}">
<meta name="robots" content="{robots}">
{canon}<meta name="theme-color" content="#4a5844">
<link rel="preload" href="/fonts/roboto-var.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/vast-shadow-400.woff2" as="font" type="font/woff2" crossorigin>
{preload}<link rel="stylesheet" href="/css/style.css?v={VERSION}">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<meta property="og:type" content="website">
<meta property="og:locale" content="en_GB">
<meta property="og:site_name" content="Blakes Sheds">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{d}">
<meta name="twitter:image" content="{og}">
<script type="application/ld+json">{ld}</script>
</head>
<body>
{header(current or path)}
<main id="main">
{body}
</main>
{footer()}
<script src="/js/main.js?v={VERSION}" defer></script>
</body>
</html>
'''
    target = os.path.join(OUT, "404.html") if is404 else os.path.join(OUT, path.strip("/"), "index.html")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    open(target, "w").write(doc)
    PAGES.append((path, title, desc))

PAGES = []
VERSION = "1"

def og_image(orig, name):
    """1200x630 crop for social previews."""
    os.makedirs(os.path.join(OUT, "images", "og"), exist_ok=True)
    p = os.path.join(OUT, "images", "og", name + ".jpg")
    if not os.path.exists(p):
        im = ImageOps.exif_transpose(Image.open(os.path.join(SRC, "originals", orig))).convert("RGB")
        ImageOps.fit(im, (1200, 630), Image.LANCZOS, centering=(0.5, 0.45)).save(p, "JPEG", quality=82, optimize=True)
    return f"/images/og/{name}.jpg"

def cta_band(heading="Ready to order?"):
    return f'''<section class="cta-band">
  <div class="wrap cta-inner">
    <div>
      <h2>{heading}</h2>
      <p>Every build is made to your size and specification. Call us or send a message and we will get back to you.</p>
    </div>
    <div class="cta-actions">
      <a class="btn btn-gold" href="tel:{BIZ["phone_e164"]}">{icon("phone", 18)} Call {BIZ["phone"]}</a>
      <a class="btn btn-ghost-light" href="/contact-us/">Order now {icon("arrow", 18)}</a>
    </div>
  </div>
</section>'''

def disclaimer_block():
    return f'''<aside class="note" aria-labelledby="disclaimer-h">
  <h2 id="disclaimer-h" class="note-h">Product disclaimer</h2>
  <p>{html.escape(DISCLAIMER)}</p>
  <p class="note-strong"><strong>Please note:</strong> {html.escape(DISCLAIMER_NOTE)}</p>
</aside>'''

# ---------------------------------------------------------------- pages
def build_home():
    cards = ""
    for old, slug, name, short, intro in CATS:
        n = len(GALLERY[slug])
        cards += f'''<li class="cat-card">
  <a href="/{slug}/" class="cat-link">
    <div class="cat-media">{picture(SERVICE_IMG[slug], "(min-width: 1100px) 340px, (min-width: 700px) 45vw, 92vw")}</div>
    <div class="cat-body"><h3>{html.escape(name)}</h3><p>{html.escape(intro)}</p>
    <span class="cat-more">View {n} photos {icon("arrow", 16)}</span></div>
  </a>
</li>'''
    body = f'''
<section class="hero">
  <div class="wrap hero-grid">
    <div class="hero-copy">
      <p class="eyebrow">{icon("pin", 16)} Dudley &middot; covering the whole of the West Midlands</p>
      <h1 class="display">Custom sheds &amp; summer houses</h1>
      <p class="lede">We create custom size summer houses, sheds, pigeon lofts and hutches of all sizes, built to withstand all weathers.</p>
      <div class="hero-actions">
        <a class="btn btn-gold" href="/contact-us/">Order now {icon("arrow", 18)}</a>
        <a class="btn btn-ghost-light" href="tel:{BIZ["phone_e164"]}">{icon("phone", 18)} {BIZ["phone"]}</a>
      </div>
      <ul class="hero-points">
        <li>{icon("ruler", 18)} Made to your size</li>
        <li>{icon("hand", 18)} Skilled craftsmanship</li>
        <li>{icon("truck", 18)} West Midlands coverage</li>
      </ul>
    </div>
    <div class="hero-media frame">
      {picture(HERO, "(min-width: 1000px) 52vw, 100vw", eager=True, alt="Timber summer house with double doors and three windows on a raised deck, built by Blakes Sheds")}
    </div>
  </div>
</section>

<section class="section" aria-labelledby="products-h">
  <div class="wrap">
    <div class="section-head">
      <h2 id="products-h">What we build</h2>
      <p>All products are customisable in size and made to the specifications of the customer.</p>
    </div>
    <ul class="cat-grid">{cards}</ul>
  </div>
</section>

<section class="section section-tint" aria-labelledby="about-h">
  <div class="wrap about-grid">
    <div class="about-media">
      <div class="frame">{picture(HOME_ABOUT_1, "(min-width: 1000px) 40vw, 100vw")}</div>
      <div class="frame about-media-2">{picture(HOME_ABOUT_2, "(min-width: 1000px) 22vw, 50vw")}</div>
    </div>
    <div class="about-copy">
      <h2 id="about-h">About us</h2>
      <div class="pillar">
        <span class="pillar-icon">{icon("eye", 22)}</span>
        <div><h3>Attention to detail</h3>
        <p>Every shed we build is a testament to our dedication to precision and excellence. We understand that the smallest details can make the biggest difference, and this belief drives us to meticulously plan, design and construct each structure. From the choice of materials to the final coat of paint, we ensure that every element of our sheds reflects our commitment to superior craftsmanship. Our team of skilled artisans takes pride in their work, paying close attention to every nail, joint and finish to deliver a product that stands the test of time.</p></div>
      </div>
      <div class="pillar">
        <span class="pillar-icon">{icon("ruler", 22)}</span>
        <div><h3>Customisable products</h3>
        <p>We understand that every customer has unique needs and preferences. That&rsquo;s why we offer a wide range of customisable options to ensure that your product is perfectly tailored to your specific requirements. From size and layout to colour and design features, we provide the flexibility to create a shed that reflects your personal style and meets your functional needs. Our team works closely with you to understand your vision and bring it to life with bespoke solutions that are both practical and aesthetically pleasing.</p></div>
      </div>
      <div class="pillar">
        <span class="pillar-icon">{icon("hand", 22)}</span>
        <div><h3>Service and quality</h3>
        <p>At Blake&rsquo;s Sheds, service and quality are more than just words; they are the pillars of our business philosophy. We believe that exceptional service begins with understanding and respect. Our team is dedicated to providing a seamless and enjoyable experience from the initial consultation to the final installation. We take pride in our transparent communication, reliable timelines and professional conduct.</p></div>
      </div>
      <a class="btn btn-dark" href="/contact-us/">Order now {icon("arrow", 18)}</a>
    </div>
  </div>
</section>

<section class="section" aria-labelledby="gallery-home-h">
  <div class="wrap">
    <div class="section-head section-head-row">
      <div><h2 id="gallery-home-h">From our catalogue</h2>
      <p>A few of our custom builds. Every one can be made to your size and specification.</p></div>
      <a class="btn btn-dark" href="/services/">View all products {icon("arrow", 18)}</a>
    </div>
    <div class="showcase">
      <a href="/summer-houses/" class="show-item show-tall frame">
        {picture(HOME_INTERIOR, "(min-width: 900px) 380px, 92vw")}
        <span class="show-label">Garden room interiors {icon("arrow", 16)}</span>
      </a>
      <a href="/summer-houses/" class="show-item frame">
        {picture(SHOWCASE[0], "(min-width: 900px) 380px, 92vw")}
        <span class="show-label">Summer houses {icon("arrow", 16)}</span>
      </a>
      <a href="/pigeon-lofts/" class="show-item frame">
        {picture(SHOWCASE[1], "(min-width: 900px) 380px, 46vw")}
        <span class="show-label">Pigeon lofts {icon("arrow", 16)}</span>
      </a>
      <a href="/play-houses/" class="show-item frame">
        {picture(SHOWCASE[2], "(min-width: 900px) 380px, 46vw")}
        <span class="show-label">Play houses {icon("arrow", 16)}</span>
      </a>
      <a href="/fencing-and-gates/" class="show-item frame">
        {picture(SHOWCASE[3], "(min-width: 900px) 380px, 46vw")}
        <span class="show-label">Fencing and gates {icon("arrow", 16)}</span>
      </a>
    </div>
  </div>
</section>

<section class="section section-tint" aria-label="Product disclaimer">
  <div class="wrap narrow">{disclaimer_block()}</div>
</section>
{cta_band()}
'''
    page("/", "Blakes Sheds | Custom Sheds, Summer Houses & Pigeon Lofts in Dudley",
         "Blakes Sheds and Fencing, Dudley: custom size summer houses, sheds, pigeon lofts, play houses, kennels, hutches, fencing and gates, covering the whole of the West Midlands.",
         body, og_image(HERO, "home"), preload=preload_img(HERO, "(min-width: 1000px) 52vw, 100vw"))

def preload_img(orig, sizes):
    base = NAME[orig]
    srcset = ", ".join(f"/images/{base}-{w}.webp {w}w" for w in INFO[base]["widths"])
    return f'<link rel="preload" as="image" type="image/webp" imagesrcset="{srcset}" imagesizes="{sizes}" fetchpriority="high">\n'

def build_category(i):
    old, slug, name, short, intro = CATS[i]
    files = GALLERY[slug]
    prev_c = CATS[i - 1] if i > 0 else None
    next_c = CATS[i + 1] if i + 1 < len(CATS) else None
    items = ""
    for f in files:
        items += f'<li><a href="{largest(f)}" class="g-item" data-lightbox>{picture(f, "(min-width: 1100px) 360px, (min-width: 640px) 46vw, 48vw")}</a></li>'
    pn = '<nav class="pager wrap" aria-label="More products">'
    pn += (f'<a href="/{prev_c[1]}/" class="pager-link">{icon("arrow-left", 18)}<span><small>Previous</small>{html.escape(prev_c[2])}</span></a>'
           if prev_c else '<a href="/" class="pager-link">' + icon("arrow-left", 18) + '<span><small>Back to</small>Home</span></a>')
    pn += (f'<a href="/{next_c[1]}/" class="pager-link pager-next"><span><small>Next</small>{html.escape(next_c[2])}</span>{icon("arrow", 18)}</a>'
           if next_c else '<a href="/services/" class="pager-link pager-next"><span><small>Next</small>Services</span>' + icon("arrow", 18) + '</a>')
    pn += "</nav>"
    body = f'''
<section class="page-hero">
  <div class="wrap">
    <nav class="crumbs" aria-label="Breadcrumb"><ol><li><a href="/">Home</a></li><li><a href="/services/">Products</a></li><li aria-current="page">{html.escape(name)}</li></ol></nav>
    <h1 class="display">{html.escape(name)}</h1>
    <p class="lede">{html.escape(intro)} Every build is customisable in size and made to your specification.</p>
    <div class="hero-actions">
      <a class="btn btn-gold" href="/contact-us/">Order now {icon("arrow", 18)}</a>
      <a class="btn btn-ghost-light" href="tel:{BIZ["phone_e164"]}">{icon("phone", 18)} {BIZ["phone"]}</a>
    </div>
  </div>
</section>
<section class="section" aria-labelledby="gallery-h">
  <div class="wrap">
    <div class="section-head section-head-row">
      <h2 id="gallery-h">Our {html.escape(name.lower())}</h2>
      <p class="muted">{len(files)} photos &middot; tap a photo to enlarge</p>
    </div>
    <ul class="gallery">{items}</ul>
    <p class="gallery-note">Products shown have been painted or varnished for the website. {html.escape(DISCLAIMER_NOTE)}</p>
  </div>
</section>
{pn}
{cta_band()}
'''
    descs = {
        "summer-houses": "Custom size timber summer houses and garden rooms from Blakes Sheds in Dudley, built to order for customers across the West Midlands. See our gallery.",
        "sheds": "Made-to-measure timber garden sheds from Blakes Sheds, Dudley. Any size, built to your specification, covering the whole of the West Midlands.",
        "pigeon-lofts": "Custom built timber pigeon lofts of any size from Blakes Sheds in Dudley, West Midlands. Browse photos of our lofts and order yours.",
        "play-houses": "Timber play houses for children, made to your size by Blakes Sheds in Dudley. Browse our gallery and order across the West Midlands.",
        "dog-kennels-and-rabbit-hutches": "Custom size timber dog kennels and rabbit hutches from Blakes Sheds in Dudley, West Midlands. Browse photos and order yours.",
        "fencing-and-gates": "Timber fencing and gates from Blakes Sheds and Fencing in Dudley, covering the whole of the West Midlands. See photos of our work.",
    }
    titles = {
        "summer-houses": "Summer Houses & Garden Rooms, Made to Measure | Blakes Sheds",
        "sheds": "Custom Garden Sheds in Dudley, Any Size | Blakes Sheds",
        "pigeon-lofts": "Custom Pigeon Lofts, Built to Order | Blakes Sheds",
        "play-houses": "Timber Play Houses for the Garden | Blakes Sheds",
        "dog-kennels-and-rabbit-hutches": "Dog Kennels & Rabbit Hutches, Any Size | Blakes Sheds",
        "fencing-and-gates": "Fencing & Gates in Dudley and the West Midlands | Blakes Sheds",
    }
    gallery_ld = {"@type": "ImageGallery", "name": f"{name} by Blakes Sheds", "url": ORIGIN + f"/{slug}/",
                  "image": [ORIGIN + f"/images/{NAME[f]}.jpg" for f in files]}
    page(f"/{slug}/", titles[slug], descs[slug], body, og_image(files[0], slug),
         crumbs=[("Home", "/"), ("Products", "/services/"), (name, f"/{slug}/")], extra_ld=[gallery_ld])

def build_services():
    rows = ""
    for idx, (old, slug, name, short, intro) in enumerate(CATS):
        rows += f'''<li class="svc">
  <a href="/{slug}/" class="svc-link">
    <div class="svc-media frame">{picture(SERVICE_IMG[slug], "(min-width: 900px) 30vw, 92vw")}</div>
    <div class="svc-body"><span class="svc-num">{idx + 1:02d}</span><h2>{html.escape(name)}</h2><p>{html.escape(intro)}</p>
    <span class="cat-more">See {len(GALLERY[slug])} photos {icon("arrow", 16)}</span></div>
  </a>
</li>'''
    body = f'''
<section class="page-hero">
  <div class="wrap">
    <nav class="crumbs" aria-label="Breadcrumb"><ol><li><a href="/">Home</a></li><li aria-current="page">Services</li></ol></nav>
    <h1 class="display">Services</h1>
    <p class="lede">Summer houses, sheds, pigeon lofts, play houses, kennels and hutches, fencing and gates. All made to the size and specification you need.</p>
  </div>
</section>
<section class="section">
  <div class="wrap"><ul class="svc-list">{rows}</ul></div>
</section>
<section class="section section-tint" aria-label="Product disclaimer"><div class="wrap narrow">{disclaimer_block()}</div></section>
{cta_band()}
'''
    page("/services/", "Services: Sheds, Summer Houses, Lofts, Kennels & Fencing | Blakes Sheds",
         "Everything Blakes Sheds builds in Dudley: summer houses, sheds, pigeon lofts, play houses, dog kennels, rabbit hutches, fencing and gates, all made to measure.",
         body, og_image(SERVICE_IMG["summer-houses"], "services"), crumbs=[("Home", "/"), ("Services", "/services/")])

def build_contact():
    body = f'''
<section class="page-hero">
  <div class="wrap">
    <nav class="crumbs" aria-label="Breadcrumb"><ol><li><a href="/">Home</a></li><li aria-current="page">Contact us</li></ol></nav>
    <h1 class="display">Contact us</h1>
    <p class="lede">Tell us what you would like built and the size you need. We cover the whole of the West Midlands.</p>
  </div>
</section>
<section class="section">
  <div class="wrap contact-grid">
    <div class="contact-cards">
      <a class="contact-card" href="tel:{BIZ["phone_e164"]}">{icon("phone", 22)}<span><small>Call us</small>{BIZ["phone"]}</span></a>
      <a class="contact-card" href="mailto:{BIZ["email"]}">{icon("mail", 22)}<span><small>Email</small>{BIZ["email"]}</span></a>
      <a class="contact-card" href="{BIZ["maps"]}" rel="noopener">{icon("pin", 22)}<span><small>Find us</small>{BIZ["street"]}, {BIZ["town"]}, {BIZ["region"]} {BIZ["postcode"]}</span></a>
      <a class="contact-card" href="{BIZ["facebook"]}" rel="noopener">{icon("facebook", 22)}<span><small>Facebook</small>facebook.com/blakessheds</span></a>
      <div class="frame contact-logo">{picture(SIGN, "(min-width: 900px) 40vw, 92vw", alt="Blakes Sheds and Fencing sign")}</div>
    </div>
    <form class="form card" action="mailto:{BIZ["email"]}" method="post" enctype="text/plain" data-mailto-form="{BIZ["email"]}" aria-labelledby="form-h">
      <h2 id="form-h">Send us a message</h2>
      <p class="muted form-intro">This opens your email app with your message ready to send to {BIZ["email"]}.</p>
      <div class="field"><label for="f-name">Name</label><input id="f-name" name="name" type="text" autocomplete="name" required></div>
      <div class="field"><label for="f-phone">Phone number</label><input id="f-phone" name="phone" type="tel" autocomplete="tel" inputmode="tel"></div>
      <div class="field"><label for="f-email">Email</label><input id="f-email" name="email" type="email" autocomplete="email"></div>
      <div class="field"><label for="f-msg">Message</label><textarea id="f-msg" name="message" rows="6" required placeholder="What would you like built, and roughly what size?"></textarea></div>
      <button class="btn btn-gold btn-block" type="submit">Send {icon("arrow", 18)}</button>
      <p class="form-status" role="status" aria-live="polite" data-form-status></p>
    </form>
  </div>
</section>
<section class="section section-tint map-section" aria-labelledby="map-h">
  <div class="wrap">
    <div class="section-head section-head-row">
      <div><h2 id="map-h">Where to find us</h2>
      <p>{BIZ["street"]}, {BIZ["town"]}, {BIZ["region"]} {BIZ["postcode"]}</p></div>
    </div>
    <div class="map-frame">
      <iframe src="https://maps.google.com/maps?q=Salop%20Street%20Dudley%20DY1%203AY&amp;t=m&amp;z=15&amp;output=embed&amp;iwloc=near" title="Map showing Blakes Sheds and Fencing on Salop Street, Dudley, West Midlands DY1 3AY" loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen></iframe>
    </div>
    <p class="map-actions"><a class="btn btn-dark" href="{BIZ_DIRECTIONS}" rel="noopener">{icon("pin", 18)} Get directions</a></p>
  </div>
</section>
'''
    page("/contact-us/", "Contact Blakes Sheds, Dudley | Order a Custom Shed or Summer House",
         f"Contact Blakes Sheds and Fencing on {BIZ['phone']} or by email. Salop Street, Dudley, West Midlands DY1 3AY. Custom sheds, summer houses and more.",
         body, og_image(SIGN, "contact"), crumbs=[("Home", "/"), ("Contact us", "/contact-us/")])

def build_privacy():
    body = '''
<section class="page-hero page-hero-sm">
  <div class="wrap">
    <nav class="crumbs" aria-label="Breadcrumb"><ol><li><a href="/">Home</a></li><li aria-current="page">Privacy policy</li></ol></nav>
    <h1 class="display">Privacy policy</h1>
  </div>
</section>
<section class="section">
  <div class="wrap narrow prose">
    <h2>Committed to our customers&rsquo; privacy</h2>
    <p>At Blakes Sheds, we value your privacy and are committed to protecting your personal information. This policy outlines how we collect, use and safeguard your data.</p>
    <h3>Data collection</h3>
    <p>We may collect personal details such as your name, email, contact number and address when you engage with our services.</p>
    <h3>Usage of information</h3>
    <p>Your data helps us improve our services, process your orders and communicate with you effectively.</p>
    <h3>User rights</h3>
    <p>You have the right to access, correct or delete your personal data at any time. If you have any concerns regarding your privacy, please <a href="/contact-us/">contact us</a>.</p>
    <p>We take necessary measures to protect your data and ensure compliance with privacy regulations. Thank you for trusting Blakes Sheds with your information.</p>
  </div>
</section>
'''
    page("/privacy-policy/", "Privacy Policy | Blakes Sheds and Fencing",
         "How Blakes Sheds and Fencing in Dudley collects, uses and protects your personal information, and your rights over your data.",
         body, og_image(SIGN, "contact"), crumbs=[("Home", "/"), ("Privacy policy", "/privacy-policy/")])

def build_404():
    body = f'''
<section class="page-hero">
  <div class="wrap">
    <h1 class="display">Page not found</h1>
    <p class="lede">Sorry, that page has moved or no longer exists. Try one of our products below, or call us on {BIZ["phone"]}.</p>
    <div class="hero-actions"><a class="btn btn-gold" href="/">Go to the home page {icon("arrow", 18)}</a><a class="btn btn-ghost-light" href="/services/">See all products</a></div>
  </div>
</section>
'''
    page("/404/", "Page not found | Blakes Sheds", "This page could not be found on the Blakes Sheds website.",
         body, og_image(HERO, "home"), current="", is404=True)

# ---------------------------------------------------------------- static extras
def write_extras():
    shutil.copytree(os.path.join(SRC, "fonts"), os.path.join(OUT, "fonts"), dirs_exist_ok=True)
    os.makedirs(os.path.join(OUT, "css"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "js"), exist_ok=True)
    shutil.copy(os.path.join(SRC, "css", "style.css"), os.path.join(OUT, "css", "style.css"))
    shutil.copy(os.path.join(SRC, "js", "main.js"), os.path.join(OUT, "js", "main.js"))
    # favicons from the log-cabin logo, padded onto a square
    logo = ImageOps.exif_transpose(Image.open(os.path.join(SRC, "originals", LOGO))).convert("RGB")
    s = max(logo.size)
    sq = Image.new("RGB", (s, s), (43, 59, 39))
    sq.paste(logo, ((s - logo.size[0]) // 2, (s - logo.size[1]) // 2))
    sq.resize((180, 180), Image.LANCZOS).save(os.path.join(OUT, "apple-touch-icon.png"))
    sq.resize((192, 192), Image.LANCZOS).save(os.path.join(OUT, "icon-192.png"))
    sq.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, "icon-512.png"))
    sq.save(os.path.join(OUT, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
    open(os.path.join(OUT, "icon.svg"), "w").write(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#2b3b27"/>'
        '<path d="M10 30 32 12l22 18" fill="none" stroke="#e5970d" stroke-width="5" stroke-linejoin="round"/>'
        '<rect x="17" y="29" width="30" height="23" fill="#e5970d"/><rect x="28" y="36" width="8" height="16" fill="#2b3b27"/></svg>')
    json.dump({"name": "Blakes Sheds and Fencing", "short_name": "Blakes Sheds", "start_url": "/", "display": "browser",
               "background_color": "#faf7f0", "theme_color": "#2b3b27",
               "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},
                         {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"}]},
              open(os.path.join(OUT, "site.webmanifest"), "w"), indent=1)
    # sitemap (with image entries)
    today = datetime.date.today().isoformat()
    urls = []
    for path, *_ in PAGES:
        if path == "/404/":
            continue
        imgs = ""
        slug = path.strip("/")
        if slug in GALLERY:
            imgs = "".join(f"<image:image><image:loc>{ORIGIN}/images/{NAME[f]}.jpg</image:loc></image:image>" for f in GALLERY[slug])
        urls.append(f"<url><loc>{ORIGIN}{path}</loc><lastmod>{today}</lastmod>{imgs}</url>")
    open(os.path.join(OUT, "sitemap.xml"), "w").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' + "\n".join(urls) + "\n</urlset>\n")
    if INDEXABLE:
        robots = f"User-agent: *\nAllow: /\n\nSitemap: {ORIGIN}/sitemap.xml\n"
    else:
        robots = ("# DEVELOPMENT BUILD - search engines are blocked.\n"
                  "# At go-live set \"indexable\": true in site.config.json and rebuild (see README).\n"
                  "User-agent: *\nDisallow: /\n")
    open(os.path.join(OUT, "robots.txt"), "w").write(robots)
    # .htaccess (Hostinger / LiteSpeed / Apache)
    redirects = [
        ("/services-2/", "/services/"),
        ("/elementor-1821/", "/play-houses/"),
        ("/hello-world/", "/"),
        ("/home/", "/"),
    ]
    lines = ["# Generated by build.py - edit build.py, not this file.", "Options -Indexes", "DirectoryIndex index.html",
             "ErrorDocument 404 /404.html", "", "<IfModule mod_rewrite.c>", "RewriteEngine On",
             "# Never serve the deploy checkout's git metadata", "RewriteRule (^|/)\\.git(/|$) - [R=404,L]",
             "# Force HTTPS", "RewriteCond %{HTTPS} !=on", "RewriteCond %{HTTP:X-Forwarded-Proto} !https",
             "RewriteRule ^ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]",
             "# Drop www", "RewriteCond %{HTTP_HOST} ^www\\.(.+)$ [NC]", "RewriteRule ^ https://%1%{REQUEST_URI} [L,R=301]",
             "# Old WordPress URLs"]
    for a, b in redirects:
        lines.append(f"RewriteRule ^{a.strip('/')}/?$ {b} [L,R=301]")
    lines.append("# Old WordPress image URLs -> new optimised copies (keeps Google Images links working)")
    for orig, base in NAME.items():
        stem = re.escape(os.path.splitext(orig)[0])
        lines.append(f"RewriteRule ^wp-content/uploads/\\d{{4}}/\\d{{2}}/{stem}(-\\d+x\\d+|-scaled)?\\.jpe?g$ /images/{base}.jpg [L,R=301,NC]")
    lines += ["# WordPress attachment pages and feeds", "RewriteRule ^wp-\\d+/?$ / [L,R=301]",
              "RewriteRule ^(feed|comments/feed|wp-login\\.php|wp-admin)(/.*)?$ / [L,R=301]",
              "# Pretty URLs without trailing slash", "RewriteCond %{REQUEST_FILENAME} !-f",
              "RewriteCond %{REQUEST_FILENAME}/index.html -f", "RewriteRule ^(.*[^/])$ /$1/ [L,R=301]",
              "</IfModule>", "",
              "<IfModule mod_headers.c>",
              'Header always set X-Content-Type-Options "nosniff"',
              'Header always set Referrer-Policy "strict-origin-when-cross-origin"',
              'Header always set X-Frame-Options "SAMEORIGIN"',
              'Header always set Permissions-Policy "camera=(), microphone=(), geolocation=()"',
              ]
    if not INDEXABLE:
        lines.append('# DEVELOPMENT BUILD: remove by setting "indexable": true in site.config.json and rebuilding')
        lines.append('Header always set X-Robots-Tag "noindex, nofollow"')
    lines += ['<FilesMatch "\\.(webp|jpe?g|png|svg|ico|woff2)$">', 'Header set Cache-Control "public, max-age=31536000, immutable"', "</FilesMatch>",
              '<FilesMatch "\\.(css|js)$">', 'Header set Cache-Control "public, max-age=604800"', "</FilesMatch>",
              '<FilesMatch "\\.html$">', 'Header set Cache-Control "public, max-age=0, must-revalidate"', "</FilesMatch>",
              "</IfModule>", "",
              "<IfModule mod_deflate.c>",
              "AddOutputFilterByType DEFLATE text/html text/css application/javascript text/xml application/xml image/svg+xml application/manifest+json",
              "</IfModule>",
              "AddType application/manifest+json .webmanifest", "AddType image/webp .webp", "AddType font/woff2 .woff2", ""]
    open(os.path.join(OUT, ".htaccess"), "w").write("\n".join(lines))
    # image map for the record
    json.dump({orig: f"/images/{base}.jpg" for orig, base in NAME.items()}, open(os.path.join(ROOT, "image-map.json"), "w"), indent=1)

def main():
    global VERSION
    css = open(os.path.join(SRC, "css", "style.css")).read() + open(os.path.join(SRC, "js", "main.js")).read()
    import hashlib
    VERSION = hashlib.sha1(css.encode()).hexdigest()[:8]
    for d in os.listdir(OUT) if os.path.isdir(OUT) else []:
        if d != "images":
            p = os.path.join(OUT, d)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    os.makedirs(OUT, exist_ok=True)
    process_images()
    build_home()
    for i in range(len(CATS)):
        build_category(i)
    build_services()
    build_contact()
    build_privacy()
    build_404()
    write_extras()
    print(f"Built {len(PAGES)} pages, {len(NAME)} photos -> {OUT}")
    if not INDEXABLE:
        print("\n" + "!" * 72 + "\n  DEVELOPMENT BUILD: noindex is ON (site.config.json \"indexable\": false).\n"
              "  Set it to true and rebuild before pointing blakessheds.com at this site.\n" + "!" * 72)

if __name__ == "__main__":
    main()
