# Robert Kimball – portfolio site

A static website built from one content file by one small Python script. No frameworks and no npm.

```
portfolio/
  src/content.json        ← site copy, project order, media and case studies
  src/assets/style.css    ← Assembly Drawing design and responsive layouts
  src/assets/script.js    ← drawing controls, menus, copy email and viewers
  src/assets/fonts/       ← local fonts and licenses
  src/assets/video/       ← English WebVTT captions, named after each MP4
  src/favicon.svg         ← RK monogram used in the header and browser tab
  assets/img/             ← full-size source images
  assets/video/           ← project videos (MP4)
  assets/Robert_Kimball_Resume.pdf
  build.py                ← generates site/
  preview.py              ← optional local server for extensionless URLs
  site/                   ← generated output, excluded from git
```

## 1. Edit content

Edit `src/content.json` and rebuild. Each project uses `featured` for the selected list and `category` for the filters. An archived experiment appears only in All work and stays out of the sitemap. Each project keeps its original slug so old links work. The same order drives previous and next links.

- `profile` holds the introduction, availability, contact information and photos. `education`, `skills` and `experience` hold the resume sections. Use a project slug for each skill group's `example`. Each job displays its `highlight` first and keeps the full `bullets` and related project links in a disclosure.
- The studio diagram lives in `src/studio.svg`. Its comparison grid uses the aggregate counts in `src/ballot.json`.
- The archived CAD study uses `src/cnc.json`, `src/tool-trace.json`, `src/housing.json` and `src/widths.json`. Its download is `assets/cad/ClaudeSW-CNC-study.zip`.
- The homepage drawing uses the first three images of `animatronic-eye-mech` in assembly, section and gear order. If their framing changes, check the SVG leaders in `drawing()` in `build.py`.
- Each project uses `title`, `kind` and `card` in the work list. The case study opens with `meta`, `lead`, `result` and `cover`. Add an optional `intro` for a separate note. `story` holds two short explanations with an optional shared `illustration`.
- Reference images and videos with zero-based positions, e.g. `{"image": 1}` for the second image or `{"video": 0}` for the first video. Covers may instead use `impact` or `readings` for text-only results. Remaining media become a gallery or a single image in Project details.
- Each image needs `src`, `alt` and `caption`. Each video needs `src`, `poster`, `label`, `title` and a matching caption file in `src/assets/video/`. The share card uses the cover image or the first image for videos. Set `share_image` to choose a different image index. Text-only covers get text-only share cards.
- The project specification table uses `summary` fields other than Problem, Result and Date, which are covered in the introduction. Each technical section uses its `heading` to generate a stable link and accepts an optional shorter `label` and an `items` list with nested bullets.
- `cad_gallery` holds the smaller workbench builds. `site.base_url` and `site.og_image` set the production domain and homepage sharing image.

To update the resume, replace `assets/Robert_Kimball_Resume.pdf` (keep the name) and rebuild.

## 2. Build

Needs Python 3.9+ and Pillow (one-time install):

```
python -m pip install pillow
python build.py
```

The build writes `site/`: `index.html`, one page per project in `projects/`, `404.html`, `sitemap.xml`, `robots.txt`, `_headers` (security headers Cloudflare Pages sends with every page; the content policy only allows the site's own files, so new external scripts, fonts or embeds must be added there), the favicon, and resized images (600 px and 1600 px, JPEG + WebP). EXIF data, including phone GPS locations, is removed from every image. Unchanged images are skipped, so rebuilds are fast.

## 3. Preview locally

```
python preview.py
```

Open http://127.0.0.1:8000/ and press Ctrl+C in the terminal to stop. This server maps clean project addresses such as `/projects/benchpress` to the corresponding HTML file and serves the custom 404 page for missing links. Cloudflare Pages provides those routes in production.

## 4. Publish for free

### How this site is published now

The source lives at https://github.com/rkimball2021-hue/portfolio. Every push to `main` runs `.github/workflows/deploy.yml`, which runs `build.py` and uploads `site/` to Cloudflare Pages (robertlkimball.com). Watch it under the repo's **Actions** tab or with `gh run watch`.

```
git add -p
git status
git commit -m "Describe the change"
git push
```

The workflow needs the repo secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` and the repo variable `CLOUDFLARE_PROJECT` (the Cloudflare Pages project name), under **Settings → Secrets and variables → Actions**.

The options below are the original manual alternatives.

### Option A: GitHub Pages

1. Create a free GitHub account, then a **public** repository named `<your-username>.github.io`.
2. Easiest: on the repository page click **Add file → Upload files**, drag in everything *inside* `site/` (not the folder itself), and commit.
3. Go to **Settings → Pages**, set *Source* to "Deploy from a branch", branch `main`, folder `/ (root)`. After a minute the site is live at `https://<your-username>.github.io`.
4. To update: rebuild, then upload the changed files again.

Automatic option: put this whole `portfolio/` folder in the repository instead and set *Settings → Pages → Source* to **GitHub Actions**. The included `.github/workflows/pages.yml` runs `build.py` and publishes `site/` on every push.

Note: use a user site (`<username>.github.io`) or a custom domain. On a project sub-path (`<username>.github.io/portfolio/`) everything works except the links on the 404 page.

### Option B: Netlify drag and drop

1. Sign up at https://app.netlify.com (free).
2. **Sites → Add new site → Deploy manually**, then drag the `site/` folder onto the page.
3. You get a `*.netlify.app` address. Rename it under **Site configuration → Change site name**. To update, drag the new `site/` folder onto **Deploys**.

## 5. Custom domain (about $12–20/year)

1. Buy a domain (e.g. Cloudflare Registrar, Namecheap, Porkbun).
2. **GitHub Pages:** *Settings → Pages → Custom domain* → enter `www.yourname.com` and save. At your registrar, add DNS records:
   - `CNAME` `www` → `<your-username>.github.io`
   - for the bare domain, four `A` records `@` → `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`

   When the check passes, tick **Enforce HTTPS**. (GitHub's current list of IPs is in its "Managing a custom domain" docs.)
3. **Netlify:** *Domain management → Add a domain* and follow the DNS steps it shows (HTTPS is automatic).
4. Set `site.base_url` in `src/content.json` to the new address, rebuild, and publish again.
5. Update the "Portfolio" link on your resume and LinkedIn.
