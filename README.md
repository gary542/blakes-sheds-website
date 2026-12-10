# Blakes Sheds and Fencing: website

A fast, static replacement for the WordPress site at **https://blakessheds.com**, built by AgentEngines.

> ## ⚠️ This is currently a DEVELOPMENT build, so search engines are blocked
> `site.config.json` has `"indexable": false`. While that's set:
> * every page has `<meta name="robots" content="noindex, nofollow">`
> * `robots.txt` says `Disallow: /`
> * `.htaccess` sends an `X-Robots-Tag: noindex, nofollow` header
>
> **At go-live you must flip that one switch** (see the [Go-live checklist](#go-live-checklist)). If you skip it, Google won't index the new site.

## What's in here

| Path | What it is |
| --- | --- |
| `build.py` | The whole site generator: page content, layout, SEO tags, JSON-LD, image pipeline, sitemap, robots and .htaccess |
| `site.config.json` | **The go-live switch** (`indexable`) and the canonical domain |
| `src/css/style.css`, `src/js/main.js` | Styles and a small amount of progressive-enhancement JS (menu, photo viewer, contact form). Every page works without JS. |
| `src/fonts/` | Self-hosted Vast Shadow, Roboto Slab and Roboto (SIL Open Font License), so there are no Google Fonts requests |
| `src/originals/` | **136 photos** from the old site at the largest size WordPress held (no WP thumbnails). The 5 social-media images from the old home page were removed on 9 Dec 2026 at Gary's request. |
| `src/old-site-images.json` | Which old page each photo came from, its original URL and its alt text |
| `image-map.json` | Old file name → new optimised file |
| `site/` | **The built website.** Pure static files, committed so it can be deployed as is. |

The stack is plain HTML, CSS and a little vanilla JS. There's no framework, no tracking, no analytics, no cookies and no third-party requests.

## Build

Requires Python 3.9+ and Pillow (`pip install pillow`).

```bash
python3 build.py
```

This writes everything to `site/`. Each photo comes out as WebP at 480, 720, 960 and 1600 px wide, plus a 1600 px progressive JPEG fallback. EXIF/GPS metadata is stripped, and width and height are always set so there's no layout shift. Images are lazy-loaded below the fold. Images that already exist in `site/images` are skipped, so delete that folder to force a full rebuild.

To preview locally:

```bash
cd site && python3 -m http.server 8000   # open http://localhost:8000
```

## Pages and URL map

| New URL | Old URL | Notes |
| --- | --- | --- |
| `/` | `/` | |
| `/summer-houses/` | same | |
| `/sheds/` | same | |
| `/pigeon-lofts/` | same | |
| `/play-houses/` | `/elementor-1821/` | 301 redirect in `.htaccess` |
| `/dog-kennels-and-rabbit-hutches/` | same | |
| `/fencing-and-gates/` | same | |
| `/services/` | `/services-2/` | 301 redirect (the old `/services/` already pointed here) |
| `/contact-us/` | same | |
| `/privacy-policy/` | same | |
| (removed) | `/hello-world/` | the WordPress sample post, 301 to `/` |

Old `wp-content/uploads/...` image URLs (including the WordPress `-WxH` and `-scaled` sizes) 301 to the new optimised copies, so Google Images links keep working. WordPress attachment pages (`/wp-1721.../`), feeds and `wp-admin` go to the home page. Unknown URLs get the custom `404.html`.

## SEO built in

* A unique `<title>` and meta description on every page
* `rel=canonical` on every page, pointing at `https://blakessheds.com/...`
* Open Graph and Twitter card tags, each with a 1200×630 image
* schema.org JSON-LD: `HomeAndConstructionBusiness` (real name, address, phone, email and Facebook only), `WebSite`, `BreadcrumbList`, and `ImageGallery` on product pages
* Semantic headings with one `<h1>` per page, descriptive alt text on every photo, `lang="en-GB"`
* `sitemap.xml` with image entries, `robots.txt`, a favicon set and a web manifest
* HTTPS and non-www redirects, long-cache headers for assets, and gzip, all in `.htaccess`

## Deploy (Hostinger, static)

The built site is published to the **`deploy` branch**, which holds just the contents of `site/`. Hostinger clones that branch straight into `public_html`. Never edit `deploy` by hand.

```bash
./publish.sh      # rebuilds, commits main, splits site/ onto `deploy`, pushes both
```

Then pull the update onto the server: in hPanel go to **Websites → Manage → Advanced → Git** and press **Deploy** on the `deploy` branch, or call the Hostinger API's "Deploy website Git repository" with
`repository_url: https://github.com/gary542/blakes-sheds-website.git` and `branch: deploy`. `.htaccess` blocks anything under `/.git`. **Afterwards, clear the cache** (hPanel → Cache, or the API's `hosting_cache_clear`), because Hostinger's CDN keeps serving the old HTML until you do.

As a manual alternative, zip the **contents** of `site/` (including the hidden `.htaccess`) and extract them into `public_html` with the File manager.

**Development copy:** https://serene-mediumslateblue-termite-08.hostingersite.com. This is a Hostinger temporary domain on the AgentEngines web/cloud hosting account (u918501787), *not* the VPS. On `*.hostingersite.com` temporary domains, Hostinger serves its own `robots.txt` (Googlebot disallowed), which takes the place of ours. Plain `http://` on the temporary domain returns a 500 at Hostinger's edge, the same on every temporary domain on the account; use `https://`.

## Go-live checklist

Each step needs Gary's yes. Nothing here has been done yet.

1. **Content sign-off.** The client checks every page, the photos and the contact details.
2. **Turn indexing on.** In `site.config.json`, set `"indexable": true`, then run `python3 build.py`. Check that:
   * `site/robots.txt` now says `Allow: /` and lists the sitemap
   * `grep -r noindex site/` finds only `404.html`
   * `site/.htaccess` has no `X-Robots-Tag` line
   Then commit and push.
3. **Attach the real domain** in hPanel. Add `blakessheds.com` to the Hostinger website, or create a new website for it and deploy `site/` there.
4. **DNS switch.** blakessheds.com is currently served by WordPress.com. At the domain's DNS provider, point the apex `A` record (and `www` as a CNAME or A) at the Hostinger website's IP, as shown in hPanel. **Keep the existing MX, SPF/TXT and DKIM records** so email keeps working. Lower the TTL a day ahead if you can.
5. **SSL.** Once DNS resolves, issue the free SSL certificate in hPanel and confirm that `https://blakessheds.com` and the `www` → apex redirect both work.
6. **Verify.** Every page returns 200, the old URLs above 301 correctly, and an old image URL redirects.
7. **Search Console.** Submit `https://blakessheds.com/sitemap.xml`, request indexing of the home page, and keep an eye on Coverage for a couple of weeks.
8. **Retire WordPress** only after the new site has been live and indexed for a while, and only with the owner's yes. Download a backup first.

## Social-media images

On 9 Dec 2026 Gary asked for all social-media photos to be removed so the site reads like a product catalogue, while keeping social-media *buttons*. Removed: the "Like us on Facebook" badge and the four Facebook post screenshots that the old home page showed. None of the product galleries contained social-media screenshots. They're listed in `SOCIAL_IMAGES` in `build.py`, and the build also deletes any generated copies left in `site/images`. The home page section that held them is now **"From our catalogue"**, a five-photo product grid: the garden-room interior (kept) plus summer house, pigeon loft, playhouse and fencing photos that are already in the galleries. Facebook is still linked with icon buttons in the header (on mobile, inside the menu) and the footer, and with a contact card on the contact page, all pointing to https://www.facebook.com/blakessheds.

## Content rules followed

All the wording, contact details and photos come from the current site. The text has been lightly tidied: spelling, sentence case and short intro lines built only from facts on the old site. There are no invented prices, reviews, testimonials, statistics or tracking scripts.

The old Elementor contact form posted to WordPress, so it can't run on a static host. The new form opens the visitor's email app, addressed to `blakesshedsandfencing.info@yahoo.com` with the message filled in, and the phone number and email are shown next to it. If server-side form delivery is wanted later, it can be added as a small separate step.

The old home page embedded a Google Map. It's been replaced with a "Find us" link to Google Maps, so the site makes no third-party requests and sets no cookies.

## Rights

The code is © AgentEngines. The photos, logo and wording belong to Blakes Sheds and Fencing LTD and are used here only for their website. The fonts are under the SIL Open Font License 1.1, and the icons are Lucide (ISC).
