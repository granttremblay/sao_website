#!/usr/bin/env python3
"""Build a review sheet of every state fill on the SAO Across America map.

    python3 assets/scripts/contact_sheet.py
    open assets/images/states/contact-sheet.html

Shows each state twice: once in its real silhouette with the real pattern fill
(exactly what ships), and once as the flat cropped rectangle, so you can tell a
bad crop from a bad photograph. Alongside each is the credit, the pixel box,
the crop settings, and a mean-luminance reading measured in the browser.

Tick the states you want to replace and the sheet remembers them (localStorage)
and will hand you back a ready-to-paste list of filenames.

The output is gitignored: it is a working tool, not part of the site, and it
must not be published — it would otherwise deploy to GitHub Pages.
"""

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
GEOMETRY = ROOT / "assets" / "data" / "us_states.json"
IMAGES = ROOT / "assets" / "data" / "state_images.json"
STATS = ROOT / "assets" / "data" / "states.json"
OUT = ROOT / "assets" / "images" / "states" / "contact-sheet.html"


def esc(text):
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def main():
    geometry = {s["abbr"]: s for s in json.loads(GEOMETRY.read_text())}
    images = json.loads(IMAGES.read_text()) if IMAGES.exists() else {}
    stats = json.loads(STATS.read_text()).get("states", {}) if STATS.exists() else {}

    cards = []
    for abbr in sorted(geometry):
        geo = geometry[abbr]
        entry = images.get(abbr)
        name = (stats.get(abbr) or {}).get("name") or geo["name"]
        bx, by, bw, bh = geo["bbox"]

        if not entry:
            cards.append(
                f'<figure class="card is-empty" data-abbr="{abbr}">'
                f'<div class="shapes"><svg viewBox="{bx} {by} {bw} {bh}">'
                f'<path d="{geo["d"]}" fill="#16214a" stroke="rgba(173,196,240,.45)" '
                f'stroke-width="0.6"/></svg><div class="flat none">no image</div></div>'
                f'<figcaption><h2>{esc(name)} <span>{abbr}</span></h2>'
                f'<p class="credit">No entry in state_images.json — renders flat navy.</p>'
                f"</figcaption></figure>"
            )
            continue

        f = entry["file"]
        size = ""
        path = OUT.parent / f
        if path.exists():
            size = f"{path.stat().st_size / 1024:.0f}KB"
        zoom = entry.get("zoom", "?")
        focus = entry.get("focus", "center")
        highlight = (stats.get(abbr) or {}).get("highlight") or {}
        draft = highlight.get("source") == "draft"
        nohl = not highlight

        flags = []
        if draft:
            flags.append('<span class="flag draft">highlight: pending review</span>')
        if nohl:
            flags.append('<span class="flag none">no science highlight</span>')

        cards.append(f"""<figure class="card" data-abbr="{abbr}" data-file="{esc(f)}">
  <div class="shapes">
    <svg viewBox="{bx} {by} {bw} {bh}" aria-hidden="true">
      <defs>
        <pattern id="p-{abbr}" patternUnits="userSpaceOnUse" x="{bx}" y="{by}" width="{bw}" height="{bh}">
          <image href="{esc(f)}" x="0" y="0" width="{bw}" height="{bh}" preserveAspectRatio="xMidYMid slice"/>
        </pattern>
      </defs>
      <path d="{geo['d']}" fill="url(#p-{abbr})" stroke="rgba(173,196,240,.55)" stroke-width="0.6"/>
    </svg>
    <img class="flat" src="{esc(f)}" alt="" loading="lazy">
  </div>
  <figcaption>
    <h2>{esc(name)} <span>{abbr}</span></h2>
    <p class="credit">{esc(entry.get('credit') or '— no credit —')}</p>
    <p class="meta"><code>{esc(f)}</code> · {size} · zoom {esc(zoom)} · {esc(focus)}
      <span class="lum" data-file="{esc(f)}">…</span></p>
    <p class="flags">{''.join(flags)}</p>
    <label class="pick"><input type="checkbox"> replace this one</label>
  </figcaption>
</figure>""")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex">
<title>State fills — review sheet</title>
<style>
  :root {{ --navy:#050d24; --panel:#0e1a3d; --ink:#e8eefc; --dim:#8ea3cc; --yellow:#ffcd00; }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; padding:1.5rem clamp(1rem,3vw,3rem) 4rem; background:var(--navy); color:var(--ink);
         font:15px/1.5 "Geologica", -apple-system, system-ui, sans-serif; }}
  h1 {{ font-size:1.6rem; margin:0 0 .3rem; }}
  .lede {{ color:var(--dim); margin:0 0 1.2rem; max-width:70ch; }}
  .bar {{ position:sticky; top:0; z-index:5; display:flex; flex-wrap:wrap; gap:.6rem; align-items:center;
          padding:.8rem 0; margin-bottom:1.2rem; background:var(--navy);
          border-bottom:1px solid rgba(255,255,255,.1); }}
  button {{ font:inherit; font-size:.85rem; color:var(--ink); background:rgba(255,255,255,.08);
            border:1px solid rgba(255,255,255,.18); border-radius:8px; padding:.4rem .8rem; cursor:pointer; }}
  button:hover {{ background:rgba(255,255,255,.16); }}
  #count {{ color:var(--yellow); font-size:.85rem; margin-left:auto; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(330px,1fr)); gap:1rem; }}
  .card {{ margin:0; background:var(--panel); border:1px solid rgba(135,170,240,.18);
           border-radius:14px; overflow:hidden; display:flex; flex-direction:column; }}
  .card.picked {{ border-color:var(--yellow); box-shadow:0 0 0 1px var(--yellow) inset; }}
  .shapes {{ display:grid; grid-template-columns:1fr 1fr; gap:.4rem; padding:.6rem;
             background:#060f28; align-items:center; }}
  .shapes svg {{ width:100%; height:120px; }}
  .flat {{ width:100%; height:120px; object-fit:cover; border-radius:6px; display:block; }}
  .flat.none {{ display:grid; place-items:center; color:var(--dim); font-size:.8rem;
                background:rgba(255,255,255,.04); height:120px; }}
  figcaption {{ padding:.7rem .85rem .85rem; flex:1; display:flex; flex-direction:column; }}
  h2 {{ font-size:1rem; margin:0 0 .35rem; }}
  h2 span {{ color:var(--dim); font-weight:500; font-size:.8rem; }}
  .credit {{ font-size:.76rem; line-height:1.45; color:var(--dim); margin:0 0 .5rem; }}
  .meta {{ font-size:.7rem; color:#6f85b0; margin:0 0 .4rem; }}
  code {{ font-family:ui-monospace,Menlo,monospace; }}
  .lum {{ margin-left:.3rem; padding:.05rem .4rem; border-radius:99px; background:rgba(255,255,255,.08); }}
  .lum.dark {{ background:rgba(255,80,80,.2); color:#ffb3b3; }}
  .lum.okay {{ background:rgba(120,255,160,.12); color:#a8f0c4; }}
  .flags {{ margin:0 0 .5rem; display:flex; gap:.3rem; flex-wrap:wrap; }}
  .flag {{ font-size:.63rem; text-transform:uppercase; letter-spacing:.08em; padding:.12rem .45rem;
           border-radius:99px; }}
  .flag.draft {{ color:var(--yellow); background:rgba(255,205,0,.12); border:1px solid rgba(255,205,0,.3); }}
  .flag.none {{ color:#ff9d9d; background:rgba(255,80,80,.12); border:1px solid rgba(255,80,80,.3); }}
  .pick {{ margin-top:auto; font-size:.8rem; color:var(--dim); display:flex; gap:.4rem; align-items:center;
           cursor:pointer; }}
  #out {{ width:100%; margin-top:1.5rem; min-height:60px; font-family:ui-monospace,Menlo,monospace;
          font-size:.8rem; background:#0a1430; color:var(--ink); border:1px solid rgba(255,255,255,.18);
          border-radius:8px; padding:.6rem; }}
</style>
</head>
<body>
<h1>State fills — review sheet</h1>
<p class="lede">Left of each pair is the real silhouette with the real pattern fill, exactly as it
ships. Right is the flat crop. If the silhouette looks wrong but the crop looks good, the fix is
<code>zoom</code>/<code>focus</code> in <code>state_images.json</code>, not a new photograph.
Luminance is measured in your browser; under ~10 usually reads as a hole in the map.</p>

<div class="bar">
  <button id="byDark">Sort by darkest</button>
  <button id="byName">Sort A–Z</button>
  <button id="clear">Clear picks</button>
  <span id="count"></span>
</div>

<div class="grid" id="grid">
{chr(10).join(cards)}
</div>

<textarea id="out" readonly placeholder="Tick some states and the list of files to replace appears here."></textarea>

<script>
const grid = document.getElementById("grid");
const out = document.getElementById("out");
const count = document.getElementById("count");
const KEY = "sao-state-picks";
let picks = new Set(JSON.parse(localStorage.getItem(KEY) || "[]"));

function sync() {{
  for (const card of grid.querySelectorAll(".card")) {{
    const on = picks.has(card.dataset.abbr);
    card.classList.toggle("picked", on);
    const box = card.querySelector("input");
    if (box) box.checked = on;
  }}
  const list = [...picks].sort();
  count.textContent = list.length ? list.length + " marked for replacement" : "";
  out.value = list.length
    ? "Replace these — drop new masters into assets/images/states/originals/ named:\\n"
      + list.map(a => "  " + a + ".jpg").join("\\n")
      + "\\n\\nThen: ./assets/scripts/add_state_images.sh --force " + list.join(" ")
    : "";
  localStorage.setItem(KEY, JSON.stringify(list));
}}

grid.addEventListener("change", (e) => {{
  const card = e.target.closest(".card");
  if (!card) return;
  if (e.target.checked) picks.add(card.dataset.abbr); else picks.delete(card.dataset.abbr);
  sync();
}});

document.getElementById("clear").onclick = () => {{ picks = new Set(); sync(); }};
document.getElementById("byName").onclick = () => {{
  [...grid.children].sort((a, b) => a.dataset.abbr.localeCompare(b.dataset.abbr))
    .forEach(c => grid.append(c));
}};
document.getElementById("byDark").onclick = () => {{
  [...grid.children].sort((a, b) => (+a.dataset.lum || 999) - (+b.dataset.lum || 999))
    .forEach(c => grid.append(c));
}};

// Mean luminance, measured rather than eyeballed.
(async () => {{
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d", {{ willReadFrequently: true }});
  for (const span of document.querySelectorAll(".lum")) {{
    const img = new Image();
    img.src = span.dataset.file;
    try {{ await img.decode(); }} catch {{ span.textContent = "?"; continue; }}
    canvas.width = canvas.height = 48;
    ctx.drawImage(img, 0, 0, 48, 48);
    const d = ctx.getImageData(0, 0, 48, 48).data;
    let sum = 0;
    for (let i = 0; i < d.length; i += 4) sum += 0.2126*d[i] + 0.7152*d[i+1] + 0.0722*d[i+2];
    const mean = sum / (d.length / 4);
    span.textContent = "lum " + mean.toFixed(0);
    span.classList.add(mean < 10 ? "dark" : "okay");
    span.closest(".card").dataset.lum = mean.toFixed(1);
  }}
}})();

sync();
</script>
</body>
</html>
"""

    OUT.write_text(html)
    sized = sum((OUT.parent / e["file"]).stat().st_size for e in images.values()
                if (OUT.parent / e["file"]).exists())
    print(f"wrote {OUT.relative_to(ROOT)}")
    print(f"  {len(images)} fills, {sized / 1024 / 1024:.2f}MB total")
    missing = sorted(set(geometry) - set(images))
    if missing:
        print(f"  states with no image: {', '.join(missing)}")


if __name__ == "__main__":
    main()
