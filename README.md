# Smithsonian Astrophysical Observatory — Website

A Smithsonian-branded static site for the **Smithsonian Astrophysical Observatory (SAO)**: SAO-led missions and projects, our history since 1890, and our place within the Center for Astrophysics | Harvard & Smithsonian. Design language follows [science.si.edu](https://science.si.edu/) (Geologica type, Smithsonian blue & sunburst yellow, vibrant full-bleed imagery).

**Live site: <https://granttremblay.github.io/sao_website/>**

Deployed via GitHub Pages from the `main` branch root — every push to `main` goes live in about a minute. No build step, no dependencies: plain HTML/CSS/JS.

## Structure

```
index.html                  Single-page site (hero, stats, impact, missions, history, CfA, footer)
across-america.html         "SAO Across America" — interactive fifty-state map (see below).
                            Standalone page; shares the header, footer and stylesheet with
                            index.html and is not yet linked from the nav.
assets/
  css/style_v6.css          All styles; brand colors as CSS variables in :root;
                            @font-face for the self-hosted Geologica at the top
  css/map_v1.css            Styles for across-america.html only (loaded after style_v6.css)
  fonts/                    Geologica variable woff2 (latin, latin-ext) — self-hosted,
                            no third-party font request (see below)
  js/main_v4.js             Interactions: nav, scroll reveals, hero backdrops,
                            rotating stat, photo mosaic, news feed,
                            impact accordion (incl. Our Top Discoveries), timeline
  js/map_v1.js              The state map: geometry, hover/keyboard selection, stat card
  logos/                    SI/AO (sao_lockup_*.svg), CfA, Smithsonian Science, STARS,
                            AstroAI, NASA SciX (SVG) — all fully outlined, no live text
  data/news.json            CfA news feed data (auto-generated — do not hand-edit)
  data/us_states.json       Albers USA state outlines for the map (generated — see below)
  data/states.json          Per-state numbers from the "SAO Across America" sheet
                            (auto-generated — do not hand-edit)
  data/state_highlights_draft.json
                            Hand-written fallback science highlights, used only where the
                            sheet says "None Found"
  data/state_highlight_framing.json
                            Verbs, articles and casing for the "Astronomers in X ..." line
  data/state_images.json    Which photograph fills each state, plus its credit
  data/state_facilities.json  Banner photo + text for states where SAO is on the ground
  images/                   Web-optimized JPEGs used by the site
    card_images/            Mission card photos (~900px wide JPEG, q70-75; .png/.webp
                            masters dropped here stay local and are gitignored)
    discoveries/            Our Top Discoveries images (800x360 JPEGs, fade into card)
    impact/                 Impact card top images (800x360 JPEGs, fade into card)
    hero_images/            Static hero backdrops (high-res JPEGs; masters in originals/)
    history_images/         Timeline photos
    mosaic/                 600x600 tiles for the rotating stats mosaic
    states/                 State map fills, cropped per state (masters in originals/)
    facilities/             660x280 banners for the SAO-facility states (see below)
    mosaic_sources/         Raw drop folder for new mosaic images (gitignored)
    news/                   Cached CfA news images (auto-generated)
  favicon.svg               Smithsonian sunburst (+ PNG fallbacks)
  scripts/
    add_mosaic_images.sh    Mosaic image pipeline (see below)
    add_hero_images.sh      Hero backdrop image pipeline (see below)
    add_discovery_images.sh Our Top Discoveries image pipeline (see below)
    add_logo.sh             Partner/mission logo pipeline + --logo-h knob (see below)
    add_state_images.sh     State map fill pipeline (see below); --spec prints target sizes
    contact_sheet.py        Builds a review sheet of all 51 state fills (see below)
    crop_tool.py            Visual crop/focus picker for the state fills (see below)
    update_news.py          CfA news feed scraper (see below)
    update_state_data.py    Pulls the "SAO Across America" sheet into states.json (see below)
    refresh_news.sh         Cron wrapper for update_news.py (self-hosted deploys)
    generate_us_geometry.mjs  One-off Albers USA geometry generator (see below)
.github/workflows/
  update-news.yml           Daily Action that refreshes the news feed
```

Heavy source images (original PNGs/screenshots) stay local and are gitignored; the repo only ships web-optimized JPEGs. See `.gitignore`.

### Why the CSS and JS carry version numbers

`assets/css/style_v6.css` and `assets/js/main_v4.js` sit under `assets/` with versioned filenames
to match the Smithsonian (sao.si.edu) deployment of this site, which serves `assets/css/style_v4.css`
and `assets/js/main_v3.js` and cache-busts by hand. Renaming the file *is* the cache-bust: a new
filename is a new URL, so returning visitors can never get old CSS against new HTML. **If you make
a breaking change to either file for that deployment, ship it under the next version number** rather
than editing in place — otherwise their cached copies and your markup drift apart.

All references are **relative** (`assets/css/style_v6.css`, not `/assets/...`). That matters: this
site lives at a sub-path (`granttremblay.github.io/sao_website/`), where a leading slash would
resolve to the domain root and 404. Relative paths resolve correctly both here and at a domain-root
deployment, so the same file works for both. Don't "tidy" them into absolute paths.

The v5 → v6 bump was exactly the case that rule exists for: the HTML dropped the Google Fonts
`<link>` in the same commit that the CSS gained `@font-face`. A returning visitor with new HTML and
a cached v5 stylesheet would have had *neither* source of the font, and the site would have silently
rendered in Helvetica. A new filename makes that pairing impossible.

## Geologica is self-hosted

The font ships from `assets/fonts/` — **there is no request to fonts.googleapis.com**, and the
`<link>` must not come back. It was the only third-party subresource on the page, and it is blocked
by uBlock Origin's "Block remote fonts" toggle, Brave's aggressive shields, AdGuard's privacy filter
lists, and many corporate proxies. When blocked, every one of those visitors got the
`"Helvetica Neue", sans-serif` fallback with no visible error — the site looked subtly wrong and
nothing in the console said why. Self-hosting also drops a DNS lookup, a TLS handshake, and two
round trips (the CSS has to arrive before the font URL is even known) off first paint.

Two files, both **variable** fonts covering the whole 200–800 weight axis, so a newly used weight
needs no new file (the site uses 400/500/600/700 today):

| file | subset | size |
|---|---|---|
| `geologica-latin.woff2` | `latin` | 25 KB |
| `geologica-latin-ext.woff2` | `latin-ext` | 22 KB |

Every character on the site today is in `latin`. `latin-ext` is insurance for the auto-updating CfA
news feed, whose headlines we don't control (names like Ondřejov or Płaszczyński). Greek, Cyrillic
and Vietnamese are deliberately not shipped. That is safe because `unicode-range` degrades **per
glyph**, not per page: a character outside the shipped ranges renders in a system font while
everything around it stays Geologica — exactly what `↗` (U+2197) already does, since Google ships
that glyph in no Geologica subset at all.

`index.html` preloads only the latin file. The `crossorigin` attribute on that preload is required
even though the file is same-origin — fonts are always fetched in CORS mode, and without it the
browser downloads the file twice.

To add a subset (or refresh the font):

```bash
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
curl -s -A "$UA" "https://fonts.googleapis.com/css2?family=Geologica:wght@200..800&display=swap"
```

A browser User-Agent is what makes Google return woff2 variable fonts; curl's default UA gets legacy
TrueType instead. Download the subset's `.woff2`, drop it in `assets/fonts/`, and copy its
`unicode-range` into the stylesheet **verbatim** — never hand-edit a range, since it must match the
file's real coverage or glyphs silently disappear. Asking for a narrower weight axis
(`wght@400..700`) returns a byte-identical file, so there is nothing to gain by clamping it.

## Header logo → back to top

The scroll-in SAO lockup (`a.brand`) links to `href="#top"`, which scrolls the page back to the top. **Do not** put `id="top"` on `.site-header` (or any element) — the header is `position: fixed`, so an `#top` that resolves to it is always "in view" and the click does nothing. With no element owning that id, the browser falls back to the spec behavior of scrolling to the top of the document (smoothly, via `html { scroll-behavior: smooth }`). No JS involved.

The header runs **nav left, logo right**, and that is the source order (`<nav>` then `a.brand`)
— not a CSS `order` flip. Reordering visually while leaving the DOM alone makes keyboard focus
jump to the far-right element and back again (WCAG 2.4.3 / 1.3.2); there is no positive
`tabindex` anywhere on the page, so DOM order is the tab order and the two stay in step. If the
logo needs to move again, move the element. See CLAUDE.md for the breakpoint arithmetic that
hangs off this.

## Adding images to the mosaic rotation

1. Drop images — any size, any filename (jpg/png/heic/webp/tiff) — into `assets/images/mosaic_sources/`
2. Run:

   ```bash
   ./assets/scripts/add_mosaic_images.sh          # process + update manifest locally
   ./assets/scripts/add_mosaic_images.sh --push   # ...and commit + push to deploy
   ```

The script center-crops each image to a 600×600 JPEG tile named `mosaic_NN.jpg`, regenerates the `MOSAIC_MANIFEST` array in `assets/js/main_v4.js`, syntax-checks the result, and moves processed sources to `mosaic_sources/processed/`. It also rejects images that already exist in the roster under a different filename (perceptual hash comparison) — the on-page rotation guarantees no image ever appears in two grid tiles at once, but it can only do that if each image exists exactly once. macOS only (uses `sips`; duplicate detection needs Pillow, and is skipped gracefully without it).

## The news feed (Impact section)

"News from the Smithsonian Astrophysical Observatory" renders from `assets/data/news.json`, which
`assets/scripts/update_news.py` builds by scraping the Recent News Releases list on
[cfa.harvard.edu/news](https://www.cfa.harvard.edu/news) (top 6 items, images downloaded and
optimized into `assets/images/news/`). A scheduled GitHub Action
(`.github/workflows/update-news.yml`) runs it daily and commits any changes, so the live site
stays current without manual work. To refresh on demand: run the script locally and push, or
trigger the Action from the repo's Actions tab ("Run workflow"). If the CfA page layout changes,
the script exits nonzero rather than writing a bad feed — check the Action logs.

### Keeping the feed fresh on a self-hosted server (not GitHub Pages)

The feed is just two static things the browser fetches — `assets/data/news.json` and
`assets/images/news/*.jpg` — and `update_news.py` writes them relative to its own location: it
resolves the site root as `Path(__file__).parent.parent.parent` (i.e. `assets/scripts/../../`) and
writes into `<root>/assets/...` from there. So on a server that hosts this site outside GitHub
Pages, **no code, HTML, or rebuild is needed** — just run the scraper on a daily cron so it
regenerates those files in place. As long as `assets/scripts/` keeps its position two levels below
the site root, the refresh lands directly in the live files. **If you ever move the scripts, fix
that root derivation to match** — it is the one thing in this repo that hardcodes its own depth
(the four `.sh` pipelines do the same with `dirname "$0"/../..`).

Use the `assets/scripts/refresh_news.sh` wrapper (stable working dir + timestamped logging + a clear
failure exit code). One-time setup, then a crontab line:

```bash
pip install Pillow                       # once, on the server (or in a venv)
# crontab -e — daily at 03:17 server time, appending to a log:
17 3 * * * /var/www/sao_website/assets/scripts/refresh_news.sh >> /var/log/sao-news.log 2>&1
```

Notes: the scrape needs outbound HTTPS to `cfa.harvard.edu`; the cron user needs write access to
`assets/data/` and `assets/images/news/`; if system Python lacks Pillow, point the wrapper at a
virtualenv with `PYTHON=/path/to/venv/bin/python`. `update_news.py` exits nonzero **without**
touching `news.json` when the scrape fails or parses fewer than 3 items, so a bad run leaves the
last-good feed in place — watch the log (or alert on nonzero exit) to catch CfA markup changes.
The daily GitHub Action is harmless to leave enabled but is redundant for a self-hosted deploy;
disable it if you don't also publish to GitHub Pages.

The cards always render as a single row: when the viewport can't fit them all, the row scrolls
horizontally (hidden scrollbar, scroll-snap) behind circular arrow buttons that appear only when
there is actually overflow in that direction.

## "Our National & Global Impact" section (#impact)

This section holds one vertical **accordion** (`#impact-accordion`) of themed disclosure cards. The
last card, **"Our Top Discoveries,"** is a static list rather than a themed-link card, but it's
still just another `.impact-item` — same header/chevron/open-close controls, no separate JS. The
news feed above it (`#news`) is the only horizontal carousel left on the page; see the news section
below for `initScroller`.

**Impact accordion** — plain HTML `.impact-item`s in `index.html` (`#impact-accordion`), edit them
there. Each row's header is the disclosure toggle: an `<h3 class="impact-acc-h">` wrapping a
`<button class="impact-acc-header">` (heading wraps the button so heading order and a meaningful
accessible name are both preserved). The button holds the left image (`.impact-acc-art`), the text
column (`.impact-tag` kicker, `.impact-acc-title`, `.impact-sub`), and a `.impact-acc-chev` chevron.
The `.impact-acc-body` below it animates open via `grid-template-rows: 0fr→1fr` (inner wrapper clips
the overflow). Bodies render **open by default** so the section is fully readable with no JS;
`assets/js/main_v4.js` adds `.js` to `#impact-accordion`, which switches on the collapse, opens the first row,
and marks closed bodies `inert` (out of the tab order). One open at a time — this is generic and
applies uniformly to all seven `.impact-item`s, "Our Top Discoveries" included. The chevron is
hidden until JS wires it up.

For the first six (themed-link) cards, each row's links are `.impact-link`s (whole bullet is a
clickable external link with title + description), laid out in a responsive
`repeat(auto-fit, minmax(280px, 1fr))` grid inside the body. The four marked `.flagship` (Minor
Planet Center, HITRAN, AstroAI, NASA SciX/ADS) get the accent treatment; AstroAI, SciX, and STARS
additionally carry `.has-logo` and show a brand SVG (`astroAI_without_encoder.svg`,
`scix_light.svg`, `STARS_Logo_Lockup_Horizontal_White.svg` — light variants for the dark card) in
place of the text title, sized via `.impact-logo-astroai` / `.impact-logo-scix` /
`.impact-logo-stars`. The "Defending Our Home Planet" row is fully logo'd: Minor Planet Center
(`planetary_defense_network.svg`, the Planetary Defense Nexus wordmark), TEMPO, Parker Solar Probe
(`parker_solar_probe.png`, a round mission patch — space-weather framing), HITRAN, and Greenland
(`greenland_telescope.png`, a circular badge). **Keep the outbound URLs working** — they point at
real resources (MPC, HITRAN, AstroAI, Parker at science.nasa.gov, scixplorer.org, chandra.si.edu,
central-engineering, science-education-department, etc.).

Each row's `.impact-acc-art` image (set via inline `background-image`) fades into the navy via a
`mask-image` — the image itself fades to transparent so the card's own background shows through, no
seam. **The fade rotates with the layout, and the two cases are the same gesture:**

- **Above 560px** the image is a strip on the **left** of the header and fades **left-to-right**.
- **At/below 560px** (`@media (max-width: 560px)`) a 26%-wide strip would crop these landscape
  photos to an unrecognizable sliver, so the header `flex-wrap: wrap`s: the image takes a full-width
  line as a **banner above the text** and fades **top-to-bottom**, then the text and chevron share
  the next line. The button is the same flex row in both cases — no bespoke mobile structure.

Keep the mobile fade as the desktop fade rotated 90°; it's the one gesture tying the layouts
together. **Never set the title over a full-bleed photo** — that treatment was tried and reverted:
these frames are busy and bright (a lit telescope on a starfield), and no scrim dark enough to fix
the contrast leaves the photo worth showing. Stacking keeps every glyph on flat navy. (The reverted
version also shipped an invisible scrim: an absolutely-positioned `::before` generates *before*
`.impact-acc-art`, so with both at `z-index: auto` the photo painted over its own scrim. If you ever
layer anything behind that art, mind the paint order.)

Tune the banner's height with `height` on `.impact-acc-art` in the 560px block (currently `168px`) —
it trades scroll length against how much photo you see, and stacked headers are roughly twice the
height of the side-by-side ones.

Images live in `assets/images/impact/` (800×360 JPEGs: `leadership`, `defending`, `ai`, `xray`,
`engineering`, `stars`, `education`). To swap one, replace the file (keep the name) or point the
row's `background-image` at a new file — optimize to ~800px wide / under ~150KB first.

`.impact-acc-lede` is `text-align: justify` on desktop, where the wide measure makes the block span
cleanly edge-to-edge, but is reset to `left` below 560px — at ~28 characters justifying tears rivers
of whitespace through the paragraph. That override **must stay after** the base rule in the
stylesheet: same specificity, so source order decides the winner.

**Our Top Discoveries** (the 7th, last `.impact-item`) is a plain `<ul class="discovery-list">` of
`<li class="discovery-row">` entries hardcoded in `index.html` — no JS array, no carousel, nothing
to render at runtime, so every discovery is visible at once once the card is expanded. It's a
curated, non-ranked showcase despite the name. Each row is:

```html
<li class="discovery-row">
  <span class="discovery-row-art" aria-hidden="true" style="background-image:url('assets/images/discoveries/<file>.jpg')"></span>
  <span class="discovery-row-text">
    <span class="discovery-row-tag"><!-- category, e.g. "Black holes" --></span>
    <h4 class="discovery-row-title"><!-- headline --></h4>
    <p class="discovery-row-blurb"><!-- one or two sentences --></p>
    <p class="discovery-row-credit"><!-- image credit --></p>
  </span>
</li>
```

To add, edit, or reorder a discovery: edit these `<li>`s directly (order in the HTML is the display
order). Deliberately non-interactive — no link, no hover lift — since there's nothing to click
through to; see the code comment above `.discovery-list` in `assets/css/style_v6.css` if that's ever
reconsidered. Each row's image is flush against the accordion card's own left edge (zero padding on
`.discovery-list`) and fades right into the navy via the same `mask-image` technique as
`.impact-acc-art` — the only rounding comes from the outer `.impact-item`'s own `overflow:hidden`,
so only the very first and last row's image corners round at all; that's intentional, not a bug.

To add a new discovery image:

1. Drop it (any size/format) into `assets/images/discoveries/` and run:

   ```bash
   ./assets/scripts/add_discovery_images.sh          # crop to 800x360, <500KB
   ./assets/scripts/add_discovery_images.sh --push   # ...and commit + push to deploy
   ```

   The script center-crops to 800×360 (the same shape as `assets/images/impact/*.jpg`) with quality
   auto-stepped under ~500KB. Heavy originals stay gitignored in `discoveries/originals/`.
2. Add or edit the matching `<li class="discovery-row">` in `index.html` by hand (see the pattern
   above) — title, blurb, credit, category tag, and the image filename.

## Adding a partner/mission logo (e.g. TEMPO, STARS, AstroAI)

**1. Drop the master in `assets/logos/originals/` and run the script.**

```bash
./assets/scripts/add_logo.sh          # optimize + add the CSS size knob + print snippets
./assets/scripts/add_logo.sh --push   # ...and commit + push to deploy
```

For each master it: resizes rasters to at most 320px tall (a logo never needs more, even on retina —
this took TEMPO's from 3300px/958KB to 91KB) and writes `assets/logos/<name>.png`; copies SVGs
through untouched, since resampling a vector is meaningless; adds
`.impact-logo-<name> { --logo-h: 32px; }` to `assets/css/style_v6.css` **without ever clobbering a height
you've already tuned**; and prints paste-ready HTML for both placements with the `width`/`height`
attributes computed from the real file. It also reports what fraction of each raster is actual ink
vs transparent padding — see "Resizing a logo" below for why that number matters.

`originals/` is gitignored: keep the master there, ship only the resized file. Name the master what
you want the CSS class to be (`sma.png` → `.impact-logo-sma`), since the filename becomes the slug.

**An SVG logo must be fully outlined.** A vector exported with live `<text>` references a font by
name, and the browser substitutes whatever it has: on desktop that is usually a passable serif, so
the file looks fine locally, but Android ships no metrically-similar serif and the hand-kerned
`<tspan x="...">` offsets collide into unreadable mush. This is exactly how the SI/AO lockups
shipped for a month before anyone opened the site on a phone. Convert text to outlines in the source
app (Illustrator: Type → Create Outlines) and check the shipped file before committing:

```bash
grep -c '<text\|font-family' assets/logos/*.svg   # every file must report 0
```

**The script does the mechanical part; you still choose the placement and write real alt text** —
step 2 is a copy-paste-and-edit of what it printed.

**2. Add it in one or both of two places, matching an existing logo exactly:**

> **Always keep the text title.** A logo goes *above* the link's `.impact-link-name`, never in place
> of it — every accordion logo link shows both, and duplication (the `gmt.png` wordmark sitting over
> the words "Giant Magellan Telescope") is fine and intended. The logo is decoration on top of a
> title, not a replacement for it. This also means any logo works here, including a bare mark with
> no wordmark of its own like `cxc.svg`.
>
> **Will it read against that specific photo/background?** Card logos sit on a photo with only a
> drop-shadow to help. A white wordmark disappears on a bright frame — `sma.png` was tried on the
> Submillimeter Array card (a snowy Maunakea shot) and washed out, so it ships only as an accordion
> link. Both placements are optional and independent; use the one(s) that actually look good.

- **A mission card** under "Our Missions" (`.card`) — add a second `<img class="card-logo">` right
  after the card's photo, inside `.card-art`. No new CSS needed; `.card-logo` is a single shared
  rule (46px tall by default, bottom-left, drop-shadow) used by every card logo — override just one
  with an inline `style="--logo-h: 56px"` (see "Resizing a logo" below):

  ```html
  <div class="card-art">
    <img src="assets/images/card_images/whatever.jpg" alt="..." loading="lazy">
    <img class="card-logo" src="assets/logos/YourLogo.png" alt="">
    <span class="card-tag">...</span>
  </div>
  ```

- **An accordion flagship link** inside `#impact-accordion` (see AstroAI, NASA SciX, STARS, TEMPO
  for examples) — add `flagship has-logo` to the `<a class="impact-link">`, then put an
  `.impact-logo-row` (the logo image + the arrow) *above* the existing `.impact-link-name`, which
  **stays**:

  ```html
  <li><a class="impact-link flagship has-logo" href="https://example.org" target="_blank" rel="noopener">
      <span class="impact-logo-row">
        <img class="impact-logo impact-logo-yourlogo" src="assets/logos/YourLogo.png" alt=""
          width="42" height="40">
        <span class="impact-arrow" aria-hidden="true">↗</span>
      </span>
      <span class="impact-link-name">Your Org</span>
      <span class="impact-link-desc">One or two sentences about it.</span>
    </a></li>
  ```

  The logo takes **`alt=""`**: the `.impact-link-name` right below it already names the link, so an
  alt would only make a screen reader announce the name twice.

  `add_logo.sh` already added the size knob next to `.impact-logo-astroai` / `.impact-logo-scix` /
  `.impact-logo-stars` / `.impact-logo-tempo` at a starting `32px` — now tune it to read at a
  comfortable height. Wordmarks usually want ~26–32px; a squarish badge (like TEMPO's) wants a bit
  taller (~40px) since it has less horizontal reach at the same height; the CfA "next generation"
  lockups (`eht`, `sma`, `flwo`) all sit at 60px so the family reads at one weight.

  ```css
  .impact-logo-yourlogo { --logo-h: 32px; }
  ```

  The script sets the `width`/`height` attributes from the real file. Keep them matching the logo's
  true aspect ratio (`sips -g pixelWidth -g pixelHeight file.png` if unsure) so the browser reserves
  the right space before the image loads — they are **not** the size control.

  A **bare mark** with no wordmark (`cxc.svg` is crossed telescopes and nothing else) uses this exact
  same pattern — the title below it does the naming. Size it as a badge (`cxc` is 34px) rather than
  against the 60px wordmark family.

### Resizing a logo — use `--logo-h`

**Editing an `<img>`'s `width`/`height` attributes does nothing visually.** Those attributes only
declare the intrinsic aspect ratio (which prevents layout shift — keep them accurate). Any CSS
`height` beats a presentational attribute, and both `.impact-logo` and `.card-logo` set one.

The knob is the `--logo-h` custom property. Both `.impact-logo` (`height: var(--logo-h, 30px)`) and
`.card-logo` (`height: var(--logo-h, 46px)`) read it, and width follows automatically from the
aspect ratio. Set it two ways:

- **Per logo, for every instance** — in `assets/css/style_v6.css`: `.impact-logo-eht { --logo-h: 38px; }`
- **Per instance, straight from `index.html`** — inline, which wins over the class:

  ```html
  <img class="impact-logo impact-logo-eht" style="--logo-h: 52px" src="…" alt="Event Horizon Telescope"
    width="152" height="38">
  ```

**These numbers are not comparable between logos.** Each file carries its own transparent padding,
so the same `--logo-h` yields a different amount of visible ink. `eventhorizon.png` is ~34% vertical
padding (ink fills only 67% of the canvas); `gmt.png` is ~12%. That's why EHT at `38px` looks much
smaller than GMT at `40px` — the height is nearly the same, the ink isn't. Tune by eye, not by
matching numbers. To check a file's padding:

```bash
python3 -c "from PIL import Image; im=Image.open('assets/logos/x.png').convert('RGBA'); \
print(im.size, im.getchannel('A').getbbox())"
```

Bumping `--logo-h` is the quick lever; cropping the file's dead margin (and re-matching the
`width`/`height` attributes) is the tidier one, since it makes the logo's number comparable to the
others.

You don't have to do both placements — TEMPO's mission card and accordion link both got the logo
here because it fit well in both spots, but a logo that's only relevant to one context (e.g. a
tool-only flagship link with no dedicated mission card) only needs the one snippet.

## Hero backdrops

The landing hero shows a **static** backdrop that the visitor switches with the ‹ › arrow controls
(bottom-right) — no auto-advance, no Ken Burns. The images, order, and per-image credit lines live
in the `HERO_MANIFEST` array in [`assets/js/main_v4.js`](assets/js/main_v4.js) (search "Hero backdrop") —
`{ file, credit, tone? }` per image. The page builds the `.hero-slide` layers from it, crossfades
between them on arrow press, and shows the active image's `credit` verbatim in the small
`.hero-credit` caption (bottom-left).

### Adding / changing images

These backdrops are the site's showpiece, so quality is prioritized over file size. Drop full-size
master image(s) — any size, any format (jpg/png/heic/webp/tiff) — into
`assets/images/hero_images/originals/` and run:

```bash
./assets/scripts/add_hero_images.sh          # optimize + refresh the manifest
./assets/scripts/add_hero_images.sh --push   # ...and commit + push to deploy
```

For each master the script writes a web `<name>.jpg` to `assets/images/hero_images/` — resized to
at most **3200px** wide (never upscaled) at **quality 88**, deliberately with **no ~500KB cap** so
the backdrops stay gorgeous on large / retina displays (galactic.jpg is ~1.6MB, and that's fine).
It then refreshes `HERO_MANIFEST`. **Your existing entries are copied across verbatim** — the script
reads only each entry's `file:` key, to know which image it is, and never rewrites the rest. So the
credit you wrote, plus `tone`, `focus`, your field order and spacing, and any field added later, all
survive byte-for-byte. Brand-new images are appended with a placeholder credit to edit. The
`originals/` masters are gitignored — only the optimized `<name>.jpg` ships. Deleting a master and
re-running retires that image from the hero.

This matters because the script *used* to rebuild each entry from individually-parsed fields, which
had two silent failure modes: a `credit:` the regex couldn't read became a placeholder, and an entry
whose `file:` it couldn't read was dropped and then re-added as "new" — also with a placeholder. It
exited 0 either way, so hand-written credits could vanish with no warning. The script now **refuses
to write at all** (exit 1, naming the entry) if it can't identify one. If you ever see that, fix the
entry's `file:` to a plain `file: "name.jpg"` and re-run — don't work around it.

**`milkyway_backdrop.jpg` is pinned to the top of the manifest** on every run, so it's always the
first frame a visitor sees. Change `PIN_FIRST` in `assets/scripts/add_hero_images.sh` to pin a different
one (or set it to `None` for no pinning). Everything else keeps the order you put it in.

- **Reorder** by editing the order of `HERO_MANIFEST` entries (new images are appended at the end,
  and the pinned image is always hoisted back to the front).
- **Edit a credit** by changing its `credit:` string in `HERO_MANIFEST` — a re-run won't touch it.
- **Renaming a master** looks exactly like "old image retired, new image added", so the old entry's
  credit is dropped. The script prints the credit it is retiring for that reason — paste it onto the
  new entry.
- With a single image the arrow controls hide themselves automatically.

### Framing — the crop anchor, and per-image `focus`

`.hero-slide` uses `background: cover` with a default **`background-position: left bottom`**, so the
hero's crop is anchored to the image's **bottom-left corner**, which stays in frame at every
viewport size. That default suits the usual subject-in-the-lower-left photo (the telescopes, the
launch). `cover` only ever overflows one axis, and which one flips with the viewport, so the single
value covers both regimes:

| Viewport | Overflows | What gets cropped | Roughly what's visible |
|---|---|---|---|
| Phone (375×812) | horizontally | the right of the frame | leftmost **~26%** of the image's width |
| Laptop (1440×900) | horizontally | the right of the frame | leftmost ~90% |
| Ultrawide (2560×1080) | vertically | the **top** of the frame | bottom ~64–84% |

The phone case is why this matters: every backdrop is landscape (aspect 1.5–2.0) against a `100svh`
hero, so a phone throws away about three quarters of the image's width, and centring used to cut
the subject off the left edge.

**To override the anchor for one image**, give its `HERO_MANIFEST` entry an optional `focus` — any
CSS [`background-position`](https://developer.mozilla.org/en-US/docs/Web/CSS/background-position)
value. `assets/js/main_v4.js` applies it inline to that slide only; every other image keeps the `left bottom`
default. This is how a mid-frame subject stays in shot:

```js
// The galactic bulge sits dead-centre, so left-anchoring showed empty sky on a phone.
{ file: "milkyway_backdrop.jpg", focus: "center", credit: "…" },
```

Useful values: `"center"` (subject mid-frame), `"50% 100%"` (bottom-centre), `"right bottom"`,
or a precise `"30% 40%"` — the percentages are *of the image*, so `30% 40%` holds the point 30%
across / 40% down in view. `add_hero_images.sh` preserves `focus` across a regen, alongside
`credit` and `tone`. Prefer `focus` over re-cropping a master — it's reversible and keeps the
full-resolution frame intact. Don't change the CSS default back to `center`; that regresses every
lower-left-subject image.

### Contrast (dark vs. light frames)

There is **no image-wide darkening overlay** — the edges of every backdrop show as-is. Legibility of
the centred lockup/tagline comes from two things: text-shadows on the text itself (`.hero-logo img`,
`.hero-title`, `.hero-sub`), and a **scrim fitted to the text block** (`.hero-content::before`).

The scrim rides on `.hero-content` because that box already wraps exactly the logo + title + tagline
+ buttons at every viewport, so the halo tracks the text with no JS and no hardcoded geometry. Two
knobs, both on `.hero`:

```css
--hero-scrim: .35;          /* peak alpha at the centre — the only number to turn */
--hero-scrim-rgb: 5 13 36;  /* flips to `247 249 252` on a light frame */
```

Every gradient stop is a fixed fraction of `--hero-scrim`, so the whole curve scales off that one
value. Three things here are deliberate:

- **The stops are an eased (smootherstep) falloff, not linear.** A linear ramp leaves a visible
  shoulder where the flat centre meets the slope, and *that shoulder is what reads as "an ellipse
  drawn on the photo"*. The eased curve has no edge to see — same result as blurring it, at no
  repaint cost. Don't flatten it back to two stops.
- **`z-index: -1` puts it between the photo and the text**, and only works because `.hero-content`
  is `position: relative` + `z-index: 2` and therefore forms a stacking context. Remove that
  `z-index: 2` and the scrim drops behind the backdrop. (Same paint-order trap as `.impact-acc-art`.)
- **Fitted beats wide.** A big soft ellipse was tried first: to reach the tagline's corners it had to
  cover the whole frame, which dulled every backdrop. Measured, the fitted halo needs *less* peak
  darkening (full strength sits where the text is instead of being spread thin) and leaves ~60% of
  the frame untouched. Don't "simplify" it into a full-frame tint.

The scrim deliberately does **not** reach the `.hero-credit` in the bottom-left corner — the halo is
centred on the text block, and a corner is exactly where these backdrops keep their brightest pixels.
So the caption carries **its own pill background** instead (`background` + `backdrop-filter` on
`.hero-credit`). That's what makes it reliable: the pill *is* the backdrop, so contrast is fixed no
matter what's underneath — over the Greenland snow the caption went from 1.02:1 to 5.55:1. It flips
colour with the tone to match the `.hero-arrow` controls sharing that corner, but either pill clears
AA on its own (dark over pure white 5.47:1, light over pure black 8.47:1).

Two things that pill needs, both learned the hard way:

- **`pointer-events: none`.** It's at `z-index: 3`, above `.hero-content` — as bare text that was
  survivable, but a padded box swallows clicks on the ghost button underneath at narrow widths.
- **`.hero-content { padding-bottom: 9rem }` below 900px.** At ~320px the tagline wraps to six lines
  and the buttons stack, so `.hero-content` grows past the viewport until its bottom edge reaches the
  caption — which then paints straight over "Our Story" and hides it. The caption is anchored to the
  corner, so the content reserves the room instead. If you add a credit longer than the Chandra one
  (3 lines at 320px), re-check that clearance.
- **`.hero-credit:empty { display: none }`** — a manifest entry with no `credit` sets `textContent`
  to `""`, which would otherwise paint as a bare empty pill.

For a **bright frame** (a snowy scene, a white sky) white text washes out, so tag that image
`tone: "light"` in `HERO_MANIFEST`. The scrim follows the tone — a navy halo behind navy ink would
push the backdrop *toward* the text and make it worse, so `--hero-scrim-rgb` flips to paper and the
halo brightens instead of darkens. The rule is that the scrim always pushes the backdrop *away* from
the ink. On that slide `applyTone()` in `assets/js/main_v4.js` sets
`.hero[data-tone="light"]` (and `[data-hero-tone]` on the header) and swaps the hero lockup to the
dark-wordmark logo (`sao_lockup_vertical_dark.svg`); the CSS block under `/* Light-tone hero */` flips the
logo halo, title, tagline, credit, arrows, ghost button, and the transparent nav to dark navy ink.
The header only follows the frame while it's transparent (`:not(.scrolled)`), and the dark mobile
menu keeps white links (`.site-nav:not(.open)`) and a white close ✕ (`.nav-toggle:not([aria-expanded="true"])`).
Colour transitions live on the base rules so the flip cross-fades with the 1.1s slide change.
Default (no `tone`, or `"dark"`) keeps the white treatment.

**axe cannot check this.** It has no idea what's inside a background image, so hero text comes back
as `incomplete`, not `pass` — a clean axe run says nothing about whether a backdrop is legible. The
only way to know is to measure the composited pixels: draw the image to a canvas with the same
`cover` crop and `focus`, composite the scrim, and sample the worst-case luminance under
`.hero-title` / `.hero-sub` / `.hero-credit`.

Two traps when judging a new frame:

- **`tone` is per-image, but the crop is per-viewport.** The same photo can present dark sky at
  desktop and bright snow at 320px, so a `tone` that's right at one width can be actively wrong at
  the other — it flips the ink to navy *and* the scrim to paper, both in the wrong direction. Check
  a new light frame at both ends before trusting it.
- **A frame that needs a lot of scrim is telling you it's the wrong photo.** A busy, bright,
  high-contrast subject sitting behind centred text can't be rescued by any strength that still
  leaves the photo worth showing. Recrop or replace it instead.

## "SAO Across America" — the interactive state map

`across-america.html` is a standalone page: every state is a button, hovering (or tapping,
or arrowing onto) one lifts it out of the map and opens a card with that state's STARS
reach, SAO in-state spending and a representative science result. It shares the header,
footer and `style_v6.css` with `index.html` and adds `assets/css/map_v1.css` +
`assets/js/map_v1.js`. It is reached from the primary nav through the **Impact** dropdown, as
the second item behind "Our Impact"; `aria-current="page"` sits on that link and `.is-current`
on the parent group, so the top-level item stays marked while the map is open.

### Why Impact is a dropdown

It started as a sixth top-level link and that did not fit. The row was already full — the note
in `style_v6.css` warned there was "little left to give" — and the link cost ~130px with its
gap, taking the nav to ~1005px. Below ~1060px the Support CTA ran off the right edge, and the
logo overflowed the viewport at 1300px and even 1210px. Folding it into a dropdown brought the
row back to ~890px and both breakpoints back to where they were (≤880px hamburger, 881–1200px
logo-hidden band). At 1201px the logo and nav now clear each other by 34px, with the logo's
right edge 48px inside the viewport.

**Always re-measure scrolled.** The lockup is 34px narrower once `.scrolled` shrinks it, and
scrolled is the only state the logo is ever visible in — measuring at page top overstates it
and sends you chasing a wider bound than you need.

**A seventh top-level item will not fit** (the row is at ~890px of the ~900px the band allows).
Hang it off the Impact dropdown, or add a second group.

`main_v4.js`'s `navBreakpoint` must match the hamburger breakpoint. It had been left at 760px
while the hamburger sat at 880px — already wrong, and since it exists only to suppress the nav
transition across that boundary, the mismatch flashed the closed overlay in and back out on
resize. It is 880px now. **Change the CSS breakpoint and you must change that line with it.**

Three things about the dropdown that are easy to undo by accident:

- **It is a `<button>`, not a link that also toggles.** A control that both navigates and
  expands has no good keyboard story. The section's own destination is the first item inside
  ("Our Impact"), so nothing became unreachable.
- **No-JS is handled in the markup, not in CSS.** A `<noscript>` block in the nav supplies two
  plain links, and a `<noscript><style>` in each page's head hides the group. The tempting CSS
  answer — open the panel on `:focus-within` — *cannot work*: the closed panel is
  `visibility: hidden`, so nothing inside it is focusable and focus can never get in to satisfy
  the selector. Verified: `.focus()` on a panel link is a no-op while it is hidden. Don't
  re-add a `:focus-within` rule believing it buys keyboard support.
- **The `:hover` fallback is scoped to `.nav-group:not(.js)` and is worth keeping.**
  `main_v4.js` adds `.js` and takes over, so that rule only ever applies when scripts are on
  but `main_v4.js` never ran — a syntax error in that file, which has happened here before. In
  that state the menu still works for a mouse.

On mobile the dropdown flattens: the toggle is `display: none` and the panel becomes a static
part of the overlay column, so there is no nested disclosure to tap through.

`main_v4.js` runs on this page too and is deliberately untouched: it already guards every
section it cannot find, and its `.hero-logo` branch has an `else` that reveals the header
lockup immediately, which is exactly right for a sub-page. It does need `.site-header`,
`.nav-toggle`, `.site-nav` and `#year` to exist — keep all four if you ever trim the
header or footer here.

### The three data files

Nothing is fetched from a third party at page load. The page reads:

| File | What it is | Regenerate with |
| --- | --- | --- |
| `assets/data/us_states.json` | Albers USA state outlines (path, bbox, centroid) | `assets/scripts/generate_us_geometry.mjs` (rarely) |
| `assets/data/states.json` | The numbers, from the Google Sheet | `python3 assets/scripts/update_state_data.py` |
| `assets/data/state_images.json` | Which photo fills each state + its credit | `assets/scripts/add_state_images.sh` |

Only `state_highlights_draft.json` is hand-edited. **Never hand-edit `states.json`** — it is
overwritten wholesale by the script.

### Updating the numbers

The source of truth is the **SAO Across America** Google Sheet, `Master Data` tab. Edit it
there, then:

```bash
python3 assets/scripts/update_state_data.py
```

It pulls the sheet's CSV export, matches columns **by header text** (so inserting a column
upstream does not silently shift the data), and writes `assets/data/states.json`. Commit the
result.

It **refuses to write** if fewer than 51 states parse, or if the sheet is missing a row for a
state the map draws — the same guard `update_news.py` has, for the same reason: a failed or
reshaped fetch must never blank the map. The previous good JSON simply stays. Preserve that
behaviour. The script needs the sheet to stay link-shared (it reads the public CSV export).

Puerto Rico is in the sheet but is skipped: `geoAlbersUsa` has no projection for it. DC is on
the map but has no STARS rural figures, and the card renders those as em-dashes.

### Science highlights, and the ones still missing

Column D of `Master Data` carries a cited result per state, e.g.

> Clowe et al. (2006, ApJL 648, L109) — Univ. of Arizona: Direct empirical proof of dark
> matter in the Bullet Cluster (Chandra)

`update_state_data.py` splits that into citation / institution / result / facility for the
card. Anything that does not match the pattern degrades to plain text, which still renders
fine.

Where the sheet says "None Found", the script falls back to
`assets/data/state_highlights_draft.json`. Those entries are **unverified drafts**, carry a
yellow "Pending review" badge on the card, and are mirrored in the sheet's
`New Facts (Claude)` tab for sign-off. A real entry in column D always wins, so the fix for a
draft is simply to fill in the sheet.

### How a science highlight is worded, and linked

The card reads **"Astronomers in Arizona found direct empirical proof of dark matter in the
Bullet Cluster."** The sheet only supplies the noun phrase; everything in front of it is
assembled from `assets/data/state_highlight_framing.json`:

- **`verbs`** — the default is `discovered`, overridden per state where that is wrong. Nobody
  *discovers* a source catalog (Pennsylvania *compiled* one) or a census (Utah *led* one).
- **`articles`** — about twenty phrases need an `a`/`an`/`the` to read as a sentence tail.
  Listed per state because which one it is depends on the phrase, and guessing from the text
  gets it wrong often enough to notice.
- **`keep_case`** — the first letter is lower-cased so the sentence flows, *except* for these.
  Without the list, "X-ray gas outflows" becomes "x-ray gas outflows".
- **`lead_names`** — what to call the place after "Astronomers in". Only DC needs it: nobody
  says "astronomers in District of Columbia".

**This applies only to sheet results.** The entries in `state_highlights_draft.json` are already
complete sentences that name their own team ("A Kansas team uses Chandra to…"), so they print
as they stand — prefixing a verb to one would produce nonsense. The split is on
`highlight.source`.

Each cited result also links to its paper on ADS, built by `update_state_data.py` from the
citation. **The query deliberately omits the journal.** The sheet writes journals the way a
reference list does ("Nature", "Nature Astronomy") while ADS wants its own abbreviations
("Natur", "NatAs"), so passing the sheet's spelling through returns *zero* results and the link
is a dead end — verified, `bibstem:"Nature"` on Hailey et al. 2018 finds nothing. Author, year,
volume and page alone resolve to a single paper; both Clowe 2006 and Hailey 2018 were checked
by hand and return exactly one result. Three citations (CA, DC, UT) have no volume or page in
the sheet, so those links narrow to author and year only — the sheet's own New Facts tab
already flags them as incomplete.

A drafted highlight can carry its own `url` and `urlLabel` instead, since it has no citation to
build from; LA and FL link to Chandra releases. **Only add a URL you have actually opened.**

**The card is interactive as soon as it is open**, not only once pinned, so those links can
actually be clicked. That needs three things working together, and removing any one of them
breaks it:

1. `.statcard.is-open` sets `pointer-events: auto`. While it was `none`, a click on a visible
   link fell straight through to the map and selected whatever state was underneath — the link
   looked live and did nothing.
2. Closing is **deferred ~180ms** rather than immediate. The card sits outside the `<svg>`, so
   moving the pointer from a state onto the card fires `pointerleave` on the map; closing then
   and there means the card disappears before the pointer ever arrives.
3. The deferred close checks **where the pointer actually is**, against the card's rect, rather
   than trusting boundary events. The card is often tall enough to be laid out *under* a
   stationary cursor, and an element appearing beneath a cursor that has not moved fires no
   `pointerenter` — while the map below it does fire `pointerleave`. Trusting the events alone
   produced a flicker loop: card opens, covers the cursor, map reports "left", card closes,
   cursor is over the map again, card reopens.

The deliberate cost: an open card **blocks hovering the states it covers**, because it now
absorbs pointer events. Move off the card and the map responds again. Interacting with the card
also pins it, so a card whose link you just clicked is still there when you come back.
Pinning remains how a card is made to stay put, and touch still always pins.

**Eight states still have no science highlight at all: ID, MN, MS, ND, RI, SD, TN, VT.**
Their cards show STARS numbers and a neutral "still being compiled" line rather than claim
something unverified. Add a cited result to column D for any of them and it appears on the
next script run — no code change.

### The map geometry

`assets/data/us_states.json` was generated once, offline, and committed. There is no build
step and the page has no dependency on node or d3. Regenerate only to change the projection,
the canvas size, or the simplification level:

```bash
cd /tmp && mkdir geo && cd geo && npm init -y
npm install d3-geo topojson-client topojson-simplify us-atlas
node ~/Repositories/sao_website/assets/scripts/generate_us_geometry.mjs 0.3
cp geometry.json ~/Repositories/sao_website/assets/data/us_states.json
```

The argument is the fraction of vertices to keep. **0.3 is what shipped** — 54KB of path data
with Cape Cod, Long Island, the Delmarva peninsula and Michigan's Upper Peninsula all still
legible; 0.6 doubles the bytes for no visible gain.

Simplification happens in **topology space** (`presimplify`/`simplify` on the topology, not on
extracted features) so a border shared by two states keeps identical vertices on both sides.
Simplify the features separately and you get hairline gaps and overlaps along every state
line.

### Adding or changing a state's photograph

Drop a master into `assets/images/states/originals/` named by postal abbreviation
(`AZ.jpg`, `TX.png`, …; that folder is gitignored) and run:

```bash
./assets/scripts/add_state_images.sh
```

```bash
./assets/scripts/add_state_images.sh --force AZ
```

It crops each image to that state's own aspect ratio on the projection, scales it to the size
the state actually renders at (Rhode Island gets 120px, Texas 634px), writes
`assets/images/states/<abbr>.jpg`, and merges an entry into `state_images.json`.

#### What size to supply

Run `./assets/scripts/add_state_images.sh --spec` for the authoritative per-state table — it is
computed from the real geometry, not guessed. The summary:

- **There is no uniform aspect ratio, and you should not impose one.** Each state is cropped to
  its own silhouette's bounding box, which ranges from **0.44** (New Jersey, tall) to **2.89**
  (Tennessee, wide). A square master would be centre-cropped to those shapes anyway, so a
  uniform export just throws away pixels you chose.
- **The biggest box that ships is 657×352** (Alaska); Texas is 634×623. Seven small states
  (CT, DC, DE, NH, NJ, RI, VT) clamp at the 120px floor.
- **The largest master any state can use today is ~970px on the long edge.** 1600px gives
  comfortable headroom; beyond that is storage, not detail.
- Masters live in `assets/images/states/originals/`, which is **gitignored**, so their size
  never touches the repo. Keep them — they are what a re-render at a different density needs.

Any format `sips` opens works and the match is case-insensitive: `AZ.jpg`, `az.png`, `AZ.HEIC`,
`TX.tif` are all fine. Export sRGB.

**Illustrator is the wrong tool for photographs** — it would only be a crop-and-resize UI with a
lossy re-export in the middle. Drop the full-size photo in and let the script crop. Illustrator
*is* the right tool if you are compositing (a facility shot with a logo, a label, a montage); in
that case name each artboard by postal abbreviation and use File → Export → Export for Screens,
which writes `AZ.png`, `TX.png`, … straight into the naming convention. Export at the `rendered`
size from `--spec`, or any multiple of it.

**Framing beats resolution here.** The script centre-crops, and for a lot of astronomical images
the subject is not centred — that is what `ZOOM_OVERRIDES` and `FOCUS_OVERRIDES` exist for, and
why Florida needed `FL=0.32` with `FL=left`. If you are preparing art deliberately, pre-crop it
to the state's aspect from `--spec` and the script will pass it through essentially untouched.

**The merge is non-destructive**: an existing entry keeps its `credit` and `alt` exactly as
written and only `file` is touched, so a full `--force` regeneration of all 51 images cannot
lose a credit. This is why the manifest is JSON rather than a `STATE_IMAGES` object inside
`map_v1.js` — the hero and mosaic manifests live in the JS, and their scripts have to rewrite
code around hand-written prose to update it, which is exactly how `add_hero_images.sh` once
destroyed credits. Don't "unify" this back into the JS.

The whole set is currently **1.14MB for 51 images**; the script warns past ~1.6MB. Lower
`DENSITY` or `QUALITY` in the script if you blow through it.

`DENSITY` is 2.7 px per projection unit — a true 2x for Retina, since the map is ~1280 CSS px
wide for a 960-unit viewBox. It was 2.2 until the artwork was replaced wholesale. **Cost goes as
the square of this number**, and `MIN_W`/`MAX_W` must scale with it or the clamps silently eat
the increase: at 2.7 Alaska wants 656px and would have been cut back to the old 560 ceiling,
and the seven smallest states would have stayed at the old 96px floor.

Two crop knobs, because most Chandra frames are a small bright object in a wide field of black
sky — scale the whole frame into a state and the state reads as a hole in the map:

- `zoom` (default `0.68`) crops into the subject before the cover-resize.
- `focus` moves that crop off-centre. It takes **any CSS `background-position` value**, the same
  convention `HERO_MANIFEST` entries use: `center`, `left`, `bottom right`, `"30% 70%"`, `25%`.
  Percentages are the useful form — 0% holds the left or top edge, 100% the right or bottom, 50%
  centres — and a lone `top`/`bottom` is read as a vertical instruction, as in CSS. The Chandra
  launch photograph is why this exists: the shuttle is hard left with 60% black sky to the right,
  so a centred crop of it is a literally black rectangle (mean luminance 1.6/255 — it looked like
  Florida had been deleted from the map).

  In the environment form, separate the pair with a **comma**, since spaces separate the states:
  `FOCUS_OVERRIDES="FL=30%,70% AZ=left"`.

**Both are stored per state in `state_images.json` and are what make a regeneration
reproducible.** Edit them there to re-frame a state, or pass `ZOOM_OVERRIDES="FL=0.32"` /
`FOCUS_OVERRIDES="FL=left"` to experiment — whatever wins is written back to the manifest, so
the next run reproduces this one. They were environment-only at first, which meant the settings
that rescued Florida lived in nothing but a shell history and the next innocent `--force`
silently reverted it to a black rectangle. Verified: a `--force` with no environment variables
now reproduces every image byte-for-byte.

#### Facility banners, and the DC sunburst

A handful of states get a photograph of an SAO place above everything else on the card, so
"we are here" lands before any numbers. Data in `assets/data/state_facilities.json`, images in
`assets/images/facilities/` at **660x280** (2x the card's 330px width), masters in
`facilities/originals/` (gitignored). Currently AZ (Whipple), HI (the SMA), MA (60 Garden
Street) and DC (the Castle).

**Keep the list short.** It is not for states where SAO funds work or where an astronomer uses
our data — the science highlight and the spend figure already say that. Add an entry only where
SAO or the Smithsonian operates the place itself, or the banner stops meaning anything.

Two things the markup is careful about. Nothing in the banner is a heading, so putting it above
the card's `<h2>` cannot break heading order. And the full-bleed image cancels the card's padding
with **negative margins rather than `overflow: hidden`** — the card's pointer arrow is a
`::before` sitting outside its box, and `overflow: hidden` would clip it away. Hence the explicit
top corner radii, which differ between the desktop card (17px) and the mobile sheet (19px).

To regenerate a banner after dropping a master in:

```bash
sips -s format jpeg -s formatOptions 100 originals/az.webp --out /tmp/az.jpg
```

then scale to cover 660x280, crop with a vertical anchor chosen for the subject, and save at
quality 74. **Decode to JPEG first**: `sips` can *read* `.webp` but not *write* it, so a resize
or crop applied straight to a webp silently no-ops and you end up converting the full-size
original — it looks like it worked, and you get a 450KB "thumbnail". The current anchors are
AZ 0.95, HI 0.78, MA 0.52, DC 0.40; the subject sits low in the first two, and the mask fades the
bottom fifth of the image, so they need pushing up.

**DC's chip is the Smithsonian sunburst**, taken from `assets/favicon.svg` (copied to
`assets/images/states/dc.svg`) rather than sourced from the web — it is the authoritative file,
it is already a circle so it crops into the chip exactly, and being SVG it stays sharp at any
size. This also fixed a real bug: the chip used to be filled from the pattern built around DC's
own bounding box, a 3.5 x 4.2 unit sliver sitting hundreds of units away, so it tiled that
fragment across the circle instead of showing one image. Patterns are now built **per target**,
not per state.

#### Setting the crop visually

Guessing focus percentages blind across fifty images is miserable, so:

```bash
python3 assets/scripts/crop_tool.py
open assets/images/states/crop-tool.html
```

Each master gets a draggable rectangle showing **exactly the region that survives to the page**.
Drag to move the focus point, use the slider for zoom, and the card warns in red when the kept
region is smaller than the state's target box (i.e. the result will be upscaled and soft). Then
**Download crops.json** and:

```bash
python3 assets/scripts/crop_tool.py --apply ~/Downloads/crops.json
```

```bash
./assets/scripts/add_state_images.sh --force
```

`--apply` only writes `zoom` and `focus` into `state_images.json`; it never touches credits or
re-renders anything, so it is safe to run repeatedly. Verified round-trip: applying a crop changes
the output, and restoring the previous values reproduces the file byte-for-byte.

Two things about the rectangle, because the geometry is not obvious. The pipeline crops twice —
a `zoom` fraction of the master anchored at `focus`, then a **centred** cover-crop of that to the
state's target box. So the region that ships is the largest target-aspect rectangle centred inside
the zoom box, which is the composite the tool draws. And the masters are gitignored TIFFs that
browsers cannot open, so the tool writes small JPEG proxies to `originals/_proxy/` (also
gitignored) purely to have something to display; all the geometry is computed from the real
master dimensions, so dragging stays accurate.

#### Reviewing the whole set

```bash
python3 assets/scripts/contact_sheet.py
open assets/images/states/contact-sheet.html
```

Builds a review sheet showing every state twice: in its real silhouette with the real pattern
fill (exactly what ships) and as the flat crop. If the silhouette looks wrong but the crop looks
fine, the fix is `zoom`/`focus`, not a new photograph. Each card carries the credit, the pixel
box, the crop settings and a mean-luminance badge measured in the browser; you can tick states
and it hands back a paste-ready `add_state_images.sh --force …` command. The output is
gitignored — it is a tool, and it must not deploy to Pages.

**A trap when checking the map in the preview pane:** the pane sometimes stops repainting and
shows a stale frame, which looks exactly like every state having lost its fill. It is not real —
`getComputedStyle(path).fill` will happily report the right `url(#fill-XX)` while the pixels show
navy. Force a relayout (resize the viewport) before believing a screenshot of this page.

To check whether a new fill is too dark, measure it rather than squinting — paste into the
console on the page:

```js
const m = await (await fetch("assets/data/state_images.json")).json();
const c = document.createElement("canvas"), x = c.getContext("2d", {willReadFrequently: true});
for (const [abbr, e] of Object.entries(m)) {
  const i = new Image(); i.src = "assets/images/states/" + e.file; await i.decode();
  c.width = c.height = 48; x.drawImage(i, 0, 0, 48, 48);
  const d = x.getImageData(0, 0, 48, 48).data; let s = 0;
  for (let k = 0; k < d.length; k += 4) s += 0.2126*d[k] + 0.7152*d[k+1] + 0.0722*d[k+2];
  console.log(abbr, (s / (d.length/4)).toFixed(1));
}
```

Under ~10 means re-crop it. Plenty of states sit in the teens and look right — deep sky is
dark, and the state still reads because of its stroke.

**Credits are a condition of use, not a nicety.** Chandra imagery carries no copyright for
material produced under NAS8-03060, but NASA's guidelines ask for the credit given on each
image's own page, so every entry in `state_images.json` has one and the card prints it. The
credits were scraped from two different page templates (`div.photo_credit` on newer releases,
a "Fast Facts" table row on older ones); if you add an image by hand, copy the credit from its
Chandra page rather than writing a generic "NASA/CXC/SAO".

Where the pool allowed it, each state is filled with the image of the discovery **its own**
astronomers made — Colorado gets SDSS J1354+1327 (credited to Comerford at CU Boulder),
Oklahoma the lensed quasar Q2237+0305 (Dai, OU), New York the black-hole swarm around
Sgr A* (Hailey, Columbia). Arizona gets the MMT at Whipple and Florida the Chandra launch.
Keep that correspondence when you swap one out; it is most of why the map is worth looking at.

### The title gradient

`across-america.html` overrides `.grad-text` to red, white and blue, scoped to `.map-h1` so
"Discover Wonder" and every other use keeps the Smithsonian Science blues. Only
`background-image` is overridden — the 200% size, the clip-to-text and the `cfa-flow` animation
all still come from `style_v6.css`, including its `prefers-reduced-motion` rule.

It has **five stops with the first and last identical**, because the animation slides the
background from 0% to 200% across a 200%-wide gradient: the tile's edges must be the same colour
or the loop visibly jumps. That is the same reason the base rule is tiled A-B-A.

### Interaction notes (things that will bite you)

- **The lift is a cloned path on a top layer**, not the real one. SVG has no `z-index`, so a
  scaled state would otherwise be painted over by its neighbours. It is a *clone* because
  re-parenting a focused element drops its focus, and a *clone rather than a `<use>`* because
  shadow-cloned content keeps matching `.usmap-state` and ignores the lift's own rules.
- **The clone must restate `fill`.** It only carries `.usmap-lift-shape`, so without an
  explicit `fill` it falls back to the SVG default of black and an image-less state lifts as a
  black silhouette.
- **State borders live on the `.usmap-states` group, not on `.usmap-state`.** The clone
  inherits the group's stroke only if no rule matches the element directly; move `stroke` onto
  the states themselves and the lifted state keeps a thin blue border instead of the yellow
  one.
- **Image fills are set with `element.style.fill`, not a `fill` attribute** — the
  `.usmap-state` CSS rule would beat a presentation attribute.
- **`pointerover` fires when the page scrolls under a motionless mouse.** A keyboard user
  arrowing through states scrolls them into view, so without the `keyboardMode` guard a
  stationary cursor silently steals the selection back. A real `pointermove` re-arms hover,
  and also releases a keyboard pin so reaching for the mouse behaves normally.
- **Roving tabindex**: the map is one tab stop, not fifty-one. Left/Right move alphabetically,
  Up/Down to the nearest state north/south, Home/End to the first/last, Escape closes.
- **The card is measured after it is unhidden** (and with `offsetWidth`/`offsetHeight`, not
  `getBoundingClientRect`, because it carries a `scale()` while closed). Measure it hidden and
  it lands in the wrong corner. It is then clamped against the **viewport**, not just the
  stage — the stage is taller than the window on most screens — and the little arrow is
  dropped when that clamp moves the card away from its state.
- **The mobile `<select>` is not optional.** At 375px the whole country is ~340px wide, which
  puts Rhode Island at about two pixels; the picker is the only way in down there.
- **DC gets a chip in the Atlantic** on a leader line. At 3.5 x 4.2 projection units it cannot
  be hovered and cannot hold a photograph.
- `requestAnimationFrame` does not fire in a backgrounded tab, so the card opens via a forced
  reflow rather than waiting a frame, and the count-ups have a `setTimeout` backstop that
  writes the final value. Without it, switching tabs mid-count leaves the card reading 0.

## Adding to the rotating stats

Edit the `ROTATING_STATS` array near the top of [`assets/js/main_v4.js`](assets/js/main_v4.js):

```js
{ big: "1890", label: "Exploring the cosmos<br>since our founding" },
```

- `big` — the headline. Pure numbers (optionally with a trailing `+`, e.g. `"16+"`) count up
  each time they appear; anything else (`"Two"`, `"Thousands"`) displays as text, automatically
  smaller when longer than 6 characters.
- `label` — the line underneath; `<br>` is allowed.
- **Mind the commas between entries** — a missing comma is a syntax error that breaks the whole
  page (every section waits on JS-driven reveal animations). Check before pushing:

  ```bash
  node --check assets/js/main_v4.js
  ```

## Accessibility checks

The site is built to WCAG-minded standards. After meaningful changes, verify:

- **Automated audit** — run [axe-core](https://github.com/dequelabs/axe-core) against the page
  (e.g. paste into DevTools console):

  ```js
  const s = document.createElement("script");
  s.src = "https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.2/axe.min.js";
  s.onload = () => axe.run().then(r => console.log(r.violations));
  document.head.appendChild(s);
  ```

  Target: **zero violations** (the current baseline).

- **Images** — every `<img>` needs `alt` text; purely decorative images (logo overlays whose
  names appear in adjacent headings, the aria-hidden mosaic) use `alt=""`.
- **Keyboard** — Tab from the top: the "Skip to main content" link appears first; all links show
  a visible cyan focus outline; on mobile widths the closed menu must NOT be tabbable, Escape
  closes the open menu and returns focus to the toggle.
- **Invisible-but-focusable elements** — the header logo fades in only once the hero lockup
  scrolls away. `opacity: 0` and `pointer-events: none` do **not** remove a link from the tab
  order (`pointer-events` blocks the mouse only), so `.brand` also carries `visibility: hidden`,
  paired with `visibility: visible` under `.site-header.brand-visible`. Without it, Tab lands on
  an invisible 214px link immediately after the skip link. Same rule for anything else revealed
  on scroll.
- **Focus rings vs. `overflow: hidden`** — the global `:focus-visible` draws its outline 3px
  *outward*, which a clipping ancestor will silently paint away. `.impact-item` is
  `overflow: hidden` and its `.impact-acc-header` fills it to the padding-box edge, so that
  header overrides the offset to `-3px` (inward). Keep it negative; axe cannot detect a clipped
  outline, so this fails silently in automated scans. Check any new control placed flush inside
  a clipped container the same way.
- **Motion** — with `prefers-reduced-motion` enabled, reveals/mosaic/stat rotation all go static;
  the hero backdrop is already static (visitor-switched, no crossfade transition under reduced
  motion). Nothing on the page auto-advances anymore (the news feed's arrows are manual-only), so
  there's no pause/play control to maintain — if a future carousel *does* auto-advance, give it one
  (WCAG 2.2.2).
- **Structure** — one `<h1>`, logical heading order, `<main>` landmark present, nav landmarks
  labeled, decorative glyphs (↗ arrows) wrapped in `aria-hidden` spans.
- **External links** — every `target="_blank"` link carries
  `<span class="visually-hidden">(opens in a new tab)</span>` immediately before its `</a>`, so
  the jump to a new tab is announced (WCAG 3.2.5 / technique G201). The visible ↗ stays
  `aria-hidden`. Do **not** wrap the label in `<strong>` to do this — on the CfA buttons that
  picks up `.cfa strong { color: var(--si-yellow) }` and repaints the label gold. Add a span,
  nothing else. The one deliberate exception is the footer logo link, which duplicates the
  "Smithsonian Science" text link beside it and is hidden with `tabindex="-1" aria-hidden="true"`
  plus `alt=""` (both halves are required — `aria-hidden` alone on a focusable element is itself
  a violation).
- **`.visually-hidden`** — keep the `margin: -1px; padding: 0; border: 0` in that rule. Without
  them the 1px box can still contribute width and a flex gap next to the visible label, and it is
  now used on ~44 links.
- **The state map (`across-america.html`)** — run axe with a state card **open**, not just on
  the idle page; the card is most of the page's content and it does not exist until something is
  selected. Current baseline there is also zero violations. Three things to re-check by hand
  after touching it: the card's heading is an `<h2>` (the page's only heading above it is the
  `<h1>`, so an `<h3>` skips a level), the map is a single tab stop with arrow-key movement
  inside it, and keyboard focus is distinguishable from hover by **shape** — a white dashed
  ring versus a solid yellow one — not by colour alone. Browser focus outlines are suppressed
  on the states on purpose: an outline traces a state's bounding box rather than its silhouette
  and reads as a stray rectangle.
- **The map needs JavaScript**, unlike the rest of the site. The `<noscript>` block points at
  the published dataset instead. Screen readers run JS, so this is a no-JS limitation rather
  than an accessibility one, but it is worth knowing.

## Social sharing

Open Graph / Twitter card tags live in `index.html` and point at
`assets/images/social_card.jpg` (1200×630). If the site URL changes (e.g. a custom domain),
update the absolute `og:url` / `og:image` / `twitter:image` URLs.
