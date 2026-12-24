#!/usr/bin/env python3
"""Build the static portfolio into site/ from src/content.json.  Usage: python build.py"""
import html
import json
import shutil
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
SRC, OUT = ROOT / "src", ROOT / "site"
WIDTHS = (600, 1600)
C = json.loads((SRC / "content.json").read_text("utf-8"))
SITE, PRO = C["site"], C["profile"]
BASE = SITE["base_url"].rstrip("/")
PROJECTS = C["projects"]
BY_SLUG = {p["slug"]: p for p in PROJECTS}
ASSET_VERSION = sha256(b"".join((SRC / f).read_bytes() for f in
                               ("assets/style.css", "assets/script.js", "favicon.svg"))).hexdigest()[:10]
e = html.escape


def _open(src):
    return ImageOps.exif_transpose(Image.open(ROOT / src)).convert("RGB")


def _save(im, dest, src):
    """Save without EXIF/GPS metadata; skip if dest is newer than src."""
    if dest.exists() and dest.stat().st_mtime >= (ROOT / src).stat().st_mtime:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.suffix == ".webp":
        im.save(dest, "WEBP", quality=80, method=6)
    else:
        im.save(dest, "JPEG", quality=82, optimize=True, progressive=True)


def _font(size, bold=False):
    """Segoe UI on Windows, DejaVu Sans on Linux (GitHub Actions), else Pillow's built-in font."""
    names = ("segoeuib.ttf", "DejaVuSans-Bold.ttf") if bold else ("segoeui.ttf", "DejaVuSans.ttf")
    for name in names + tuple(f"/usr/share/fonts/truetype/dejavu/{n}" for n in names[1:]):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def resize(src):
    """Write web sizes of an image; return {"w", "h", "files": {width: stem}} with stems relative to site/."""
    src_p = ROOT / src
    stem = f"assets/img/{src_p.parent.name}/{src_p.stem}"
    with Image.open(src_p) as raw:
        w, h = ImageOps.exif_transpose(raw).size
    full = None
    files = {}
    for target in WIDTHS:
        tw = min(target, w)
        files[tw] = f"{stem}-{tw}"
        for ext in ("webp", "jpg"):
            dest = OUT / f"{stem}-{tw}.{ext}"
            if dest.exists() and dest.stat().st_mtime >= src_p.stat().st_mtime:
                continue
            full = full or _open(src)
            _save(full.resize((tw, round(h * tw / w)), Image.LANCZOS), dest, src)
    return {"w": w, "h": h, "files": files}


def picture(src, alt, root, sizes, lazy=True):
    r = resize(src)
    srcset = lambda ext: ", ".join(f"{root}{s}.{ext} {w}w" for w, s in r["files"].items())
    big = root + r["files"][max(r["files"])]
    load = ' loading="lazy"' if lazy else ' fetchpriority="high"'
    return (f'<picture><source type="image/webp" srcset="{srcset("webp")}" sizes="{sizes}">'
            f'<img src="{big}.jpg" srcset="{srcset("jpg")}" sizes="{sizes}" width="{r["w"]}" height="{r["h"]}"'
            f' alt="{e(alt)}"{load} decoding="async"></picture>'), big


def items(lst):
    out = []
    for it in lst:
        if isinstance(it, str):
            out.append(f"<li>{e(it)}</li>")
        else:
            out.append(f"<li>{e(it['text'])}{items(it['items'])}</li>")
    return "<ul>" + "".join(out) + "</ul>"


def slugify(text):
    return "".join(c if c.isalnum() else "-" for c in text.lower()).strip("-").replace("--", "-")


def share_card(title, dest, src=None, category=None):
    """Build a 1200 × 630 link card from public project media and the site's palette."""
    ink, paper, accent = "#191c19", "#f7f6f0", "#f54b18"
    bg, fg = (paper, ink) if src else (ink, paper)
    card = Image.new("RGB", (1200, 630), bg)
    draw = ImageDraw.Draw(card)
    if src:
        art = _open(src)
        art.thumbnail((472, 356))
        x, y = 894 - art.width // 2, 319 - art.height // 2
        if Path(src).suffix == ".png":
            art = ImageChops.multiply(art, Image.new("RGB", art.size, bg))
        card.paste(art, (x, y))
    draw.line((66, 118, 1134, 118), fill=fg, width=2)
    draw.line((66, 520, 1134, 520), fill=fg, width=2)
    draw.rectangle((66, 60, 89, 83), fill=accent)
    draw.text((108, 53), "MECHANICAL ENGINEERING", font=_font(26, True), fill=fg)
    draw.text((66, 544), PRO["name"] if category else PRO["location"], font=_font(28, True), fill=fg)
    draw.text((1134, 544), BASE.removeprefix("https://"), font=_font(28), anchor="ra", fill=fg)
    if category:
        label_size = 23
        while draw.textlength(category.upper(), _font(label_size, True)) > 550 and label_size > 12:
            label_size -= 1
        draw.text((66, 153), category.upper(), font=_font(label_size, True), fill=fg)
    max_width = 545 if src else 1050
    for size in range(94, 29, -2):
        font = _font(size, True)
        lines = [""]
        for word in title.replace("-", "- ").split():
            separator = "" if lines[-1].endswith("-") else " "
            line = (lines[-1] + separator + word).strip()
            if lines[-1] and draw.textlength(line, font) > max_width:
                lines.append(word)
            else:
                lines[-1] = line
        if max(draw.textlength(s, font) for s in lines) <= max_width and len(lines) * size * 1.12 < 290:
            break
    y = (344 if category else 305) - (len(lines) - 1) * size * .56
    for line in lines:
        draw.text((62, y), line, font=font, anchor="lm", fill=fg)
        y += size * 1.12
    dest.parent.mkdir(parents=True, exist_ok=True)
    card.save(dest, "JPEG", quality=90, optimize=True)


ICONS = {
    "right": "M4 12h16m-7-7 7 7-7 7",
    "left": "M20 12H4m7 7-7-7 7-7",
    "out": "M5 19 19 5M6 5h13v13",
    "down": "M12 3v17m-7-7 7 7 7-7",
    "up": "M12 21V4m-7 7 7-7 7 7",
    "menu": "M4 8h16M4 16h16",
    "close": "m5 5 14 14M5 19 19 5",
    "plus": "M5 12h14M12 5v14",
    "play": "m8 5 11 7-11 7Z",
}


def icon(name="right", size=18):
    style = 'fill="currentColor"' if name == "play" else 'fill="none" stroke="currentColor" stroke-width="1.8"'
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" {style} '
            f'stroke-linecap="round" stroke-linejoin="round"><path d="{ICONS[name]}"/></svg>')


def project_link(p):
    # Cloudflare Pages serves the .html output at its extensionless URL.
    return f'/projects/{p["slug"]}'


def resume_link(css="link"):
    return (f'<a href="/{SITE["resume_pdf"]}" class="{css}" target="_blank" rel="noopener" '
            f'aria-label="Resume (PDF, opens in a new tab)">Resume {icon("out", 15)}</a>')


def viewer():
    return f"""<dialog class="viewer" aria-label="Image viewer">
<div class="viewer-tools"><span class="small" role="status"></span>
<a class="original link" target="_blank" rel="noopener">Full size {icon("out", 15)}</a>
<button type="button" data-close aria-label="Close image viewer">{icon("close", 22)}</button></div>
<figure><img alt=""><figcaption></figcaption></figure>
<div class="stepper">
<button type="button" aria-label="Previous image">{icon("left", 23)}</button>
<button type="button" aria-label="Next image">{icon("right", 23)}</button>
</div></dialog>"""


def page(path, title, desc, body, og="assets/img/og.jpg", extra=""):
    url = BASE + "/" + path.removesuffix("index.html").removesuffix(".html")
    home = "" if path == "index.html" else "/"
    nav = "".join(f'<a href="{home}#{anchor}">{title}</a>' for anchor, title in
                  [("projects", "Work"), ("ai-test", "AI test"), ("experience", "Experience"), ("about", "About"), ("contact", "Contact")])
    brand = (SRC / "favicon.svg").read_text("utf-8").replace('<svg ', '<svg class="rk" aria-hidden="true" ')
    metadata = '<meta name="robots" content="noindex">' if path == "404.html" else f'<link rel="canonical" href="{url}">'
    if any(p["category"] == "archive" and path == f'projects/{p["slug"]}.html' for p in PROJECTS):
        metadata += '<meta name="robots" content="noindex">'
    html_ = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{metadata}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(SITE['title'])}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{BASE}/{og}">
<meta name="theme-color" content="#f7f6f0">
<link rel="icon" href="/favicon.svg?v={ASSET_VERSION}" type="image/svg+xml">
<link rel="preload" href="/assets/fonts/space-grotesk.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/inter.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/style.css?v={ASSET_VERSION}">
<script src="/assets/script.js?v={ASSET_VERSION}" defer></script>
{extra}
</head>
<body id="top">
<a class="skip" href="#main">Skip to content</a>
<header class="mast bound">
<a class="brand" href="/" aria-label="{e(PRO['name'])}, home">{brand}<span>Mechanical design<br>+ Applied AI</span></a>
<nav aria-label="Main"><div id="nav-links">{nav}</div>{resume_link('resume')}
<button type="button" id="menu" aria-controls="nav-links" aria-expanded="false" aria-label="Menu" hidden>
{icon("menu", 23)}{icon("close", 21)}</button></nav>
</header>
<main id="main">{body}</main>
<footer class="foot bound"><p>{e(PRO['name'])} <span>Mechanical design &amp; applied AI / {e(PRO['location'])}</span></p>
<div><a href="{home}#about">About</a><a href="{home}#contact">Contact</a>{resume_link()}
<a class="link" href="#top" aria-label="Back to top">{icon("up")}</a></div></footer>
{viewer() if 'class="zoom' in body else ''}
</body>
</html>
"""
    dest = OUT / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html_, "utf-8")


def zoom(im, sizes, lazy=True):
    pic, big = picture(im["src"], im["alt"], "/", sizes, lazy)
    caption = im.get("caption") or im["alt"]
    return (f'<a class="zoom" href="{big}.jpg" data-caption="{e(caption)}">{pic}'
            f'<span class="magnify">{icon("plus")}<span class="sr-only">Enlarge image</span></span></a>')


def video(v, lazy=True):
    r = resize(v["poster"])
    poster = "/" + r["files"][max(r["files"])] + ".jpg"
    name = Path(v["src"]).stem
    shutil.copy2(ROOT / v["src"], OUT / v["src"])
    preload = "none" if lazy else "metadata"
    loop = " loop muted data-loop" if v.get("loop") else ""
    return (f'<video controls{loop} preload="{preload}" playsinline poster="{poster}" '
            f'width="{r["w"]}" height="{r["h"]}" aria-label="{e(v["label"])}">'
            f'<source src="/{v["src"]}" type="video/mp4">'
            f'<track kind="captions" src="/assets/video/{name}.vtt" srclang="en" label="English">'
            f'<a href="/{v["src"]}">Open the video</a></video>')


def figure(p, ref, placement):
    if "video" in ref:
        v = p["videos"][ref["video"]]
        return f'<figure class="film">{video(v, placement != "cover")}<figcaption>{e(v["title"])}</figcaption></figure>'
    im = p["images"][ref["image"]]
    sizes = ("(min-width: 1100px) 435px, (min-width: 741px) 44vw, 92vw"
             if placement == "gallery" else "(min-width: 1500px) 660px, (min-width: 741px) 44vw, 92vw")
    style = "cad" if im["src"].endswith(".png") and "/ai/" not in im["src"] else "photo"
    if placement == "cover":
        with Image.open(ROOT / im["src"]) as original:
            if original.width > original.height * 2 or im.get("natural_height"):
                style += " natural-height"
    return (f'<figure class="still {style}">{zoom(im, sizes, placement != "cover")}'
            f'<figcaption>{e(im["caption"])}</figcaption></figure>')


EYE_VIEWS = [
        ("Assembly", [(419, 58, 492, 31, 629, "Curved linkage"), (469, 269, 534, 316, 629, "12T gear pair")]),
        ("Section", [(326, 42, 420, 30, 629, "Lid linkage"), (405, 355, 497, 390, 629, "SG90 servo")]),
        ("Gears", [(177, 158, 100, 80, 24, "12 teeth"), (177, 312, 273, 414, 444, "1:1 ratio")]),
]


def drawing(p, *, detail=False):
    """Registration marks and leaders in the same coordinate space as the CAD views: 660 wide, 470 high or the project's own height."""
    own = p.get("drawing")
    views = [(v["label"], v["leaders"]) for v in own["views"]] if own else EYE_VIEWS
    images = [v["image"] for v in own["views"]] if own else p["images"]
    h = own["height"] if own else 470
    mid, r = h // 2 if own else 229, own["circle"] if own else 199
    name = own["name"] if own else "Eye"
    panels, buttons = [], []
    for i, (label, tags) in enumerate(views):
        im = images[i]
        pic, _ = picture(im["src"], im["alt"], "/", "(min-width: 1500px) 410px, (min-width: 741px) 29vw, 59vw", lazy=i > 0)
        leaders = ""
        for x, y, bend, base, end, text in tags:
            leaders += (f'<path d="M{x} {y}L{bend} {base}H{end}"/><circle cx="{x}" cy="{y}" r="5"/>'
                        f'<text x="{end}" y="{base - 8}" text-anchor="{"start" if end < bend else "end"}">{text.upper()}</text>')
        panels.append(f'<div id="view-{i}" class="view"{"" if i == 0 else " hidden"}>{pic}'
                      f'<svg class="leaders" viewBox="0 0 660 {h}" aria-hidden="true">{leaders}</svg></div>')
        buttons.append(f'<button type="button" aria-pressed="{str(i == 0).lower()}" aria-controls="view-{i}">{label}</button>')
    label = ('<span class="drawing-name">CAD views</span>' if detail else
             f'<a class="drawing-name" href="{project_link(p)}"><b>01</b> {e(p["title"])} {icon(size=15)}</a>')
    return f"""<figure class="drawing{' tall' if own else ''}">
<div class="sheet" aria-live="polite">
<svg class="draft" viewBox="0 0 660 {h}" aria-hidden="true">
<circle cx="330" cy="{mid}" r="{r}" stroke-dasharray="5 5"/><circle cx="330" cy="{mid}" r="{r + 10}"/>
<path d="M24 {mid}H636M330 0V{h - 6}" stroke-dasharray="13 4 2 4"/>
<path d="M8 16h12m-6 -6v12 M640 16h12m-6 -6v12 M8 {h - 20}h12m-6 -6v12 M640 {h - 20}h12m-6 -6v12"/>
</svg>{''.join(panels)}</div>
<figcaption>{label}
<div class="options" role="group" aria-label="{e(name)} drawing view" hidden>{''.join(buttons)}</div></figcaption>
</figure>"""


def model_data():
    return e(json.dumps(json.loads((SRC/'cnc.json').read_text('utf8')),separators=(',',':')))



def replay():
    calls=json.loads((SRC/'tool-trace.json').read_text('utf8'))
    return f"""<div class="replay" data-replay="{e(json.dumps(calls,ensure_ascii=False,separators=(',',':')))}" hidden>
<div class="track" role="group" aria-label="Replay reconstructed from the recorded SOLIDWORKS run">
<button type="button" class="run-play" aria-label="Play tool calls">{icon("play",21)}<svg aria-hidden="true" viewBox="0 0 20 20" width="17" height="17"><path fill="currentColor" d="M4 2h4v16H4ZM12 2h4v16h-4Z"/></svg></button>
<button type="button" class="run-prev" aria-label="Previous tool call">{icon("left",17)}</button>
<span class="readout">01 / 14</span>
<input type="range" aria-label="Recorded tool call" min="1" max="{len(calls)}" value="1">
<button type="button" class="run-next" aria-label="Next tool call">{icon("right",17)}</button>
<button type="button" class="run-end" aria-label="Close replay">{icon("close",18)}</button>
</div>
<div class="run-data"><span class="run-name"></span><time></time></div>
</div>"""


def cnc_replay():
    label = f'<button class="drawing-name" type="button" data-show-run title="Replay 14 tool calls reconstructed from the recorded SOLIDWORKS log">{icon("play",17)} Replay run</button>'
    return f"""<figure class="plate cnc" data-cnc="{model_data()}">
<div class="machining">
<svg class="plot-grid" viewBox="0 0 660 470" aria-hidden="true">
<path d="M8 16h12m-6 -6v12 M640 16h12m-6 -6v12 M8 453h12m-6 -6v12 M640 453h12m-6 -6v12"/>
<path d="M23 232H637 M330 18V447" stroke-dasharray="12 4 2 4"/>
<circle cx="330" cy="232" r="208" stroke-dasharray="6 6"/></svg>
<canvas width="1650" height="1175" tabindex="0" role="img" aria-label="Rotate the 120 × 80 × 30 mm CNC test part with arrow keys or drag">A CNC test block with two pockets and four drilled holes.</canvas>
<svg viewBox="0 0 660 470" class="cnc-notes" aria-hidden="true">
<g class="big"><path/><circle r="5"/><text></text></g>
<g class="wall"><path/><circle r="5"/><text text-anchor="end"></text></g>
<g class="drilling"><path/><circle r="7"/><text></text></g>
</svg>
<button data-reset type="button" aria-label="Reset orientation" title="Reset orientation"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 10a9 9 0 1 1 1.6 7M3 4v6h6"/></svg><span>Reset view</span></button>
<span class="drag small">Drag to rotate</span><span class="trace-tag" hidden>Log reconstruction</span></div>
<figcaption>{label}{replay()}
<div class="modes" role="group" aria-label="Model revision">
<button type="button" data-rev="0" aria-pressed="false">Original</button>
<button type="button" data-rev="1" aria-pressed="true">AI edit</button>
<button type="button" data-rev="2" aria-pressed="false">Fit study</button></div></figcaption>
<p class="cnc-state" aria-live="polite">AI edit — Eight corners rounded. The wall grew from 0.7 to 3.7 mm.</p>
</figure>"""


def inspection():
    ref = f'<a class="link" href="/assets/cad/ClaudeSW-CNC-study.zip" download="ClaudeSW-CNC-study.zip">STEP files &amp; tests {icon("down",16)}</a>'
    return f"""<section class="lab" id="fit">
<header class="heading"><h2>Will it still fit?</h2>{ref}</header>
<div class="test-grid" data-fit="{model_data()}" data-widths="{e((SRC/'widths.json').read_text('utf8').strip())}">
<div class="lab-copy"><p class="small">Follow-up test / CAD interference</p>
<h3>The thicker wall cost 3 mm of space.</h3>
<p>After the run, I used Codex to test a new requirement. A 24 × 10 × 8 mm insert had to fit the pocket with at least 0.25 mm of clearance.</p>
<p>Shifting the pocket 3 mm inward works if the insert moves too. Lock the insert to see the collision, or try seven pocket widths at the original center.</p>
<div class="choice"><span class="small">Design</span><div class="modes" role="group" aria-label="Select design for the fit test">
<button type="button" data-edit="0" aria-pressed="false">Original</button>
<button type="button" data-edit="1" aria-pressed="true">AI edit</button>
<button type="button" data-edit="2" aria-pressed="false">Shifted</button>
<button type="button" data-edit="3" aria-pressed="false">Try widths</button></div></div>
<div class="choice location-control"><span class="small">Insert</span><div class="modes" role="group" aria-label="Insert location">
<button type="button" data-at="center" aria-pressed="true">Follow pocket</button>
<button type="button" data-at="fixed" aria-pressed="false">Lock position</button></div></div>
<div class="choice width-control" hidden><span class="small">Width</span><div class="width-tools">
<button data-narrow type="button" aria-label="Narrow by 0.5 mm">−</button>
<input type="range" min="0" max="6" value="4" step="1" aria-label="Pocket width at the original insert position">
<button data-widen type="button" aria-label="Widen by 0.5 mm">+</button>
<output class="width-number">11.0 mm</output></div></div>
</div>
<figure class="section-view">
<svg viewBox="0 0 540 269" class="plan" role="img" aria-label="Top view of the small pocket and rectangular insert">
<defs>
<pattern id="stock-lines" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><path d="M0 0 V8" stroke="#71756e" stroke-width="1.1"/></pattern>
<mask id="interference" maskUnits="userSpaceOnUse" x="0" y="0" width="540" height="269"><rect width="540" height="269" fill="white"/><rect class="pocket-shape" x="105" width="330" fill="black"/></mask></defs>
<path d="M38 235V43H502V235" fill="url(#stock-lines)" stroke="#424841" stroke-width="1.3"/>
<path d="M38 43H502" stroke="#191c19" stroke-width="2.3"/>
<text x="270" y="27" text-anchor="middle">OUTSIDE EDGE</text>
<rect class="pocket-shape" x="105" width="330" fill="#f7f6f0" stroke="#191c19" stroke-width="2"/>
<rect class="gauge" x="138" width="264" height="110" fill="#c7d1d7" stroke="#343d40" stroke-width="1.5"/>
<rect class="gauge" x="138" width="264" height="110" fill="#f54b18" mask="url(#interference)"/>
<path d="M270 32V236" stroke="#3c4949" stroke-dasharray="11 4 2 4" />
<path class="center" stroke="#3c4949" stroke-dasharray="11 4 2 4"/>
<path class="size-line" fill="none" stroke="#181d1a"/>
<text class="size" x="80" text-anchor="middle" stroke="#f7f6f0" stroke-width="5" paint-order="stroke">9 MM</text>
<rect x="71" y="251" width="12" height="12" fill="#c7d1d7" stroke="#434a4a"/>
<text x="94" y="262">24 × 10 INSERT</text>
<rect x="296" y="251" width="12" height="12" fill="#f54b18"/>
<text x="319" y="262">INTERFERENCE</text></svg>
<figcaption aria-live="polite"><div><span>Wall thickness</span><b class="fit-wall">3.7 mm</b></div>
<div><span>Fit check</span><b class="fit-outcome reject">192.19 mm³ overlap</b></div>
<p class="test-message">The 9 mm opening is narrower than the 10 mm gauge.</p></figcaption>
</figure></div></section>"""



def molding():
    # Each highlighted face list is the output from one rule on the enclosure.
    data=e((SRC/'housing.json').read_text('utf8').strip())
    reviews=[
        ('Ribs', 'Rib thickness', 'Two ribs and a false match',
         'ClaudeSW flagged three ribs. The two long ribs measure 1.6 mm across, or 80% of the wall thickness. The third feature is a snap arm.',
         'The arm has to flex and hold the cover shut. I’d check retention force before changing its thickness.'),
        ('Vents', 'Wall thickness', 'Five bars under a millimeter',
         'Six slots leave five strips of plastic just 0.8 mm wide. The checker flagged all five strips against its 1.2 mm minimum for ABS.',
         'Spacing the slots farther apart would thicken the strips. I’d check the available space and airflow before moving them.'),
        ('Pilot holes', 'Blind hole depth', 'Four bores, eight diameters deep',
         'All four corner posts have a 2.5 mm pilot hole that runs 20 mm deep. Each hole needs a long, narrow pin in the mold.',
         'The screw determines how much of that depth is useful. I’d verify engagement before shortening the holes.'),
        ('Undercuts', 'Mold release', 'The port and the latch',
         'For a mold opening along the Y axis, ClaudeSW flagged six faces. Four form the side port. Two belong to the snap hook.',
         'Opening the port to the rim could simplify the mold. The latch is a separate decision because its lip keeps the cover in place.')
    ]
    buttons=''.join(f'<button type="button" data-group="{i}" aria-pressed="{str(i==0).lower()}" aria-controls="review-{i}">{e(name)}</button>' for i,(name,*_) in enumerate(reviews))
    items=''.join(f'<div id="review-{i}"{"" if i==0 else " hidden"}><p class="small">0{i+1} / {e(tag)}</p><h3>{e(title)}</h3><p>{e(first)}</p><p>{e(second)}</p></div>' for i,(_,tag,title,first,second) in enumerate(reviews))
    return f"""<section class="housing" id="molding" data-housing="{data}" aria-labelledby="housing-title">
<header><p class="small">Injection molding / ABS enclosure</p><h2 id="housing-title">When is a rib a latch?</h2>
<p>I tested ClaudeSW’s molding rules on five STEP parts. This electronics enclosure shows why the feature’s job matters as much as its shape.</p></header>
<div class="mold-view">
<figure><div class="machining">
<svg class="plot-grid" viewBox="0 0 660 470" aria-hidden="true"><path d="M8 16h12m-6 -6v12 M640 16h12m-6 -6v12 M8 453h12m-6 -6v12 M640 453h12m-6 -6v12"/>
<path d="M23 232H637 M330 18V447" stroke-dasharray="12 4 2 4"/><circle cx="330" cy="232" r="208" stroke-dasharray="6 6"/></svg>
<canvas width="1320" height="940" tabindex="0" role="img" aria-label="Electronics enclosure. Drag or use arrow keys to rotate.">Electronics enclosure with the faces flagged by the manufacturing rules.</canvas>
<svg viewBox="0 0 660 470" class="cnc-notes" aria-hidden="true"></svg>
<button data-home-view disabled type="button" aria-label="Reset housing view">Reset view</button><span class="drag small">Drag to rotate</span></div>
<figcaption><span>110 × 70 × 32 mm</span><span>Flagged faces</span></figcaption></figure>
<div class="mold-picker"><div class="modes" role="group" aria-label="Inspect a molding finding">{buttons}</div>
<div class="mold-result" aria-live="polite" aria-atomic="true">{items}</div></div></div>
<div class="repeat"><b>Repeat check</b><p>Two mesh resolutions returned the same eight groups of findings on this enclosure. One thickness estimate shifted from 6.6 to 7.3 mm. Both runs also flagged a possible undercut on a control part designed without one.</p></div>
</section>"""


def rubric():
    rows = [('Correctness',3),('Coverage',3),('Reasoning',2),('Structure',1),('Honesty',1)]
    return ('<figure class="rubric"><p class="small">Scoring rubric / 10 points</p>' +
        ''.join(f'<div><span>{k}</span><span class="points" aria-hidden="true">'+'<i></i>'*n+f'</span><b>{n}</b></div>' for k,n in rows)+
        '<figcaption>Maximum points per category</figcaption></figure>')


def holdout():
    # A schematic miniature to show why each test project must be isolated.
    return """<figure class="holdout">
<p class="small">Leave one project out</p><div class="schematic">
<div><span>Reference projects</span><div class="slips"><b>A</b><b>B</b><b>C</b></div></div>
<svg width="47" height="46" viewBox="0 0 47 46" aria-hidden="true"><path d="M2 23H42L34 15M42 23L34 31" fill="none" stroke="currentColor" stroke-width="2"/></svg>
<div><span>Test project</span><div class="slips"><b>D</b></div></div>
</div><p class="held-note">Estimate D before revealing its quote.</p>
<div class="modes folds" role="group" aria-label="Example project to exclude">
<button type="button" data-held="A" aria-pressed="false">A</button><button type="button" data-held="B" aria-pressed="false">B</button>
<button type="button" data-held="C" aria-pressed="false">C</button><button type="button" data-held="D" aria-pressed="true">D</button></div>
<figcaption>Choose a project to hold out. The letters stand in for real projects. Supplier quotes stay private.</figcaption></figure>"""


def studio_map():
    illustration=(SRC/'studio.svg').read_text('utf8')
    states=[
        ('Art request','Claude sends a sprite brief and the game’s style guide to Codex. A preview comes back to Discord. Gemini is another option for artwork.'),
        ('Review','Either partner can ask for changes. If a second preview arrives, approving the first one has no effect.'),
        ('Local GPU','We can check progress from a phone, stop after a checkpoint and resume the same job. Only one job can claim the GPU at a time.')
    ]
    tabs=''.join(f'<button type="button" aria-pressed="{str(i==0).lower()}" data-flow="{i}">{label}</button>' for i,(label,_) in enumerate(states))
    description=''.join(f'<p{"" if i==0 else " hidden"}>{e(note)}</p>' for i,(_,note) in enumerate(states))
    return f"""<figure class="station" data-view="0">
    {illustration}
    <figcaption><div class="flow-control"><span class="small">Example</span>
    <div class="modes" role="group" aria-label="Explore the Discord workflow">{tabs}</div></div>
    <div class="flow-note" aria-live="polite">{description}</div></figcaption></figure>"""


def studio_evidence():
    # Display only aggregate outcomes from the matched control, with no game inputs or private identifiers.
    counts=json.loads((SRC/'ballot.json').read_text('utf8'))
    cells=''.join(f'<i class="{code}"></i>'*count for code,count in counts.items())
    key=''.join(f'<div><i class="{code}"></i><span>{label}</span><b>{counts[code]}</b></div>' for code,label in
        [('adapted','LoRA preferred'),('base','Base preferred'),('either','Both fine'),('neither','Neither')])
    return f"""<section class="vote-report" id="comparison">
    <header><p class="small">Local model evaluation / 32 × 32 sprites</p>
    <h2>Did the style training help?</h2></header>
    <div class="vote-columns">
    <div class="vote-copy">
    <p>We trained a LoRA, a small set of weights that adapts an image model to our art style. For 100 briefs, we generated one sprite with the LoRA and one without. We kept the prompt, model and random seed the same for each pair.</p>
    <p>One reviewer in our studio compared each pair without knowing which image used the LoRA. The LoRA version won 67 times and the base model won 15. The reviewer had no preference on 18 pairs.</p>
    <p>Style was only part of the decision. Just 18 of the 100 adapted sprites passed every automated pixel check, compared with 13 without the LoRA. We kept human review in the workflow.</p>
    </div>
    <figure class="voting">
    <div class="ballot-grid" aria-hidden="true">{cells}</div>
    <div class="vote-key"><p class="small">100 blind comparisons</p>{key}</div>
    <figcaption>Each square represents one pair of sprites. The colors show one reviewer’s preference.</figcaption>
    </figure></div></section>
    <aside class="feature-link"><a href="/projects/studio-tools" class="link">See Rack &amp; Ruin and Pixel Studio {icon()}</a></aside>"""


def motion(p, key="motion"):
    """Simulated motions as short silent loops: the first large and the rest in a row, or the get-ups two by two."""
    d = p[key]
    films = "".join(f'<li>{video(dict(p["videos"][v["video"]], loop=True))}<h3>{e(v["title"])}</h3><p>{e(v["text"])}</p></li>' for v in d["films"])
    return f"""<section class="history motion" id="{key}"><header><p class="small">{e(d["label"])}</p><h2>{e(d["heading"])}</h2>
<p>{e(d["text"])}</p></header><ol class="films{' pairs' if key == 'getup' else ''}">{films}</ol></section>"""


def history(p):
    """Design iterations: each version of one part as CAD and as stress, then the whole robot."""
    d = p["history"]
    part, whole = d["part"], d["whole"]
    small = "(min-width: 741px) 18vw, 44vw"
    li = "".join(f"""<li>{zoom({"src": v["cad"], "alt": f'{part["name"]}, {v["title"]}, CAD'}, small)}{zoom({"src": v["fea"], "alt": f'{part["name"]}, {v["title"]}, stress at full servo torque'}, small)}
<p class="factor{' low' if float(v["factor"]) < part["target"] else ''}">{v["factor"]}</p><h3>{e(v["title"])}</h3><p>{e(v["text"])}</p></li>""" for v in part["versions"])
    ro = "".join(f"""<li>{zoom({"src": v["src"], "alt": f'The whole robot, {v["title"]}'}, "(min-width: 901px) 21vw, 44vw")}<h3>{e(v["title"])}</h3><p>{e(v["text"])}</p></li>""" for v in whole["versions"])
    return f"""<section class="history" id="iterations"><header><p class="small">{e(part["label"])}</p><h2>{e(part["heading"])}</h2>
<p>{e(part["text"])}</p></header>
<ol class="parts">{li}</ol><p class="scale"><span>Unloaded</span><i></i><span>At breaking strength</span></p></section>
<section class="history"><header><p class="small">{e(whole["label"])}</p><h2>{e(whole["heading"])}</h2>
<p>{e(whole["text"])}</p></header><ol class="robots">{ro}</ol></section>"""


def report(p):
    if p.get("history"):
        return (motion(p) if p.get("motion") else "") + (motion(p, "getup") if p.get("getup") else "") + history(p)
    slug = p['slug']
    if slug == 'studio-discord':
        return studio_evidence()
    if slug == 'claudesw':
        fields=[('Major findings','4','1'),('Wall thickness','0.7 mm','3.7 mm'),('Sharp inside corners','8','0'),('Minor findings','5','5'),('Rebuild errors','0','0')]
        rows="".join(f'<tr><th scope="row">{a}</th><td>{b}</td><td>{d}</td></tr>' for a,b,d in fields)
        return f"""<section class="report run"><div><p class="small">Recorded SOLIDWORKS run</p>
<h2>14 tool calls in 40 seconds</h2>
<p>Claude inspected the feature tree, ran the manufacturing checks, changed one sketch dimension and applied two sets of fillets. It checked the part again before reporting the result. The replay reconstructs the log one call at a time.</p>
<p>Nine of ten evaluation checks passed. The one miss was a 300-word response against a 250-word limit. The 120 × 80 × 30 mm envelope and the four hole centers and diameters held.</p></div>
<table><caption class="small">CNC review / saved results</caption><thead><tr><th scope="col">Measurement</th><th scope="col">Original</th><th scope="col">AI edit</th></tr></thead><tbody>{rows}</tbody></table></section>
{inspection()}
<section class="report checks"><div><p class="small">Independent CAD checks</p><h2>Can the cutter reach?</h2>
<p>I reconstructed the two parts from the SOLIDWORKS log and tested the pockets with ideal Ø8 and Ø6 mm cutters approaching from above. The original square corners left 242 mm³ beyond reach. Rounding them brought that volume to zero.</p></div>
<div><p class="small">Scope of the test</p><h2>Why 11 mm won</h2>
<p>Of seven widths, only 11 mm met the clearance target without a wall warning. At 10.5 mm, the flat sides left 0.25 mm each, but the corners left just 0.21 mm. At 11.5 mm, the wall was too thin for its height. The 11 mm design kept the insert in place with a 0.46 mm minimum gap.</p></div></section>
{molding()}"""

    if slug == 'interview-practice':
        return """<section class="report practice"><div><h2>A practice round</h2>
<p>Two brackets have the same outside dimensions. One has a deeper pocket. What would you check before choosing the lighter one?</p><p class="small">Illustrative example / fixed feedback</p></div>
<div class="answers"><details><summary>“I’d choose the lighter one.” <span>+</span></summary><p>Mass alone leaves out how the bracket carries load. Start with the supports, the load direction and the allowable deflection.</p></details>
<details><summary>“I’d compare both under the same load.” <span>+</span></summary><p>Good starting point. Explain which dimensions affect bending stiffness and how you would check the stress near the pocket corners.</p></details></div></section>"""
    if slug == 'studio-tools':
        return f'<aside class="feature-link"><a href="{p["external"]}" target="_blank" rel="noopener" class="solid">Visit MR Studio {icon("out")}</a></aside>'
    if slug == 'ai-cost-estimator':
        return f'<aside class="feature-link"><a href="/projects/cost-estimation-tool" class="link">See my earlier board game estimator {icon()}</a></aside>'
    return ''


def estimator_test():
    case = BY_SLUG["ai-cost-estimator"]
    return f"""<section class="bound lab estimator" id="ai-test">
<header class="heading"><h2>Testing an AI estimate</h2>
<a class="link" href="{project_link(case)}">Read the case study {icon()}</a></header>
<div class="test-grid"><div class="lab-copy">
<p class="small">Hasbro / Cost engineering</p>
<h3>Could the estimator see the answer?</h3>
<p>I found two ways the estimator could see the answer. The reference library still included test quotes, and a lookup could fill in missing costs from the very project we were pricing.</p>
<p>To test the estimator, I kept every quote from the test project out of the reference set. Across 29 estimates in one collectible segment, mean error ranged from 6.8% to 7.6%.</p>
</div>{holdout()}</div></section>"""


def work():
    rows = []
    for i, p in enumerate(PROJECTS, 1):
        group = p["category"]
        include = ("featured " if p["featured"] else "") + group
        rows.append(f"""<a class="row" href="{project_link(p)}" data-group="{include}">
<span class="number small">{i:02d}</span><strong>{e(p["title"])}</strong><span class="sub">{e(p["card"])}</span>
<span class="kind small">{e(p["kind"])}</span>{icon(size=21)}</a>""")
    filters = [("featured","Selected"),("ai","Applied AI"),("mechanical","Mechanical"),("all","All work")]
    buttons = "".join(f'<button type="button" data-filter="{value}" aria-pressed="{str(i==0).lower()}">{text}</button>' for i,(value,text) in enumerate(filters))
    projects=f"""<section id="projects" class="bound">
<header class="heading portfolio-head"><h2>Projects</h2>
<div class="modes filters" aria-label="Filter projects" role="group" hidden>{buttons}</div></header>
<span class="sr-only" role="status" id="filter-status"></span>
<div class="project-list">{''.join(rows)}</div>
<button class="link list-end" type="button" hidden>View all {len(rows)} projects {icon('down',16)}</button>
</section>"""
    builds = ""
    for g in C["cad_gallery"]["items"]:
        im = dict(g["image"], caption=g["title"] + " / " + g["size"] + ". " + g["notes"])
        builds += f"""<article class="cad">{zoom(im, '(min-width: 741px) 30vw, 89vw')}
<h3>{e(g["title"])}</h3><p class="measure">{e(g["size"])}</p><p>{e(g["purpose"])}</p></article>"""
    return projects + estimator_test() + f"""<section class="bench bound"><h2>{e(C["cad_gallery"]["heading"])}</h2>
<div class="builds">{builds}</div></section>"""


def experience():
    jobs = ""
    for j in C["experience"]:
        group = f'<span>{e(j["group"])}</span>' if j.get("group") else ""
        studies = "".join(f'<a class="link" href="{project_link(BY_SLUG[s])}">{e(BY_SLUG[s]["title"])}{icon(size=16)}</a>'
                          for s in j.get("projects", []))
        if j.get("external"):
            studies += f'<a class="link" href="{e(j["external"])}" target="_blank" rel="noopener">MR Studio {icon("out",16)}</a>'
        jobs += f"""<li class="job">
<div class="when"><p class="small">{e(j["date"])}</p><p>{e(j["location"])}</p></div>
<div><h3>{e(j["org"])}</h3><p>{e(j["title"])}{group}</p></div>
<div class="job-text"><p>{e(j["highlight"])}</p><details>
<summary>Role details {icon("plus",16)}</summary>{items(j["bullets"])}{studies}</details></div></li>"""
    return f"""<section id="experience" class="bound">
<header class="heading"><h2>Experience</h2>{resume_link()}</header><ol>{jobs}</ol></section>"""


def education():
    ed = C["education"]
    capstone = BY_SLUG["micro-supercapacitor-capstone"]
    rows = ""
    for s in C["skills"]:
        case = BY_SLUG[s["example"]]
        rows += (f'<details><summary>{e(s["label"])} {icon("plus")}</summary>{items(s["items"])}'
                 f'<a class="link" href="{project_link(case)}">{e(case["title"])}{icon()}</a></details>')
    return f"""<section id="skills" class="bound">
<header class="heading"><h2>Education &amp; skills</h2></header>
<div class="education"><div><p class="small">{e(ed["location"])} &nbsp; / &nbsp; {e(ed["date"])}</p>
<h3>{e(ed["school"])}</h3><p>{e(ed["degree"])}</p>
<p class="honors">{' &nbsp; / &nbsp; '.join(map(e, ed["honors"]))}</p>
<a class="link" href="{project_link(capstone)}">Senior capstone {icon()}</a></div>
<div class="skills">{rows}<details><summary>Coursework {icon("plus")}</summary>{items(ed["courses"])}</details></div>
</div></section>"""


def profile():
    photos = ""
    for im in [PRO["headshot"], *PRO["hobbies"]]:
        pic, _ = picture(im["src"], im["alt"], "/", "(min-width: 741px) 300px, 58vw")
        photos += pic
    about = "".join(f"<p>{e(s)}</p>" for s in [*PRO["about"], PRO["hobbies_text"]])
    email = e(PRO["email"])
    phone = e(PRO["phone"])
    return f"""<section id="about" class="bound">
<header class="heading"><h2>About me</h2></header>
<div class="bio"><div class="photos">{photos}</div>
<div>{about}<a href="/projects/guitar-capo" class="link">See the four capo prints {icon()}</a></div></div></section>
<section class="contact bound" id="contact">
<div><p class="small">Contact</p><h2>Let’s talk<span>.</span></h2><p class="dek">{e(PRO["contact"])}</p></div>
<div class="addresses"><div class="email"><a href="mailto:{email}">{email}</a>
<button class="link" type="button" id="copy" hidden>Copy email</button><span role="status"></span></div>
<a href="tel:+1{phone.replace('.', '')}">{phone}{icon('out')}</a>
<a href="{e(PRO["linkedin"])}">LinkedIn {icon('out')}</a></div></section>"""


def home():
    first, last = PRO["name"].split(" ", 1)
    ld = {"@context": "https://schema.org", "@type": "Person", "name": PRO["name"], "jobTitle": PRO["headline"],
          "email": "mailto:" + PRO["email"], "url": BASE + "/", "sameAs": [PRO["linkedin"]],
          "affiliation": {"@type": "CollegeOrUniversity", "name": C["education"]["school"]},
          "address": {"@type": "PostalAddress", "addressLocality": "Boston", "addressRegion": "MA"}}
    body = f"""<section class="opening bound">
<div class="greeting">
<p class="small">{e(PRO['location'])} &nbsp; / &nbsp; {e(PRO['available'])}</p>
<h1>{e(first)}<br>{e(last)}<span>.</span></h1>
<p class="dek">{e(PRO['pitch'])}</p>
<div class="actions"><a class="solid" href="#projects">View projects {icon('down')}</a></div></div>
{drawing(PROJECTS[0])}</section>
{work()}{experience()}{education()}{profile()}"""
    page("index.html", SITE["title"], SITE["description"], body,
         extra=f'<script type="application/ld+json">{json.dumps(ld)}</script>')


def cover(p):
    ref = p["cover"]
    if "custom" in ref:
        if ref["custom"] == "cnc":
            return cnc_replay()
        return {"holdout": holdout, "rubric": rubric, "studio": studio_map}[ref["custom"]]()
    if "impact" in ref:
        d = ref["impact"]
        return f"""<div class="impact"><p class="small">{e(d['label'])}</p>
<b>{e(d["value"])}</b><p>{e(d["unit"])}</p><strong>{e(d["footer"])}</strong></div>"""
    if "readings" in ref:
        rows = "".join(f"<tr><th scope=\"row\">{e(k)}</th><td>{e(v)}</td></tr>" for k, v in ref["readings"])
        return f"""<div class="impact"><table>
<caption class="small">Measured time constants</caption><tbody>{rows}</tbody></table></div>"""
    return figure(p, ref, "cover")


def project_details(p, extra_figure=""):
    summary = "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in p["summary"].items()
                      if k not in ("Problem", "Result", "Date"))
    secs = ""
    for n, sec in enumerate(p["sections"], 1):
        sid = slugify(sec["heading"])
        secs += f"""<details id="{sid}"><summary><span class="small">{n:02d}</span>
{e(sec.get("label", sec["heading"]))}{icon("plus")}</summary>{items(sec["items"])}</details>"""
    return f"""<section class="details">
<h2>Project details</h2><div class="specs"><div><dl>{summary}</dl>{extra_figure}</div>
<div class="sections">{secs}</div></div></section>"""


def project(i, p):
    art = p.get("illustration")
    story = figure(p, art, "story") if art else ""
    if p['slug']=='animatronic-eye-mech':
        story = drawing(p, detail=True)
    for block in p["story"]:
        story += f'<div><h2>{e(block["heading"])}</h2><p>{e(block["text"])}</p></div>'
    media = []
    for kind in ("image", "video"):
        for n in range(len(p[kind + "s"])):
            if {kind: n} not in (p["cover"], art) or (p["slug"] == "animatronic-eye-mech" and kind == "image"):
                media.append(figure(p, {kind: n}, "gallery"))
    single = media.pop() if len(media) == 1 else ""
    gallery = (f'<section class="gallery"><h2>Project gallery</h2><div>{"".join(media)}</div></section>' if media else "")
    nav = ""
    for rel, j, arrow in [("Previous", i - 1, "left"), ("Next", i + 1, "right")]:
        if 0 <= j < len(PROJECTS):
            q = PROJECTS[j]
            if q["category"] == "archive":
                continue
            nav += (f'<a class="{rel.lower()}" href="{project_link(q)}"><span class="small">'
                    f'{icon(arrow)}{rel} project</span>{e(q["title"])}</a>')
    home = "/#projects" if p["featured"] else "/#all-work"
    note = f'<p class="note">{e(p["intro"])}</p>' if p.get("intro") else ""
    title_class = ' class="long-title"' if max(map(len, p["title"].split())) > 13 or p.get("category") == "ai" else ""
    jumps=(f'<div class="jump"><a class="link" href="#fit">Try the fit test {icon("down",15)}</a><a class="link" href="#molding">Inspect an enclosure {icon("down",15)}</a></div>' if p['slug']=='claudesw' else '')
    if p.get("history"):
        watch = f'<a class="link" href="#motion">Watch it walk {icon("down",15)}</a>' if p.get("motion") else ""
        jumps = f'<div class="jump">{watch}<a class="link" href="#iterations">See the design iterations {icon("down",15)}</a></div>'
    if p["slug"] == "studio-discord":
        jumps = f'<div class="jump"><a class="link" href="#comparison">See the LoRA results {icon("down",15)}</a></div>'
    body = f"""<article class="case bound">
<a class="link return" href="{home}">{icon('left')} Projects</a>
<div class="intro"><div><p class="small">{e(p['meta'])}</p><h1{title_class}>{e(p["title"])}</h1>
<p class="dek">{e(p["lead"])}</p><p class="result">{e(p["result"])}</p>{jumps}</div>
{cover(p)}</div>{note}
<div class="story">{story}</div>
{report(p)}{project_details(p, single)}{gallery}
<nav class="pager" aria-label="More projects">{nav}</nav></article>"""
    og = f"assets/img/og/{p['slug']}.jpg"
    visual = "image" in p["cover"] or "video" in p["cover"]
    src = p["images"][p.get("share_image", p["cover"].get("image", 0))]["src"] if visual else None
    if p['slug']=='claudesw':
        src='assets/img/ai/cnc-original.jpg'
    share_card(p["title"], OUT / og, src, p["meta"])
    page(f"projects/{p['slug']}.html", f"{p['title']} | {SITE['title']}",
         f"{p['lead']} {p['result']}", body, og=og)


def extras():
    body = f"""<section class="bound notfound">
<p class="small">Error 404</p><h1>Page not found<span>.</span></h1>
<p class="dek">This page has moved or the link is incomplete.</p>
<div class="actions"><a class="solid" href="/#projects">Explore work {icon()}</a>
<a class="link" href="/">Home {icon()}</a></div></section>"""
    page("404.html", f"Page not found | {SITE['title']}", SITE["description"], body)
    urls = ["/"] + [project_link(p) for p in PROJECTS if p["category"] != "archive"]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + "".join(f"<url><loc>{BASE}{u}</loc></url>\n" for u in urls) + "</urlset>\n", "utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", "utf-8")
    (OUT / ".nojekyll").write_text("", "utf-8")
    # Security headers, read by Cloudflare Pages. The CSP allows only this site's own files.
    (OUT / "_headers").write_text("""/*
  Strict-Transport-Security: max-age=31536000; includeSubDomains
  Content-Security-Policy: default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'self'; form-action 'none'; frame-ancestors 'none'; upgrade-insecure-requests
  X-Frame-Options: DENY
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=()
  Cross-Origin-Opener-Policy: same-origin
""", "utf-8")
    share_card(PRO["name"], OUT / "assets/img/og.jpg", SITE["og_image"])


def main():
    for d in ("assets/video", "projects", "assets/img/ai"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    shutil.copytree(SRC / "assets", OUT / "assets", dirs_exist_ok=True)
    shutil.copy2(SRC / "favicon.svg", OUT / "favicon.svg")
    shutil.copy2(ROOT / SITE["resume_pdf"], OUT / SITE["resume_pdf"])
    study = Path("assets/cad/ClaudeSW-CNC-study.zip")
    (OUT / study.parent).mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / study, OUT / study)
    home()
    for i, p in enumerate(PROJECTS):
        project(i, p)
    extras()
    print(f"Built {len(PROJECTS) + 2} pages into {OUT}")


if __name__ == "__main__":
    main()
