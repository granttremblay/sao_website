#!/usr/bin/env bash
#
# Add or refresh the photographs that fill the states on across-america.html.
#
#   1. Drop masters into assets/images/states/originals/ named by postal
#      abbreviation: AZ.jpg, TX.png, NY.jpeg ... (that folder is gitignored,
#      so the full-size originals never enter the repo).
#   2. Run this script.
#
#   ./assets/scripts/add_state_images.sh            # process every new master
#   ./assets/scripts/add_state_images.sh AZ TX      # just these two
#   ./assets/scripts/add_state_images.sh --force AZ # re-process one that exists
#   ZOOM_OVERRIDES="FL=0.45 AZ=1.0" ./assets/scripts/add_state_images.sh --force FL AZ
#   ./assets/scripts/add_state_images.sh --spec   # per-state target sizes, then stop
#   ./assets/scripts/add_state_images.sh --force --reset-crop   # after replacing
#                                                   # the masters wholesale: ignores
#                                                   # the zoom/focus recorded for the
#                                                   # PREVIOUS photographs, which were
#                                                   # tuned to a different subject
#
# For each master it crops to that state's own aspect ratio on the Albers USA
# projection (read from assets/data/us_states.json), scales it to the size the
# state actually renders at, writes assets/images/states/<abbr>.jpg, and merges
# an entry into assets/data/state_images.json.
#
# THE MERGE IS KEY-BY-KEY AND NON-DESTRUCTIVE. An existing entry keeps its
# `credit` and `alt` exactly as written; only `file` and the generated size
# fields are touched. Credits are hand-checked against each image's source
# page and are the one thing here that cannot be regenerated, which is why
# this script writes JSON rather than rewriting a manifest inside the
# JavaScript the way add_hero_images.sh does. Keep it that way.
#
# A new state gets an empty credit and a TODO alt, and the script prints them
# at the end so they are not silently shipped blank.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SRC_DIR="$ROOT/assets/images/states/originals"
OUT_DIR="$ROOT/assets/images/states"
GEOMETRY="$ROOT/assets/data/us_states.json"
MANIFEST="$ROOT/assets/data/state_images.json"

# Pixels per projection unit. The map is ~1280 CSS px wide for a 960-unit
# viewBox, i.e. 1.33 px/unit, so 2.7 is a true 2x for Retina. It was 2.2
# (~1.65x) until the art was replaced wholesale and it was worth paying for.
# Raise it further and the page gets heavier fast — cost goes as the SQUARE of
# this number, and the budget is the whole set under ~1.6MB.
# MIN_W and MAX_W must scale with it, or the clamps silently eat the increase:
# at 2.7 Alaska wants 656px and would have been cut back to the old 560 ceiling,
# and the seven smallest states would have sat at the old 96px floor.
DENSITY=2.7
MIN_W=120     # below this even Rhode Island looks like a smudge
MAX_W=700     # above this Texas and Alaska dominate the page weight
QUALITY=72

# Fraction of the master kept before the cover-crop. Most Chandra frames are a
# bright object in a wide field of black sky; scaling the whole frame into a
# state silhouette fills it mostly with that black and the state reads as a
# hole in the map. Cropping into the centre first lands the subject in the
# state. 1.0 disables it. Per-state overrides live in ZOOM_OVERRIDES below,
# for frames whose subject is not centred or needs more context.
ZOOM=0.68

# Where in the master the zoom crop is taken from. sips centre-crops by
# default, which is wrong whenever the subject is off to one side -- the
# Chandra launch photograph has the shuttle hard left and 60% black sky to
# the right, so a centred crop of it is a black rectangle. Values are
# any CSS background-position value -- the SAME convention HERO_MANIFEST uses:
#   center | left | right | top | bottom | "30% 70%" | "left top" | "25%"
# Percentages are the useful form: 0% holds the left/top edge, 100% the
# right/bottom, 50% centres. Set it per state in state_images.json, or pass
#   FOCUS_OVERRIDES="FL=30%,70%" ZOOM_OVERRIDES="FL=0.4" ./add_state_images.sh --force FL
# (use a comma in the environment form, since spaces separate the pairs).

FORCE=0
SPEC=0
RESET_CROP=0
ARGS=()
for arg in "$@"; do
  case "$arg" in
    --force)      FORCE=1 ;;
    --spec)       SPEC=1 ;;
    --reset-crop) RESET_CROP=1 ;;
    *)            ARGS+=("$arg") ;;
  esac
done

if [[ ! -d "$SRC_DIR" ]]; then
  echo "No $SRC_DIR — create it and drop masters in named AZ.jpg, TX.png, ..." >&2
  exit 1
fi
if [[ ! -f "$GEOMETRY" ]]; then
  echo "Missing $GEOMETRY. Generate it first (assets/scripts/generate_us_geometry.mjs)." >&2
  exit 1
fi

mkdir -p "$OUT_DIR"

# --spec: print what each state actually needs, then stop. Use this when
# preparing replacement artwork -- it is the authoritative answer to "what size
# should I export?", computed from the real geometry rather than guessed.
if [[ $SPEC -eq 1 ]]; then
  python3 - "$GEOMETRY" "$DENSITY" "$MIN_W" "$MAX_W" "$ZOOM" <<'SPEC_PY'
import json, sys
geometry, density, min_w, max_w, zoom = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])
rows = []
for s in json.load(open(geometry)):
    _, _, bw, bh = s["bbox"]
    w = max(min_w, min(max_w, round(bw * density)))
    h = max(1, round(w * bh / bw))
    rows.append((s["abbr"], w, h, bw / bh, round(max(w, h) / zoom)))
rows.sort(key=lambda r: -r[1] * r[2])
print()
print(f"Per-state render targets (density {density} px/unit, zoom {zoom}).")
print("'rendered' is the exact pixel box that ships. 'aspect' is w/h -- match it")
print("if you want to control the framing yourself; ignore it and the script")
print("centre-crops to it for you. 'master >=' is the smallest useful source.")
print()
print(f"{'':5}{'rendered':>12}{'aspect':>9}{'master >=':>11}")
for abbr, w, h, ar, need in rows:
    print(f"{abbr:5}{str(w) + 'x' + str(h):>12}{ar:9.2f}{need:>11}")
print()
print(f"Largest master any state can use: {max(r[4] for r in rows)}px on the long edge.")
print("Beyond ~1600px is headroom for a future density bump, not detail that")
print("reaches the page today.")
SPEC_PY
  exit 0
fi

command -v sips >/dev/null || { echo "sips not found (this script is macOS-only)." >&2; exit 1; }

# Which abbreviations to process.
if [[ ${#ARGS[@]} -gt 0 ]]; then
  TARGETS=("${ARGS[@]}")
else
  # Only files named exactly for a state the map draws. Alternates and working
  # files (OR_2.tiff, notes.md, .DS_Store) are skipped rather than taken as
  # targets — feeding one through would abort the whole run on the geometry
  # lookup, after some states had already been written.
  DRAWABLE="$(python3 -c "
import json, sys
print(' '.join(s['abbr'] for s in json.load(open(sys.argv[1]))))
" "$GEOMETRY")"
  TARGETS=()
  SKIPPED_FILES=()
  for f in "$SRC_DIR"/*; do
    [[ -f "$f" ]] || continue
    base="$(basename "$f")"
    [[ "$base" == .* ]] && continue
    cand="$(echo "${base%%.*}" | tr '[:lower:]' '[:upper:]')"
    if [[ " $DRAWABLE " == *" $cand "* ]]; then
      TARGETS+=("$cand")
    else
      SKIPPED_FILES+=("$base")
    fi
  done
  if [[ ${#SKIPPED_FILES[@]} -gt 0 ]]; then
    echo "Not state names, ignored: ${SKIPPED_FILES[*]}"
  fi
fi

[[ ${#TARGETS[@]} -gt 0 ]] || { echo "No masters found in $SRC_DIR"; exit 0; }

PROCESSED=()
CROP_SETTINGS=()
for abbr in "${TARGETS[@]}"; do
  abbr="$(echo "$abbr" | tr '[:lower:]' '[:upper:]')"
  # Case-insensitive match on any extension sips can open, so AZ.PNG, az.jpeg
  # and AZ.HEIC all work without the caller having to think about it.
  master="$(find "$SRC_DIR" -maxdepth 1 -type f -iname "$abbr.*" \
    ! -iname "*.md" ! -iname "*.txt" ! -iname ".*" 2>/dev/null | sort | head -1)"
  if [[ -z "$master" ]]; then
    echo "  skip $abbr — no master in $SRC_DIR" >&2
    continue
  fi

  out="$OUT_DIR/$(echo "$abbr" | tr '[:upper:]' '[:lower:]').jpg"
  if [[ -f "$out" && $FORCE -eq 0 ]]; then
    echo "  skip $abbr — $out exists (use --force to replace)"
    continue
  fi

  # Target box: the state's own bounding box on the projection, scaled.
  read -r TW TH < <(python3 - "$GEOMETRY" "$abbr" "$DENSITY" "$MIN_W" "$MAX_W" <<'PY'
import json, sys
geometry, abbr, density, min_w, max_w = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
states = {s["abbr"]: s for s in json.load(open(geometry))}
if abbr not in states:
    sys.exit(f"{abbr} is not a state the map draws")
_, _, bw, bh = states[abbr]["bbox"]
w = max(min_w, min(max_w, round(bw * density)))
h = max(1, round(w * bh / bw))
print(w, h)
PY
)

  # Keep the master's own extension on the scratch copy. Handing sips a .jpg
  # name holding TIFF bytes makes it warn on every single operation, which
  # buries any real error in noise.
  tmp="$(mktemp -t state_img).${master##*.}"
  cp "$master" "$tmp"

  # Crop settings resolve in three steps, weakest first:
  #   1. the ZOOM / "center" defaults at the top of this file
  #   2. whatever is already recorded for this state in state_images.json
  #   3. ZOOM_OVERRIDES / FOCUS_OVERRIDES from the environment
  # Step 2 is what makes a regeneration reproducible. Florida needs a 0.32
  # crop anchored left or it renders as a black rectangle; before these were
  # persisted they lived only in whatever shell command last ran, so a later
  # `--force` silently undid them. Whatever wins here is written back to the
  # manifest at the end, so the next run reproduces this one exactly.
  read -r zoom focus < <(python3 - "$MANIFEST" "$abbr" "$ZOOM" "$RESET_CROP" <<'CROP_PY'
import json, pathlib, sys
manifest_path, abbr, default_zoom, reset = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4] == "1"
entry = {}
if not reset and manifest_path.exists():
    try:
        entry = json.loads(manifest_path.read_text()).get(abbr, {}) or {}
    except json.JSONDecodeError:
        entry = {}
print(entry.get("zoom", default_zoom), entry.get("focus", "center"))
CROP_PY
)

  for pair in ${ZOOM_OVERRIDES:-}; do
    if [[ "${pair%%=*}" == "$abbr" ]]; then zoom="${pair##*=}"; fi
  done
  for pair in ${FOCUS_OVERRIDES:-}; do
    if [[ "${pair%%=*}" == "$abbr" ]]; then focus="${pair##*=}"; focus="${focus//,/ }"; fi
  done

  CROP_SETTINGS+=("$abbr=$zoom=$focus")

  # Crop into the subject before the cover-resize.
  if [[ "$zoom" != "1.0" && "$zoom" != "1" ]]; then
    read -r ZW ZH < <(sips -g pixelWidth -g pixelHeight "$tmp" | awk '/pixelWidth/{w=$2} /pixelHeight/{h=$2} END{print w, h}')
    read -r CW CH OX OY < <(python3 -c '
import sys
w, h, z, focus = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
cw, ch = max(8, int(w * z)), max(8, int(h * z))

# focus is a CSS background-position value, the same convention HERO_MANIFEST
# entries use: keywords, percentages, or a pair of either. 0% keeps the left
# or top edge, 100% the right or bottom, 50% centres. A single value sets the
# horizontal and centres vertically, exactly as CSS does.
KEY = {"left": 0.0, "right": 1.0, "top": 0.0, "bottom": 1.0, "center": 0.5, "centre": 0.5}
VERTICAL = {"top", "bottom"}

def axis(token):
    token = token.strip().lower()
    if token.endswith("%"):
        return max(0.0, min(1.0, float(token[:-1]) / 100.0))
    if token in KEY:
        return KEY[token]
    raise SystemExit("unusable focus value: " + token)

parts = [t for t in focus.replace(",", " ").split() if t]
if not parts:
    fx = fy = 0.5
elif len(parts) == 1:
    # A lone "top"/"bottom" is a VERTICAL instruction in CSS, not horizontal.
    if parts[0].strip().lower() in VERTICAL:
        fx, fy = 0.5, axis(parts[0])
    else:
        fx, fy = axis(parts[0]), 0.5
else:
    a, b = parts[0].strip().lower(), parts[1].strip().lower()
    # CSS allows the pair in either order when keywords name their own axis.
    if a in VERTICAL or b in {"left", "right"}:
        fy, fx = axis(a), axis(b)
    else:
        fx, fy = axis(a), axis(b)

print(cw, ch, round((w - cw) * fx), round((h - ch) * fy))
' "$ZW" "$ZH" "$zoom" "$focus")
    # --cropOffset takes Y then X, and only applies alongside -c.
    sips -c "$CH" "$CW" --cropOffset "$OY" "$OX" "$tmp" >/dev/null
  fi

  # Scale so the image COVERS the target box, then centre-crop to it. sips -z
  # takes an exact height/width, so the proportional sizes are computed first
  # rather than letting sips squash the frame.
  read -r SW SH < <(sips -g pixelWidth -g pixelHeight "$tmp" | awk '/pixelWidth/{w=$2} /pixelHeight/{h=$2} END{print w, h}')
  read -r RW RH < <(python3 -c "
import math,sys
sw,sh,tw,th = map(float, sys.argv[1:5])
s = max(tw/sw, th/sh)
print(max(int(math.ceil(sw*s)), int(tw)), max(int(math.ceil(sh*s)), int(th)))
" "$SW" "$SH" "$TW" "$TH")

  sips -z "$RH" "$RW" "$tmp" >/dev/null
  sips -c "$TH" "$TW" "$tmp" >/dev/null
  sips -s format jpeg -s formatOptions "$QUALITY" "$tmp" --out "$out" >/dev/null
  rm -f "$tmp"

  bytes=$(wc -c < "$out" | tr -d ' ')
  echo "  $abbr -> ${out#$ROOT/}  ${TW}x${TH}  $((bytes / 1024))KB"
  PROCESSED+=("$abbr")
done

[[ ${#PROCESSED[@]} -gt 0 ]] || { echo "Nothing processed."; exit 0; }

# Merge into the manifest, preserving every hand-written field.
python3 - "$MANIFEST" "$OUT_DIR" "${CROP_SETTINGS[@]}" <<'PY'
import json, os, pathlib, sys

manifest_path = pathlib.Path(sys.argv[1])
out_dir = pathlib.Path(sys.argv[2])
# "AZ=0.55=left" per entry: the crop that actually produced this image.
crop_settings = [spec.split("=") for spec in sys.argv[3:]]

manifest = {}
if manifest_path.exists():
    try:
        manifest = json.loads(manifest_path.read_text())
    except json.JSONDecodeError as exc:
        # Never overwrite a manifest we cannot fully read: the credits in it
        # are the only copy. Same refusal as add_hero_images.sh.
        sys.exit(f"ERROR: {manifest_path} is not valid JSON ({exc}). Nothing written.")

blank = []
processed = []
for abbr, zoom, focus in crop_settings:
    processed.append(abbr)
    entry = manifest.get(abbr, {})
    entry["file"] = f"{abbr.lower()}.jpg"
    # Recorded so the next run reproduces this crop without anyone having to
    # remember the command line. Edit these by hand to re-frame a state.
    entry["zoom"] = zoom
    entry["focus"] = focus
    entry.setdefault("credit", "")
    entry.setdefault("alt", "")
    manifest[abbr] = entry
    if not entry["credit"]:
        blank.append(abbr)

ordered = {k: manifest[k] for k in sorted(manifest)}
manifest_path.write_text(json.dumps(ordered, indent=1, ensure_ascii=False) + "\n")
print(f"\nmerged {len(processed)} entr{'y' if len(processed) == 1 else 'ies'} into {manifest_path.name}")

total = sum(f.stat().st_size for f in out_dir.glob("*.jpg"))
print(f"states/ now holds {len(list(out_dir.glob('*.jpg')))} images, {total/1024/1024:.2f}MB total")
if total > 1.6 * 1024 * 1024:
    print("WARNING: over the ~1.6MB budget for the whole set — lower DENSITY or QUALITY.")
if blank:
    print("\nCREDIT NEEDED (shipping blank otherwise):")
    for abbr in blank:
        print(f"  {abbr}: set \"credit\" and \"alt\" in {manifest_path.name}")
PY
