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
            f'aria-label="Résumé (PDF, opens in a new tab)">Résumé {icon("out", 15)}</a>')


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
                  [("projects", "Work"), ("experience", "Experience"), ("about", "About"), ("contact", "Contact")])
    brand = (SRC / "favicon.svg").read_text("utf-8").replace('<svg ', '<svg class="rk" aria-hidden="true" ')
    metadata = '<meta name="robots" content="noindex">' if path == "404.html" else f'<link rel="canonical" href="{url}">'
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
<a class="brand" href="/" aria-label="{e(PRO['name'])}, home">{brand}<span>Mechanical<br>Engineering</span></a>
<nav aria-label="Main"><div id="nav-links">{nav}</div>{resume_link('resume')}
<button type="button" id="menu" aria-controls="nav-links" aria-expanded="false" aria-label="Menu" hidden>
{icon("menu", 23)}{icon("close", 21)}</button></nav>
</header>
<main id="main">{body}</main>
<footer class="foot bound"><p>{e(PRO['name'])} <span>Mechanical engineering / {e(PRO['location'])}</span></p>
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
    return (f'<video controls preload="{preload}" playsinline poster="{poster}" '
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
    style = "cad" if im["src"].endswith(".png") else "photo"
    if placement == "cover":
        with Image.open(ROOT / im["src"]) as original:
            if original.width > original.height * 2:
                style += " panorama"
    return (f'<figure class="still {style}">{zoom(im, sizes, placement != "cover")}'
            f'<figcaption>{e(im["caption"])}</figcaption></figure>')


def drawing(eye):
    """Registration marks and leaders in the same 660 × 470 coordinate space as the CAD views."""
    views = [
        ("Assembly", [(419, 58, 492, 31, 629, "Curved linkage"), (469, 269, 534, 316, 629, "12T gear pair")]),
        ("Section", [(326, 42, 420, 30, 629, "Lid linkage"), (405, 355, 497, 390, 629, "SG90 servo")]),
        ("Gears", [(177, 158, 100, 80, 24, "12 teeth"), (177, 312, 273, 414, 444, "1:1 ratio")]),
    ]
    panels, buttons = [], []
    for i, (label, tags) in enumerate(views):
        im = eye["images"][i]
        pic, _ = picture(im["src"], im["alt"], "/", "(min-width: 1500px) 410px, (min-width: 741px) 29vw, 59vw", lazy=i > 0)
        leaders = ""
        for x, y, bend, base, end, text in tags:
            leaders += (f'<path d="M{x} {y}L{bend} {base}H{end}"/><circle cx="{x}" cy="{y}" r="5"/>'
                        f'<text x="{end}" y="{base - 8}" text-anchor="{"start" if end < bend else "end"}">{text.upper()}</text>')
        panels.append(f'<div id="view-{i}" class="view"{"" if i == 0 else " hidden"}>{pic}'
                      f'<svg class="leaders" viewBox="0 0 660 470" aria-hidden="true">{leaders}</svg></div>')
        buttons.append(f'<button type="button" aria-pressed="{str(i == 0).lower()}" aria-controls="view-{i}">{label}</button>')
    return f"""<figure class="drawing">
<div class="sheet" aria-live="polite">
<svg class="draft" viewBox="0 0 660 470" aria-hidden="true">
<circle cx="330" cy="229" r="199" stroke-dasharray="5 5"/><circle cx="330" cy="229" r="209"/>
<path d="M24 229H636M330 0V464" stroke-dasharray="13 4 2 4"/>
<path d="M8 16h12m-6 -6v12 M640 16h12m-6 -6v12 M8 450h12m-6 -6v12 M640 450h12m-6 -6v12"/>
</svg>{''.join(panels)}</div>
<figcaption><a class="drawing-name" href="{project_link(eye)}"><b>01</b> {e(eye["title"])} {icon(size=15)}</a>
<div class="options" role="group" aria-label="Eye drawing view" hidden>{''.join(buttons)}</div></figcaption>
</figure>"""


def work():
    rows = []
    for i, p in enumerate(PROJECTS, 1):
        rows.append(f"""<a class="row" href="{project_link(p)}">
<span class="number small">{i:02d}</span><strong>{e(p["title"])}</strong><span class="sub">{e(p["card"])}</span>
<span class="kind small">{e(p["kind"])}</span>{icon(size=21)}</a>""")
    projects = f"""<section id="projects" class="bound">
<header class="heading"><h2>Selected work</h2>
<button class="link" id="show-all" type="button" aria-controls="more-projects" aria-expanded="false" hidden>
<span>All {len(rows)} projects</span>{icon()}</button></header>
{''.join(rows[:4])}
<details id="more-projects">
<summary><span>{len(rows)-4} more projects</span><span>Show selected work</span>{icon('plus')}</summary>
{''.join(rows[4:])}</details></section>"""
    builds = ""
    for g in C["cad_gallery"]["items"]:
        im = dict(g["image"], caption=g["title"] + " / " + g["size"] + ". " + g["notes"])
        builds += f"""<article class="cad">{zoom(im, '(min-width: 741px) 30vw, 89vw')}
<h3>{e(g["title"])}</h3><p class="measure">{e(g["size"])}</p><p>{e(g["purpose"])}</p></article>"""
    return projects + f"""<section class="bench bound"><h2>{e(C["cad_gallery"]["heading"])}</h2>
<div class="builds">{builds}</div></section>"""


def experience():
    jobs = ""
    for j in C["experience"]:
        group = f'<span>{e(j["group"])}</span>' if j.get("group") else ""
        studies = "".join(f'<a class="link" href="{project_link(BY_SLUG[s])}">{e(BY_SLUG[s]["title"])}{icon(size=16)}</a>'
                          for s in j.get("projects", []))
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
    eye = BY_SLUG["animatronic-eye-mech"]
    demo = eye["videos"][0]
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
<div class="actions"><a class="solid" href="#projects">Explore work {icon('down')}</a>
<a class="lineplay" href="/{demo['src']}" id="play">{icon('play')}Play eye demo</a></div></div>
{drawing(eye)}</section>
{work()}{experience()}{education()}{profile()}
<dialog class="demo" aria-labelledby="demo-heading">
<header><h2 id="demo-heading">{e(eye["title"])}</h2>
<button type="button" data-close aria-label="Close video">{icon("close", 22)}</button></header>
{video(demo)}<p>{e(demo["title"])}</p>
<a class="link" href="{project_link(eye)}">Open the case study {icon()}</a></dialog>"""
    page("index.html", SITE["title"], SITE["description"], body,
         extra=f'<script type="application/ld+json">{json.dumps(ld)}</script>')


def cover(p):
    ref = p["cover"]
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
    for block in p["story"]:
        story += f'<div><h2>{e(block["heading"])}</h2><p>{e(block["text"])}</p></div>'
    media = []
    for kind in ("image", "video"):
        for n in range(len(p[kind + "s"])):
            if {kind: n} not in (p["cover"], art):
                media.append(figure(p, {kind: n}, "gallery"))
    single = media.pop() if len(media) == 1 else ""
    gallery = (f'<section class="gallery"><h2>Project gallery</h2><div>{"".join(media)}</div></section>' if media else "")
    nav = ""
    for rel, j, arrow in [("Previous", i - 1, "left"), ("Next", i + 1, "right")]:
        if 0 <= j < len(PROJECTS):
            q = PROJECTS[j]
            nav += (f'<a class="{rel.lower()}" href="{project_link(q)}"><span class="small">'
                    f'{icon(arrow)}{rel} project</span>{e(q["title"])}</a>')
    home = "/#projects" if i < 4 else "/#more-projects"
    note = f'<p class="note">{e(p["intro"])}</p>' if p.get("intro") else ""
    title_class = ' class="long-title"' if max(map(len, p["title"].split())) > 13 else ""
    body = f"""<article class="case bound">
<a class="link return" href="{home}">{icon('left')} {"Selected work" if i < 4 else "All projects"}</a>
<div class="intro"><div><p class="small">{e(p['meta'])}</p><h1{title_class}>{e(p["title"])}</h1>
<p class="dek">{e(p["lead"])}</p><p class="result">{e(p["result"])}</p></div>
{cover(p)}</div>{note}
<div class="story">{story}</div>
{project_details(p, single)}{gallery}
<nav class="pager" aria-label="More projects">{nav}</nav></article>"""
    og = f"assets/img/og/{p['slug']}.jpg"
    visual = "image" in p["cover"] or "video" in p["cover"]
    src = p["images"][p.get("share_image", p["cover"].get("image", 0))]["src"] if visual else None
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
    urls = ["/"] + [project_link(p) for p in PROJECTS]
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
    for d in ("assets/video", "projects"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    shutil.copytree(SRC / "assets", OUT / "assets", dirs_exist_ok=True)
    shutil.copy2(SRC / "favicon.svg", OUT / "favicon.svg")
    shutil.copy2(ROOT / SITE["resume_pdf"], OUT / SITE["resume_pdf"])
    home()
    for i, p in enumerate(PROJECTS):
        project(i, p)
    extras()
    print(f"Built {len(PROJECTS) + 2} pages into {OUT}")


if __name__ == "__main__":
    main()
