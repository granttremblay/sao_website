#!/usr/bin/env python3
"""Visual crop/focus picker for the state map fills.

    python3 assets/scripts/crop_tool.py            # build proxies + the page
    open assets/images/states/crop-tool.html       # drag the boxes
    python3 assets/scripts/crop_tool.py --apply ~/Downloads/crops.json
    ./assets/scripts/add_state_images.sh --force   # re-render with them

Guessing `focus` percentages blind for fifty images is miserable, so this
draws the actual crop over each master and lets you drag it. The rectangle is
exactly the region that survives to the page.

Masters are TIFFs and are gitignored, so browsers cannot open them directly;
this writes small JPEG proxies next to them (also gitignored) purely so the
page has something to show. The geometry is computed from the real master
dimensions, not from the proxy, so dragging is accurate.

WHAT THE RECTANGLE MEANS. add_state_images.sh crops in two steps: it takes a
`zoom` fraction of the master anchored at `focus`, then cover-crops that to
the state's target box, which is a CENTRED crop. So the region that actually
ships is the largest target-aspect rectangle centred inside the zoom box.
That composite is what you drag here, and the zoom/focus values are derived
back out of it — which is why moving the box changes `focus` and the slider
changes `zoom`.
"""

import argparse
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
GEOMETRY = ROOT / "assets" / "data" / "us_states.json"
MANIFEST = ROOT / "assets" / "data" / "state_images.json"
SRC = ROOT / "assets" / "images" / "states" / "originals"
PROXY = SRC / "_proxy"
OUT = ROOT / "assets" / "images" / "states" / "crop-tool.html"

# Must match add_state_images.sh.
DENSITY, MIN_W, MAX_W = 2.7, 120, 700
PROXY_MAX = 700


def target_box(bw, bh):
    w = max(MIN_W, min(MAX_W, round(bw * DENSITY)))
    h = max(1, round(w * bh / bw))
    return w, h


def master_for(abbr):
    if not SRC.is_dir():
        return None
    for p in sorted(SRC.iterdir()):
        if p.is_file() and not p.name.startswith(".") and p.stem.upper() == abbr:
            return p
    return None


def dimensions(path):
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)],
                         capture_output=True, text=True).stdout
    w = h = None
    for line in out.splitlines():
        if "pixelWidth" in line:
            w = int(line.split(":")[1])
        elif "pixelHeight" in line:
            h = int(line.split(":")[1])
    return w, h


def apply_crops(path):
    data = json.loads(pathlib.Path(path).read_text())
    manifest = json.loads(MANIFEST.read_text())
    changed = []
    for abbr, crop in sorted(data.items()):
        if abbr not in manifest:
            print(f"  skip {abbr}: not in the manifest")
            continue
        before = (manifest[abbr].get("zoom"), manifest[abbr].get("focus"))
        after = (str(crop["zoom"]), str(crop["focus"]))
        if before != after:
            manifest[abbr]["zoom"], manifest[abbr]["focus"] = after
            changed.append(f"{abbr} {before[0]}/{before[1]} -> {after[0]}/{after[1]}")
    MANIFEST.write_text(json.dumps({k: manifest[k] for k in sorted(manifest)},
                                   indent=1, ensure_ascii=False) + "\n")
    print(f"updated {len(changed)} states in {MANIFEST.relative_to(ROOT)}")
    for line in changed:
        print("  " + line)
    if changed:
        print("\nNow re-render them:")
        print("  ./assets/scripts/add_state_images.sh --force "
              + " ".join(c.split()[0] for c in changed))


def build():
    geometry = {s["abbr"]: s for s in json.loads(GEOMETRY.read_text())}
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    PROXY.mkdir(parents=True, exist_ok=True)

    states, missing = [], []
    for abbr in sorted(geometry):
        master = master_for(abbr)
        if master is None:
            missing.append(abbr)
            continue
        mw, mh = dimensions(master)
        if not mw or not mh:
            missing.append(abbr)
            continue

        proxy = PROXY / f"{abbr}.jpg"
        if not proxy.exists() or proxy.stat().st_mtime < master.stat().st_mtime:
            subprocess.run(["sips", "-Z", str(PROXY_MAX), "-s", "format", "jpeg",
                            "-s", "formatOptions", "70", str(master), "--out", str(proxy)],
                           capture_output=True)

        _, _, bw, bh = geometry[abbr]["bbox"]
        tw, th = target_box(bw, bh)
        entry = manifest.get(abbr, {})
        states.append({
            "abbr": abbr,
            "name": geometry[abbr]["name"],
            "proxy": f"originals/_proxy/{abbr}.jpg",
            "mw": mw, "mh": mh,
            "tw": tw, "th": th,
            "zoom": float(entry.get("zoom", 0.68)),
            "focus": entry.get("focus", "center"),
        })

    OUT.write_text(PAGE.replace("__DATA__", json.dumps(states)))
    print(f"wrote {OUT.relative_to(ROOT)} with {len(states)} states")
    print(f"  proxies in {PROXY.relative_to(ROOT)} (gitignored)")
    if missing:
        print(f"  no master, skipped: {', '.join(missing)}")


PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex">
<title>State fills — crop &amp; focus</title>
<style>
  :root { --navy:#050d24; --panel:#0e1a3d; --ink:#e8eefc; --dim:#8ea3cc; --yellow:#ffcd00; }
  * { box-sizing:border-box; }
  body { margin:0; padding:1.5rem clamp(1rem,3vw,3rem) 5rem; background:var(--navy); color:var(--ink);
         font:15px/1.5 "Geologica",-apple-system,system-ui,sans-serif; }
  h1 { font-size:1.6rem; margin:0 0 .3rem; }
  .lede { color:var(--dim); max-width:72ch; margin:0 0 1.2rem; }
  .bar { position:sticky; top:0; z-index:5; display:flex; gap:.6rem; align-items:center; flex-wrap:wrap;
         padding:.8rem 0; margin-bottom:1rem; background:var(--navy);
         border-bottom:1px solid rgba(255,255,255,.1); }
  button { font:inherit; font-size:.85rem; color:var(--ink); background:rgba(255,255,255,.08);
           border:1px solid rgba(255,255,255,.18); border-radius:8px; padding:.4rem .8rem; cursor:pointer; }
  button:hover { background:rgba(255,255,255,.16); }
  button.primary { background:var(--yellow); color:#15203d; border-color:var(--yellow); font-weight:600; }
  #status { color:var(--yellow); font-size:.85rem; margin-left:auto; }
  .grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(300px,1fr)); gap:1rem; }
  .card { background:var(--panel); border:1px solid rgba(135,170,240,.18); border-radius:14px;
          padding:.7rem; }
  .card.dirty { border-color:var(--yellow); }
  .stage { position:relative; user-select:none; touch-action:none; background:#000;
           border-radius:8px; overflow:hidden; cursor:grab; }
  .stage.dragging { cursor:grabbing; }
  .stage img { display:block; width:100%; opacity:.45; }
  .box { position:absolute; border:2px solid var(--yellow); box-shadow:0 0 0 9999px rgba(0,0,0,.55);
         pointer-events:none; }
  .box::after { content:""; position:absolute; inset:0; border:1px solid rgba(255,255,255,.35); }
  h2 { font-size:.95rem; margin:.55rem 0 .3rem; }
  h2 span { color:var(--dim); font-weight:500; font-size:.78rem; }
  .row { display:flex; align-items:center; gap:.5rem; font-size:.75rem; color:var(--dim); }
  input[type=range] { flex:1; accent-color:var(--yellow); }
  .vals { font-family:ui-monospace,Menlo,monospace; font-size:.72rem; color:#9db4dd; margin-top:.3rem; }
  .reset { font-size:.7rem; padding:.15rem .45rem; }
  textarea { width:100%; margin-top:1.2rem; min-height:120px; font-family:ui-monospace,Menlo,monospace;
             font-size:.78rem; background:#0a1430; color:var(--ink);
             border:1px solid rgba(255,255,255,.18); border-radius:8px; padding:.6rem; }
</style>
</head>
<body>
<h1>State fills — crop &amp; focus</h1>
<p class="lede">The yellow rectangle is exactly the region that survives to the page. Drag it to
move the focus point; the slider changes how much of the master is used. Dimmed areas get thrown
away. When you are happy, <strong>Download crops.json</strong> and run
<code>python3 assets/scripts/crop_tool.py --apply &lt;file&gt;</code>, then re-render.</p>

<div class="bar">
  <button id="download" class="primary">Download crops.json</button>
  <button id="copy">Copy JSON</button>
  <button id="resetAll">Reset all to default</button>
  <span id="status"></span>
</div>

<div class="grid" id="grid"></div>
<textarea id="out" readonly></textarea>

<script>
const STATES = __DATA__;
const KEY = "sao-crop-tool";
const saved = JSON.parse(localStorage.getItem(KEY) || "{}");
const grid = document.getElementById("grid");
const out = document.getElementById("out");
const status = document.getElementById("status");

// focus string -> {fx, fy} in 0..1, matching the CSS background-position
// subset the shell script understands.
const KEYWORD = { left:0, right:1, top:0, bottom:1, center:.5, centre:.5 };
const VERTICAL = new Set(["top", "bottom"]);
function parseFocus(str) {
  const parts = String(str).replace(/,/g, " ").trim().split(/\s+/).filter(Boolean);
  const axis = t => t.endsWith("%") ? Math.min(1, Math.max(0, parseFloat(t) / 100))
                                    : (KEYWORD[t.toLowerCase()] ?? .5);
  if (!parts.length) return { fx:.5, fy:.5 };
  if (parts.length === 1) {
    return VERTICAL.has(parts[0].toLowerCase())
      ? { fx:.5, fy:axis(parts[0]) } : { fx:axis(parts[0]), fy:.5 };
  }
  const [a, b] = [parts[0].toLowerCase(), parts[1].toLowerCase()];
  return (VERTICAL.has(a) || b === "left" || b === "right")
    ? { fx:axis(b), fy:axis(a) } : { fx:axis(a), fy:axis(b) };
}
const pct = n => (Math.round(n * 1000) / 10).toFixed(1).replace(/\.0$/, "") + "%";

// The shipped region: the zoom box is zoom x the master, and the cover-crop to
// the target box is centred inside it, so the visible rect is the largest
// target-aspect rectangle that fits in the zoom box.
function visibleRect(s, zoom) {
  const zw = s.mw * zoom, zh = s.mh * zoom;
  const ar = s.tw / s.th;
  let vw, vh;
  if (zw / zh > ar) { vh = zh; vw = zh * ar; } else { vw = zw; vh = zw / ar; }
  return { zw, zh, vw, vh };
}

for (const s of STATES) {
  const init = saved[s.abbr] || { zoom:s.zoom, focus:s.focus };
  s.state = { zoom:parseFloat(init.zoom), ...parseFocus(init.focus) };

  const card = document.createElement("div");
  card.className = "card";
  card.innerHTML = `
    <div class="stage" data-abbr="${s.abbr}">
      <img src="${s.proxy}" alt="" draggable="false">
      <div class="box"></div>
    </div>
    <h2>${s.name} <span>${s.abbr} · ${s.tw}&times;${s.th} · master ${s.mw}&times;${s.mh}</span></h2>
    <div class="row">
      <label>zoom</label>
      <input type="range" min="0.2" max="1" step="0.01" value="${s.state.zoom}">
      <button class="reset">reset</button>
    </div>
    <div class="vals"></div>`;
  grid.appendChild(card);
  s.el = {
    stage: card.querySelector(".stage"),
    box: card.querySelector(".box"),
    range: card.querySelector("input"),
    vals: card.querySelector(".vals"),
    card
  };

  s.el.range.addEventListener("input", () => {
    s.state.zoom = parseFloat(s.el.range.value);
    draw(s); persist();
  });
  s.el.card.querySelector(".reset").addEventListener("click", () => {
    s.state = { zoom:0.68, fx:.5, fy:.5 };
    s.el.range.value = 0.68;
    draw(s); persist();
  });

  let dragging = false, startX = 0, startY = 0, startFx = 0, startFy = 0;
  s.el.stage.addEventListener("pointerdown", (e) => {
    dragging = true; s.el.stage.classList.add("dragging");
    s.el.stage.setPointerCapture(e.pointerId);
    startX = e.clientX; startY = e.clientY; startFx = s.state.fx; startFy = s.state.fy;
  });
  s.el.stage.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    const scale = s.el.stage.clientWidth / s.mw;      // displayed px per master px
    const { zw, zh } = visibleRect(s, s.state.zoom);
    const freeX = s.mw - zw, freeY = s.mh - zh;       // how far the zoom box can travel
    const dx = (e.clientX - startX) / scale;
    const dy = (e.clientY - startY) / scale;
    // Dragging right should reveal more of the LEFT of the image, i.e. move the
    // crop window left, hence the negative sign.
    s.state.fx = freeX > 0 ? Math.min(1, Math.max(0, startFx - dx / freeX)) : .5;
    s.state.fy = freeY > 0 ? Math.min(1, Math.max(0, startFy - dy / freeY)) : .5;
    draw(s);
  });
  const stop = (e) => { if (dragging) { dragging = false; s.el.stage.classList.remove("dragging"); persist(); } };
  s.el.stage.addEventListener("pointerup", stop);
  s.el.stage.addEventListener("pointercancel", stop);

  draw(s);
}

function draw(s) {
  const { zw, zh, vw, vh } = visibleRect(s, s.state.zoom);
  const ox = (s.mw - zw) * s.state.fx;   // zoom box top-left, in master px
  const oy = (s.mh - zh) * s.state.fy;
  const vx = ox + (zw - vw) / 2;          // visible rect is centred in the zoom box
  const vy = oy + (zh - vh) / 2;
  const b = s.el.box.style;
  b.left = (vx / s.mw * 100) + "%";
  b.top = (vy / s.mh * 100) + "%";
  b.width = (vw / s.mw * 100) + "%";
  b.height = (vh / s.mh * 100) + "%";

  const soft = Math.round(vw) < s.tw;
  s.el.vals.innerHTML = `zoom ${s.state.zoom.toFixed(2)} · focus ${pct(s.state.fx)} ${pct(s.state.fy)}`
    + ` · keeps ${Math.round(vw)}&times;${Math.round(vh)}px`
    + (soft ? ` <span style="color:#ff9d9d">· upscaled, needs ${s.tw}</span>` : "");
  const changed = s.state.zoom.toFixed(2) !== (+s.zoom).toFixed(2)
    || pct(s.state.fx) + " " + pct(s.state.fy) !== normalise(s.focus);
  s.el.card.classList.toggle("dirty", changed);
}

function normalise(focus) { const f = parseFocus(focus); return pct(f.fx) + " " + pct(f.fy); }

function persist() {
  const data = {};
  let dirty = 0;
  for (const s of STATES) {
    data[s.abbr] = { zoom:s.state.zoom.toFixed(2), focus:`${pct(s.state.fx)} ${pct(s.state.fy)}` };
    if (s.el.card.classList.contains("dirty")) dirty++;
  }
  localStorage.setItem(KEY, JSON.stringify(data));
  out.value = JSON.stringify(data, null, 1);
  status.textContent = dirty ? `${dirty} changed` : "no changes yet";
}

document.getElementById("copy").onclick = () => {
  out.select(); navigator.clipboard.writeText(out.value);
  status.textContent = "copied";
};
document.getElementById("download").onclick = () => {
  const blob = new Blob([out.value], { type:"application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = "crops.json"; a.click();
  URL.revokeObjectURL(a.href);
};
document.getElementById("resetAll").onclick = () => {
  for (const s of STATES) {
    s.state = { zoom:0.68, fx:.5, fy:.5 };
    s.el.range.value = 0.68;
    draw(s);
  }
  persist();
};

persist();
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", metavar="CROPS_JSON",
                    help="merge a crops.json from the tool into state_images.json")
    args = ap.parse_args()
    if args.apply:
        apply_crops(args.apply)
    else:
        if not SRC.is_dir():
            sys.exit(f"No {SRC} — drop masters there first.")
        build()


if __name__ == "__main__":
    main()
