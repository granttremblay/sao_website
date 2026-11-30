#!/usr/bin/env python3
"""Regenerate assets/data/states.json from the "SAO Across America" Google Sheet.

The sheet is the source of truth for every number on across-america.html. This
script pulls its CSV export, parses the columns the map uses, merges in the
hand-written draft highlights, and writes the JSON the page fetches.

    python3 assets/scripts/update_state_data.py

Run it whenever the sheet changes, then commit assets/data/states.json. The
site has no build step and makes no third-party requests at page load: the
committed JSON is what ships.

GUARD (the same one update_news.py has, for the same reason): if fewer than
MIN_STATES rows parse, the script exits nonzero WITHOUT writing anything. A
failed or reshaped fetch can therefore never blank the map -- the previous
good JSON stays in place. Preserve that behaviour.

Sheet columns consumed (by header text, not position, so inserting a column
upstream does not silently shift the data):
    State / Abbr. / Number of Chandra Proposals From State
    Major SAO-enabled Science Result(s) from Astronomers in State
    Strategic Partnerships
    STARS Statewide Cost Estimate
    10 Year SAO In-State Spend (FY2017-FY2026)
    STARS: Total Rural Schools / STARS: Students in Rural Schools
"""

import csv
import io
import json
import pathlib
import re
import sys
import urllib.request

SHEET_ID = "19f9mVGWSwOeioqzDk8feY4_Iwuv6PslawKFq3P4e0Ig"
SHEET_GID = "0"
CSV_URL = (
    f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={SHEET_GID}"
)

ROOT = pathlib.Path(__file__).resolve().parents[2]
GEOMETRY = ROOT / "assets" / "data" / "us_states.json"
DRAFTS = ROOT / "assets" / "data" / "state_highlights_draft.json"
OUT = ROOT / "assets" / "data" / "states.json"

# 50 states + DC. Puerto Rico is in the sheet but not on an Albers USA map.
MIN_STATES = 51

# Values the sheet uses for "we have nothing here", all meaning None.
BLANKS = {"", "-", "--", "n/a", "none", "none found", "tbd"}

COLUMNS = {
    "name": "State",
    "abbr": "Abbr.",
    "proposals": "Number of Chandra Proposals From State",
    "highlight": "Major SAO-enabled Science Result(s) from Astronomers in State",
    "partnerships": "Strategic Partnerships",
    "starsCost": "STARS Statewide Cost Estimate",
    "spend10yr": "10 Year SAO In-State Spend",  # prefix match: the header carries a year range
    "ruralSchools": "STARS: Total Rural Schools",
    "ruralStudents": "STARS: Students in Rural Schools",
}


def fetch_csv(url=CSV_URL):
    req = urllib.request.Request(url, headers={"User-Agent": "sao-website-state-data/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        if resp.status != 200:
            raise RuntimeError(f"sheet fetch returned HTTP {resp.status}")
        return resp.read().decode("utf-8")


def resolve_headers(fieldnames):
    """Map our keys onto the sheet's actual header strings."""
    resolved = {}
    for key, wanted in COLUMNS.items():
        match = next((f for f in fieldnames if f and f.strip().startswith(wanted)), None)
        if match is None:
            raise RuntimeError(f"sheet is missing a column starting with {wanted!r}")
        resolved[key] = match
    return resolved


def clean(value):
    value = (value or "").strip()
    return None if value.lower() in BLANKS else value


def as_number(value):
    """'$9,705,000' -> 9705000, '40,006' -> 40006, '-' -> None."""
    value = clean(value)
    if value is None:
        return None
    digits = re.sub(r"[^0-9.]", "", value)
    if not digits or digits == ".":
        return None
    number = float(digits)
    return int(number) if number.is_integer() else number


def parse_highlight(value):
    """Split the sheet's one-line result into its display parts.

    'Clowe et al. (2006, ApJL 648, L109) - Univ. of Arizona: Direct empirical
    proof of dark matter in the Bullet Cluster (Chandra)' becomes
    {citation, institution, text, facility}. Anything that does not match the
    pattern degrades to a bare {text}, which the card renders perfectly well.
    """
    value = clean(value)
    if value is None:
        return None

    out = {}
    body = value
    # The sheet uses an em dash between citation and result.
    parts = re.split(r"\s+[—–-]\s+", value, maxsplit=1)
    if len(parts) == 2 and re.search(r"\(\d{4}", parts[0]):
        out["citation"] = parts[0].strip()
        body = parts[1].strip()

    institution, sep, rest = body.partition(": ")
    if sep and len(institution) < 70:
        out["institution"] = institution.strip()
        body = rest.strip()

    facility = re.search(r"\(([^()]+)\)\s*$", body)
    if facility and len(facility.group(1)) < 40 and not re.search(r"\d{4}", facility.group(1)):
        out["facility"] = facility.group(1).strip()
        body = body[: facility.start()].strip()

    out["text"] = body.rstrip(".") + "." if body else value
    out["source"] = "sheet"
    return out


def load_drafts():
    if not DRAFTS.exists():
        return {}
    drafts = {
        abbr: entry
        for abbr, entry in json.loads(DRAFTS.read_text()).items()
        if not abbr.startswith("_") and isinstance(entry, dict)
    }
    for entry in drafts.values():
        entry.pop("note", None)  # provenance for review; does not ship
        entry["source"] = "draft"
    return drafts


def main():
    try:
        text = fetch_csv()
    except Exception as exc:  # noqa: BLE001 - any failure must not write
        sys.exit(f"ERROR: could not fetch the sheet ({exc}). states.json left unchanged.")

    reader = csv.DictReader(io.StringIO(text))
    try:
        headers = resolve_headers(reader.fieldnames or [])
    except RuntimeError as exc:
        sys.exit(f"ERROR: {exc}. states.json left unchanged.")

    # Only states the map can actually draw.
    drawable = {s["abbr"] for s in json.loads(GEOMETRY.read_text())}
    drafts = load_drafts()

    states = {}
    skipped = []
    for row in reader:
        abbr = (row.get(headers["abbr"]) or "").strip().upper()
        if not abbr:
            continue
        if abbr not in drawable:
            skipped.append(abbr)
            continue

        highlight = parse_highlight(row.get(headers["highlight"]))
        if highlight is None and abbr in drafts:
            highlight = drafts[abbr]

        states[abbr] = {
            "abbr": abbr,
            "name": (row.get(headers["name"]) or "").strip(),
            "proposals": as_number(row.get(headers["proposals"])),
            "starsCost": as_number(row.get(headers["starsCost"])),
            "spend10yr": as_number(row.get(headers["spend10yr"])),
            "ruralSchools": as_number(row.get(headers["ruralSchools"])),
            "ruralStudents": as_number(row.get(headers["ruralStudents"])),
            "partnerships": clean(row.get(headers["partnerships"])),
            "highlight": highlight,
        }

    if len(states) < MIN_STATES:
        sys.exit(
            f"ERROR: parsed only {len(states)} states (expected at least {MIN_STATES}). "
            "The sheet may have moved, lost its link sharing, or changed shape. "
            "states.json left unchanged."
        )

    missing = sorted(drawable - set(states))
    if missing:
        sys.exit(
            f"ERROR: the sheet has no row for {', '.join(missing)}, but the map draws "
            "those states. states.json left unchanged."
        )

    payload = {
        "source": f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/edit",
        "states": dict(sorted(states.items())),
    }
    OUT.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n")

    drafted = sorted(a for a, s in states.items() if (s["highlight"] or {}).get("source") == "draft")
    none_at_all = sorted(a for a, s in states.items() if not s["highlight"])
    print(f"wrote {OUT.relative_to(ROOT)} with {len(states)} states")
    if skipped:
        print(f"  not on the map, skipped: {', '.join(sorted(set(skipped)))}")
    if drafted:
        print(f"  highlight from draft file ({len(drafted)}): {', '.join(drafted)}")
    if none_at_all:
        print(f"  no highlight, card falls back to STARS ({len(none_at_all)}): {', '.join(none_at_all)}")


if __name__ == "__main__":
    main()
