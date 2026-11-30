/* Smithsonian Astrophysical Observatory — "SAO Across America" interactive map
   Loads only on across-america.html. main_v4.js runs first and owns the header;
   this file owns everything inside .map-stage and shares no state with it.

   Data comes from two committed JSON files, no third-party request:
     assets/data/us_states.json  geometry  (assets/scripts/generate_us_geometry.mjs)
     assets/data/states.json     numbers   (assets/scripts/update_state_data.py)

   Syntax-check before pushing, exactly as for main_v4.js:
     node --check assets/js/map_v1.js
*/

(() => {
  "use strict";

  const stage = document.getElementById("map-stage");
  if (!stage) return;

  const canvas = document.getElementById("map-canvas");
  const card = document.getElementById("statcard");
  const live = document.getElementById("statcard-live");
  const hint = document.getElementById("map-hint");
  const closeBtn = card.querySelector(".statcard-close");

  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const coarsePointer = window.matchMedia("(hover: none)").matches;

  const VIEW_W = 960;
  const VIEW_H = 600;
  const SVG_NS = "http://www.w3.org/2000/svg";

  /* ---------- State photographs ----------
     Per-state image fills. Each state's photograph is pre-cropped to that
     state's own bounding box, so the silhouette shows a real slice of sky
     rather than a squashed one (the pattern's preserveAspectRatio="slice"
     covers any remaining mismatch).

     The manifest lives in assets/data/state_images.json, maintained by
     assets/scripts/add_state_images.sh. It is DATA, not code, deliberately:
     the hero and mosaic manifests live inside main_v4.js and their scripts
     have to rewrite JavaScript around hand-written credits to update them,
     which is exactly how add_hero_images.sh once destroyed credit text. A
     JSON file is merged key-by-key with no parsing of source, so that class
     of accident cannot happen here. Do not "unify" this back into the JS.

     An entry is {file, credit, alt}. A state with no entry renders in the
     flat navy resting colour, so the map works before a single photograph
     exists and keeps working if the manifest or an image fails to load. */

  const STATE_IMG_DIR = "assets/images/states/";
  let STATE_IMAGES = {};

  /* ---------- Facility banners ----------
     The handful of states where SAO itself is on the ground. These get a
     photograph of the place above everything else on the card, so "we are
     here" lands before any numbers do. Data in
     assets/data/state_facilities.json; see its _README for why the list is
     deliberately short. */

  const FACILITY_IMG_DIR = "assets/images/facilities/";
  let STATE_FACILITIES = {};

  /* ---------- Formatting ---------- */

  const numberFmt = new Intl.NumberFormat("en-US");

  const money = (value) => {
    if (value === null || value === undefined) return null;
    if (value >= 1e9) return `$${(value / 1e9).toFixed(1)}B`;
    if (value >= 1e6) return `$${(value / 1e6).toFixed(1)}M`;
    if (value >= 1e3) return `$${Math.round(value / 1e3)}K`;
    return `$${numberFmt.format(value)}`;
  };

  const moneyFull = (value) =>
    value === null || value === undefined ? null : `$${numberFmt.format(value)}`;

  /* ---------- Tiny DOM helper ----------
     Everything user-visible goes in as textContent. The numbers come from a
     shared Google Sheet that several people can edit; none of it should ever
     reach the page as markup. */

  const el = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  };

  const svgEl = (tag, attrs = {}) => {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    return node;
  };

  /* ---------- Icons ----------
     Stroke-built line icons, matching the .icon-chevron approach already used
     for the hero arrows and the accordion chevron: geometry, never a font
     glyph, so they stay centred and crisp at any size. */

  const ICONS = {
    money:
      '<circle cx="12" cy="12" r="9"/><path d="M12 6.8v10.4"/>' +
      '<path d="M14.7 9.6a2.6 2.6 0 0 0-2.6-1.5c-1.6 0-2.6.8-2.6 2s1 1.7 2.6 2.1 2.8.8 2.8 2.2-1.2 2.1-2.8 2.1a2.8 2.8 0 0 1-2.8-1.7"/>',
    // Four-point diffraction spike — the shape a point source makes in a
    // telescope, which is as close to a "science result" glyph as it gets.
    science:
      '<path d="M12 1.6c.5 4.6 1.6 7.2 3.4 8.6 1.3 1 3.6 1.5 7 1.8-3.4.3-5.7.8-7 1.8-1.8 1.4-2.9 4-3.4 8.6-.5-4.6-1.6-7.2-3.4-8.6-1.3-1-3.6-1.5-7-1.8 3.4-.3 5.7-.8 7-1.8 1.8-1.4 2.9-4 3.4-8.6Z"/>'
  };

  const icon = (name, extraClass) => {
    const node = svgEl("svg", { viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false" });
    node.setAttribute("class", `statblock-icon${extraClass ? " " + extraClass : ""}`);
    node.innerHTML = ICONS[name];
    return node;
  };

  /* ---------- Load ---------- */

  const failed = (message) => {
    canvas.textContent = "";
    canvas.append(el("p", "map-error", message));
  };

  Promise.all([
    fetch("assets/data/us_states.json").then((r) => r.json()),
    fetch("assets/data/states.json").then((r) => r.json()),
    // The photographs are decoration: a missing or broken manifest must not
    // take the map down with it, so this one resolves to {} instead of
    // rejecting the whole load.
    fetch("assets/data/state_images.json")
      .then((r) => (r.ok ? r.json() : {}))
      .catch(() => ({})),
    fetch("assets/data/state_facilities.json")
      .then((r) => (r.ok ? r.json() : {}))
      .catch(() => ({}))
  ])
    .then(([geometry, data, images, facilities]) => {
      STATE_IMAGES = images && typeof images === "object" ? images : {};
      STATE_FACILITIES = facilities && typeof facilities === "object" ? facilities : {};
      build(geometry, data.states || {});
    })
    .catch(() => {
      failed(
        "The map could not load its data. Please reload the page, or see the SAO Across America dataset."
      );
    });

  /* ---------- Build ---------- */

  function build(geometry, stats) {
    // Alphabetical by full state name: the order a keyboard user moves through
    // with Left/Right, and the order screen readers walk the group.
    const states = geometry
      .map((geo) => ({ ...geo, stats: stats[geo.abbr] || null }))
      .sort((a, b) => (a.stats?.name || a.name).localeCompare(b.stats?.name || b.name));

    const byAbbr = new Map(states.map((s) => [s.abbr, s]));

    const svg = svgEl("svg", {
      class: "usmap",
      viewBox: `0 0 ${VIEW_W} ${VIEW_H}`,
      role: "group",
      "aria-labelledby": "usmap-title usmap-desc"
    });
    svg.append(
      svgEl("title", { id: "usmap-title" }),
      svgEl("desc", { id: "usmap-desc" })
    );
    svg.querySelector("title").textContent = "The United States, with every state a button";
    svg.querySelector("desc").textContent =
      "Select a state to see its STARS rural-school reach, SAO in-state spending, " +
      "and a representative science result. Use the left and right arrow keys to " +
      "move through the states alphabetically, up and down to move north and south.";

    const defs = svgEl("defs");
    const gStates = svgEl("g", { class: "usmap-states" });
    const gChips = svgEl("g", { class: "usmap-chips" });
    const gLift = svgEl("g", { class: "usmap-lift" });
    svg.append(defs, gStates, gChips, gLift);

    // DC is 3.5 x 4.2 units here: too small to hover and far too small to hold
    // a photograph. It keeps its real sliver, and gets a chip in the Atlantic
    // on a leader line which acts as its button.
    const CHIP = { abbr: "DC", x: 902, y: 302, r: 12 };

    for (const state of states) {
      const name = state.stats?.name || state.name;
      const path = svgEl("path", {
        class: "usmap-state",
        id: `state-${state.abbr}`,
        d: state.d,
        role: "button",
        tabindex: "-1",
        "aria-label": name
      });
      path.dataset.abbr = state.abbr;
      state.node = path;
      gStates.append(path);
    }

    // Leader line + chip for DC, drawn above the states.
    const dc = byAbbr.get(CHIP.abbr);
    if (dc) {
      const [cx, cy] = dc.centroid;
      gChips.append(
        svgEl("path", {
          class: "usmap-leader",
          d: `M${cx + 2},${cy + 1} L${CHIP.x - CHIP.r - 2},${CHIP.y - 3}`
        })
      );
      const chip = svgEl("circle", {
        class: "usmap-state usmap-chip",
        id: "chip-DC",
        cx: CHIP.x,
        cy: CHIP.y,
        r: CHIP.r,
        role: "button",
        tabindex: "-1",
        "aria-label": "District of Columbia"
      });
      chip.dataset.abbr = "DC";
      dc.chip = chip;
      // The chip needs its OWN pattern box. Filling it from DC's real bbox —
      // a 3.5 x 4.2 unit sliver — tiles that fragment dozens of times across
      // the circle instead of showing one image.
      dc.chipBox = [CHIP.x - CHIP.r, CHIP.y - CHIP.r, CHIP.r * 2, CHIP.r * 2];
      // The chip, not the 4-unit sliver, is what the pointer and the lift use.
      dc.anchor = [CHIP.x, CHIP.y + CHIP.r];
      gChips.append(chip);
      const label = svgEl("text", {
        class: "usmap-chip-label",
        x: CHIP.x,
        y: CHIP.y + CHIP.r + 11
      });
      label.textContent = "DC";
      gChips.append(label);
    }

    canvas.append(svg);

    const first = states[0];
    if (first) first.node.setAttribute("tabindex", "0");
    let rovingAbbr = first ? first.abbr : null;

    /* ---------- Image fills ----------
       Deferred until the map is actually on screen, and only for states that
       have a photograph. Each image is decoded before its pattern is attached,
       so a state never flashes an empty fill mid-paint. */

    const attachImages = () => {
      for (const state of states) {
        const entry = STATE_IMAGES[state.abbr];
        if (!entry || state.imageAttached) continue;
        state.imageAttached = true;

        const src = STATE_IMG_DIR + entry.file;

        // One pattern per TARGET, not per state: a pattern tile is positioned
        // and sized in user space, so an element outside that box (the DC
        // chip, which sits out in the Atlantic) would tile the box across
        // itself rather than show the image once.
        const paint = (element, [bx, by, bw, bh], suffix) => {
          const id = `fill-${state.abbr}${suffix}`;
          const pattern = svgEl("pattern", {
            id,
            patternUnits: "userSpaceOnUse",
            x: bx,
            y: by,
            width: bw,
            height: bh
          });
          pattern.append(svgEl("image", {
            href: src,
            x: 0,
            y: 0,
            width: bw,
            height: bh,
            preserveAspectRatio: "xMidYMid slice"
          }));
          defs.append(pattern);
          // Inline style, not a fill attribute: the .usmap-state CSS rule sets
          // fill, and CSS always beats a presentation attribute.
          element.style.fill = `url(#${id})`;
        };

        const probe = new Image();
        probe.onload = () => {
          paint(state.node, state.bbox, "");
          if (state.chip && state.chipBox) paint(state.chip, state.chipBox, "-chip");
        };
        probe.src = src;
      }
    };

    if ("IntersectionObserver" in window) {
      const io = new IntersectionObserver(
        (entries) => {
          if (entries.some((e) => e.isIntersecting)) {
            attachImages();
            io.disconnect();
          }
        },
        { rootMargin: "200px" }
      );
      io.observe(stage);
    } else {
      attachImages();
    }

    /* ---------- Activation ---------- */

    let activeAbbr = null;
    let pinned = false;
    // How the current pin was made. A keyboard pin is released by the first
    // real mouse movement, so a visitor who tabs in and then reaches for the
    // mouse gets hover back; a click or touch pin is deliberate and stays
    // until it is dismissed.
    let pinnedBy = null;

    const liftFor = (state, keyboard) => {
      gLift.textContent = "";
      const source = state.chip || state.node;
      const clone = source.cloneNode(false);
      clone.removeAttribute("id");
      clone.removeAttribute("tabindex");
      clone.removeAttribute("role");
      clone.removeAttribute("aria-label");
      clone.setAttribute("class", `usmap-lift-shape${keyboard ? " is-kb" : ""}`);
      // The clone carries the same fill, so the photograph lifts with it.
      clone.style.fill = source.style.fill || "";
      gLift.append(clone);
      return clone;
    };

    // Closing is deferred so the pointer can travel from a state to the card
    // without the card vanishing en route. Anything that re-opens or settles
    // the card cancels the pending close.
    let closeTimer = null;
    const cancelClose = () => {
      window.clearTimeout(closeTimer);
      closeTimer = null;
    };

    // Where the pointer actually is, tracked because boundary events are not
    // enough here. The card is often tall enough to be laid out UNDER a
    // stationary cursor, and an element appearing beneath a cursor that has
    // not moved fires no pointerenter — while the map below it does fire
    // pointerleave. Trusting those events alone gave a flicker loop: card
    // opens, covers the cursor, map reports "left", card closes, cursor is
    // over the map again, card reopens.
    let pointer = { x: -1, y: -1 };
    document.addEventListener(
      "pointermove",
      (event) => {
        pointer = { x: event.clientX, y: event.clientY };
      },
      { passive: true }
    );

    const pointerOverCard = () => {
      if (card.hidden) return false;
      const r = card.getBoundingClientRect();
      return pointer.x >= r.left && pointer.x <= r.right
        && pointer.y >= r.top && pointer.y <= r.bottom;
    };

    const scheduleClose = () => {
      cancelClose();
      closeTimer = window.setTimeout(() => {
        if (!pointerOverCard()) deactivate();
      }, 180);
    };

    const activate = (abbr, { keyboard = false, pin = false } = {}) => {
      const state = byAbbr.get(abbr);
      if (!state) return;
      cancelClose();

      if (activeAbbr && activeAbbr !== abbr) {
        const previous = byAbbr.get(activeAbbr);
        previous?.node.classList.remove("is-active");
        previous?.chip?.classList.remove("is-active");
      }

      activeAbbr = abbr;
      pinned = pin || coarsePointer;
      pinnedBy = pinned ? (coarsePointer ? "touch" : keyboard ? "keyboard" : "click") : null;
      state.node.classList.add("is-active");
      state.chip?.classList.add("is-active");
      stage.dataset.mode = "active";

      liftFor(state, keyboard);
      renderCard(state);

      // Unhide BEFORE positioning: a hidden element measures 0x0, and the card
      // would be placed against a guessed size and land in the wrong corner.
      card.hidden = false;
      positionCard(state);

      // Force a style/layout flush so the transition has a starting point,
      // rather than waiting a frame: requestAnimationFrame does not fire in a
      // backgrounded or throttled tab, and the card would never open.
      void card.offsetWidth;
      card.classList.add("is-open");
      card.classList.toggle("is-pinned", pinned);

      live.textContent = `${state.stats?.name || state.name} selected.`;
    };

    const deactivate = ({ force = false } = {}) => {
      cancelClose();
      if (pinned && !force) return;
      if (activeAbbr) {
        const state = byAbbr.get(activeAbbr);
        state?.node.classList.remove("is-active");
        state?.chip?.classList.remove("is-active");
      }
      activeAbbr = null;
      pinned = false;
      pinnedBy = null;
      stage.dataset.mode = "idle";
      gLift.textContent = "";
      card.classList.remove("is-open", "is-pinned");
      // Keep it in the layout tree until the fade is done, then take it out of
      // the accessibility tree entirely.
      window.setTimeout(() => {
        if (!card.classList.contains("is-open")) card.hidden = true;
      }, reduceMotion ? 0 : 220);
    };

    /* ---------- Card ---------- */

    function statCell(value, label, { small = false, title = null } = {}) {
      const cell = el("div", "stat");
      const valueEl = el(
        "span",
        `stat-value${small ? " is-small" : ""}${value === null ? " is-empty" : ""}`,
        value === null ? "—" : value
      );
      if (title) valueEl.title = title;
      cell.append(valueEl, el("span", "stat-label", label));
      return cell;
    }

    function renderCard(state) {
      const s = state.stats;
      const name = s?.name || state.name;

      // --- Facility banner, above everything ---
      const facility = STATE_FACILITIES[state.abbr];
      const banner = card.querySelector(".statcard-facility");
      if (facility && facility.file) {
        const img = banner.querySelector("img");
        img.src = FACILITY_IMG_DIR + facility.file;
        // Not alt="": this photograph carries meaning the surrounding text
        // does not repeat, so it is described rather than hidden.
        img.alt = facility.alt || facility.name || "";
        banner.querySelector(".statcard-facility-kicker").textContent = facility.kicker || "";
        banner.querySelector(".statcard-facility-name").textContent = facility.name || "";
        banner.querySelector(".statcard-facility-text").textContent = facility.text || "";
        banner.hidden = false;
      } else {
        banner.hidden = true;
        banner.querySelector("img").removeAttribute("src");
      }

      card.querySelector(".statcard-name").textContent = name;

      const kicker = card.querySelector(".statcard-kicker");
      if (s?.proposals) {
        kicker.textContent = `${numberFmt.format(s.proposals)} Chandra proposal${s.proposals === 1 ? "" : "s"} from this state`;
        kicker.hidden = false;
      } else {
        kicker.textContent = "";
        kicker.hidden = true;
      }

      const body = card.querySelector(".statcard-body");
      body.textContent = "";

      // --- STARS ---
      const stars = el("section", "statblock");
      const starsHead = el("div", "statblock-head");
      const starsLogo = el("img", "statblock-logo");
      starsLogo.src = "assets/logos/STARS_Logo_Lockup_Horizontal_White.svg";
      starsLogo.alt = "Smithsonian STARS";
      starsLogo.width = 94;
      starsLogo.height = 30;
      starsHead.append(starsLogo);
      stars.append(starsHead);

      if (s && (s.ruralStudents || s.ruralSchools || s.starsCost)) {
        const grid = el("div", "statgrid");
        grid.append(
          statCell(
            s.ruralStudents === null ? null : numberFmt.format(s.ruralStudents),
            "students in rural schools"
          ),
          statCell(
            s.ruralSchools === null ? null : numberFmt.format(s.ruralSchools),
            "rural schools statewide"
          )
        );
        stars.append(grid);
        if (s.starsCost !== null) {
          const cost = el("div", "statgrid is-single");
          cost.style.marginTop = ".7rem";
          cost.append(
            statCell(money(s.starsCost), "to bring STARS to every one of them", {
              small: true,
              title: moneyFull(s.starsCost)
            })
          );
          stars.append(cost);
        }
      } else {
        const grid = el("div", "statgrid is-single");
        grid.append(statCell(null, "no STARS rural-school figures for this jurisdiction"));
        stars.append(grid);
      }
      body.append(stars);

      // --- In-state spend ---
      const spend = el("section", "statblock");
      const spendHead = el("div", "statblock-head");
      spendHead.append(icon("money"), el("span", "statblock-title", "In-state investment"));
      spend.append(spendHead);
      const spendGrid = el("div", "statgrid is-single");
      spendGrid.append(
        statCell(money(s?.spend10yr ?? null), "SAO spending in this state, FY2017–FY2026", {
          title: moneyFull(s?.spend10yr ?? null)
        })
      );
      spend.append(spendGrid);
      body.append(spend);

      // --- Science highlight ---
      const science = el("section", "statblock");
      const scienceHead = el("div", "statblock-head");
      scienceHead.append(
        icon("science", "is-science"),
        el("span", "statblock-title", "SAO-enabled science")
      );
      science.append(scienceHead);

      const highlight = s?.highlight;
      if (highlight) {
        // Sheet results are bare noun phrases, so the card puts the state's
        // own astronomers in front of them: "Astronomers in Arizona found
        // direct empirical proof of dark matter...". Drafted results are
        // already complete sentences naming their own team, and print as-is.
        const line = el("p", "statscience-text");
        if (highlight.verb && highlight.textAfterVerb) {
          const place = highlight.leadName || name;
          line.append(el("span", "statscience-lead", `Astronomers in ${place} ${highlight.verb} `));
          line.append(document.createTextNode(highlight.textAfterVerb));
        } else {
          line.textContent = highlight.text;
        }
        science.append(line);
        const bits = [];
        if (highlight.institution) bits.push(highlight.institution);
        if (highlight.facility) bits.push(highlight.facility);
        if (highlight.citation) bits.push(highlight.citation);
        if (bits.length) {
          const meta = el("p", "statscience-meta");
          if (highlight.institution) {
            meta.append(el("span", "statscience-inst", highlight.institution));
            if (bits.length > 1) meta.append(document.createTextNode(" · "));
          }
          meta.append(
            document.createTextNode(bits.slice(highlight.institution ? 1 : 0).join(" · "))
          );
          science.append(meta);
        }
        if (highlight.url) {
          const link = el("a", "statscience-link", highlight.urlLabel || "Read the paper");
          link.href = highlight.url;
          link.target = "_blank";
          link.rel = "noopener";
          const arrow = el("span", null, " \u2197");
          arrow.setAttribute("aria-hidden", "true");
          link.append(arrow, el("span", "visually-hidden", " (opens in a new tab)"));
          const wrap = el("p", "statscience-meta");
          wrap.append(link);
          science.append(wrap);
        }
        if (highlight.source === "draft") {
          science.append(el("span", "statscience-flag", "Pending review"));
        }
      } else {
        science.append(
          el(
            "p",
            "statscience-text",
            "A representative result from this state is still being compiled."
          )
        );
      }
      body.append(science);

      if (s?.partnerships) {
        const partner = el("section", "statblock");
        partner.append(el("p", "statscience-meta", s.partnerships));
        body.append(partner);
      }

      // Photograph credit. Empty when the state has no image yet; the CSS
      // hides the element in that case rather than leaving a stray rule.
      const image = STATE_IMAGES[state.abbr];
      const credits = [];
      // En dash, not a colon: "Image: Whipple Observatory: SAO" reads badly.
      if (facility?.credit) credits.push(`${facility.name} \u2014 ${facility.credit}`);
      if (image?.credit) credits.push(image.credit);
      card.querySelector(".statcard-credit").textContent = credits.length
        ? `Image: ${credits.join(" · ")}`
        : "";

      countUp(body);
    }

    /* Count-ups, same gesture as the rotating stats on the main page: the
       numerals tick into place, the suffixes ($, M, K, commas) are preserved
       by only animating the digits that are there. */
    function countUp(root) {
      if (reduceMotion) return;
      for (const node of root.querySelectorAll(".stat-value")) {
        const final = node.textContent;
        const match = final.match(/^(\D*)([\d,]+(?:\.\d+)?)(\D*)$/);
        if (!match) continue;
        const [, prefix, digits, suffix] = match;
        const target = parseFloat(digits.replace(/,/g, ""));
        if (!isFinite(target) || target <= 0) continue;
        const decimals = (digits.split(".")[1] || "").length;
        const grouped = digits.includes(",");
        const start = performance.now();
        const DURATION = 620;

        const tick = (now) => {
          const t = Math.min(1, (now - start) / DURATION);
          const eased = 1 - Math.pow(1 - t, 3);
          const value = target * eased;
          const shown = decimals
            ? value.toFixed(decimals)
            : grouped
              ? numberFmt.format(Math.round(value))
              : String(Math.round(value));
          node.textContent = `${prefix}${shown}${suffix}`;
          if (t < 1) requestAnimationFrame(tick);
          else node.textContent = final;
        };
        node.textContent = `${prefix}${decimals ? (0).toFixed(decimals) : "0"}${suffix}`;
        requestAnimationFrame(tick);
        // requestAnimationFrame stops in a backgrounded tab. Without this
        // backstop a visitor who switches away mid-count and comes back finds
        // the card reading 0. The real value is never more than a beat late.
        window.setTimeout(() => {
          node.textContent = final;
        }, DURATION + 300);
      }
    }

    /* ---------- Card placement ----------
       The viewBox maps linearly onto the rendered <svg>, so user units convert
       to stage pixels with a single ratio — no getScreenCTM needed, and it
       stays correct through any responsive resize. */

    function positionCard(state) {
      if (window.matchMedia("(max-width: 760px)").matches) {
        card.dataset.arrow = "none";
        card.style.left = "";
        card.style.top = "";
        return;
      }

      const svgRect = svg.getBoundingClientRect();
      const stageRect = stage.getBoundingClientRect();
      const scale = svgRect.width / VIEW_W;
      const offsetX = svgRect.left - stageRect.left;
      const offsetY = svgRect.top - stageRect.top;

      const [bx, by, bw, bh] = state.bbox;
      const anchorX = state.anchor ? state.anchor[0] : bx + bw / 2;
      const anchorTop = state.anchor ? state.anchor[1] : by;
      const anchorBottom = state.anchor ? state.anchor[1] : by + bh;

      const px = offsetX + anchorX * scale;
      const pyBottom = offsetY + anchorBottom * scale;
      const pyTop = offsetY + anchorTop * scale;

      // offsetWidth/Height, not getBoundingClientRect: the card carries a
      // scale() transform while closed, and the rect would report the
      // shrunken painted box rather than its real layout size.
      const cardW = card.offsetWidth || 330;
      const cardH = card.offsetHeight || 320;
      const GAP = 14;

      // Below the state if it fits inside the stage, otherwise above.
      let top = pyBottom + GAP;
      if (top + cardH > stageRect.height && pyTop - GAP - cardH > 0) {
        top = pyTop - GAP - cardH;
      }
      top = Math.max(0, Math.min(top, Math.max(0, stageRect.height - cardH)));

      // Then clamp against the VIEWPORT, not just the stage. The stage is
      // taller than the window on most screens, so a card placed legally
      // inside the stage can still hang off the bottom of the display.
      // Coordinates here are stage-relative, hence the stageRect.top term.
      const margin = 8;
      const minTop = margin - stageRect.top;
      const maxTop = window.innerHeight - margin - cardH - stageRect.top;
      top = maxTop < minTop ? minTop : Math.max(minTop, Math.min(top, maxTop));

      let left = px - cardW / 2;
      left = Math.max(4, Math.min(left, stageRect.width - cardW - 4));

      // The arrow only earns its place if the card actually ended up adjacent
      // to the state. After a viewport clamp it often has not, and an arrow
      // pointing at open ocean is worse than no arrow.
      let arrow = "none";
      if (Math.abs(top - (pyBottom + GAP)) < 2) arrow = "above";
      else if (Math.abs(top + cardH - (pyTop - GAP)) < 2) arrow = "below";

      card.style.left = `${Math.round(left)}px`;
      card.style.top = `${Math.round(top)}px`;
      card.dataset.arrow = arrow;
      card.style.setProperty(
        "--arrow-x",
        `${Math.round(Math.max(16, Math.min(px - left, cardW - 16)))}px`
      );
    }

    /* ---------- Pointer ---------- */

    // pointerover fires whenever a different element ends up under the cursor,
    // including when the page SCROLLS beneath a mouse that never moved. A
    // keyboard user arrowing through states scrolls them into view, so without
    // this guard a stationary mouse silently steals the selection back to
    // whatever state slid under it. Only a real pointermove re-arms hover.
    let keyboardMode = false;
    svg.addEventListener("pointermove", () => {
      keyboardMode = false;
      if (pinnedBy === "keyboard") {
        pinned = false;
        pinnedBy = null;
        card.classList.remove("is-pinned");
      }
    });

    svg.addEventListener("pointerover", (event) => {
      if (coarsePointer || pinned || keyboardMode) return;
      const abbr = event.target.dataset?.abbr;
      if (abbr && abbr !== activeAbbr) activate(abbr);
    });

    svg.addEventListener("pointerleave", () => {
      if (!coarsePointer) scheduleClose();
    });

    // The card is interactive while open, so hovering it keeps it alive and
    // leaving it closes it. Without this the card shuts the moment the pointer
    // crosses from the map onto it, and its links are unreachable by mouse.
    card.addEventListener("pointerenter", cancelClose);
    card.addEventListener("pointerleave", () => {
      if (!coarsePointer) scheduleClose();
    });

    // Interacting with the card at all is a clear signal to keep it; pin it so
    // it survives the pointer wandering back over the map.
    card.addEventListener("pointerdown", () => {
      if (activeAbbr && !pinned) {
        pinned = true;
        pinnedBy = "click";
        card.classList.add("is-pinned");
      }
      cancelClose();
    });

    svg.addEventListener("click", (event) => {
      const abbr = event.target.dataset?.abbr;
      if (!abbr) return;
      if (abbr === activeAbbr && pinned) {
        deactivate({ force: true });
        return;
      }
      activate(abbr, { pin: true });
      setRoving(abbr);
      (byAbbr.get(abbr).chip || byAbbr.get(abbr).node).focus({ preventScroll: true });
    });

    /* ---------- Keyboard ----------
       Roving tabindex: the map is one tab stop, not fifty-one. Left/Right walk
       alphabetically (always predictable); Up/Down jump to the nearest state
       north or south, which is what a map invites you to try. */

    function setRoving(abbr) {
      for (const state of states) {
        const target = state.chip || state.node;
        target.setAttribute("tabindex", state.abbr === abbr ? "0" : "-1");
      }
      rovingAbbr = abbr;
    }

    function nearestInDirection(from, dy) {
      const [fx, fy] = from.anchor || from.centroid;
      let best = null;
      let bestScore = Infinity;
      for (const state of states) {
        if (state === from) continue;
        const [sx, sy] = state.anchor || state.centroid;
        const deltaY = (sy - fy) * dy;
        if (deltaY <= 4) continue; // must actually be in that direction
        // Prefer close in the travel direction, penalise sideways drift.
        const score = deltaY + Math.abs(sx - fx) * 1.6;
        if (score < bestScore) {
          bestScore = score;
          best = state;
        }
      }
      return best;
    }

    const move = (target) => {
      if (!target) return;
      keyboardMode = true;
      setRoving(target.abbr);
      (target.chip || target.node).focus({ preventScroll: true });
      activate(target.abbr, { keyboard: true, pin: true });
    };

    svg.addEventListener("keydown", (event) => {
      const abbr = event.target.dataset?.abbr;
      if (!abbr) return;
      keyboardMode = true;
      const current = byAbbr.get(abbr);
      const index = states.indexOf(current);
      let target = null;

      switch (event.key) {
        case "ArrowRight":
          target = states[(index + 1) % states.length];
          break;
        case "ArrowLeft":
          target = states[(index - 1 + states.length) % states.length];
          break;
        case "ArrowUp":
          target = nearestInDirection(current, -1);
          break;
        case "ArrowDown":
          target = nearestInDirection(current, 1);
          break;
        case "Home":
          target = states[0];
          break;
        case "End":
          target = states[states.length - 1];
          break;
        case "Enter":
        case " ":
          event.preventDefault();
          activate(abbr, { keyboard: true, pin: true });
          return;
        case "Escape":
          if (activeAbbr) {
            event.preventDefault();
            deactivate({ force: true });
          }
          return;
        default:
          return;
      }

      event.preventDefault();
      move(target);
    });

    // Focus reached by Tab (rather than by our own arrow handling) should open
    // the card too, and keep it open — a keyboard user cannot "hover away".
    svg.addEventListener("focusin", (event) => {
      const abbr = event.target.dataset?.abbr;
      if (!abbr) return;
      // Tabbing in from outside the map is a keyboard entry we never see a
      // keydown for, since that Tab landed on the previously focused element.
      keyboardMode = true;
      if (abbr !== activeAbbr) activate(abbr, { keyboard: true, pin: true });
    });

    /* ---------- Dismissal ---------- */

    closeBtn.addEventListener("click", () => {
      const previous = activeAbbr;
      deactivate({ force: true });
      if (previous) {
        const state = byAbbr.get(previous);
        (state.chip || state.node).focus({ preventScroll: true });
      }
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && activeAbbr) deactivate({ force: true });
    });

    document.addEventListener("pointerdown", (event) => {
      if (!pinned) return;
      if (stage.contains(event.target)) return;
      deactivate({ force: true });
    });

    window.addEventListener(
      "resize",
      () => {
        if (activeAbbr) positionCard(byAbbr.get(activeAbbr));
      },
      { passive: true }
    );

    /* ---------- Mobile picker ---------- */

    const picker = document.getElementById("state-picker");
    if (picker) {
      for (const state of states) {
        const option = document.createElement("option");
        option.value = state.abbr;
        option.textContent = state.stats?.name || state.name;
        picker.append(option);
      }
      picker.addEventListener("change", () => {
        if (!picker.value) return;
        activate(picker.value, { pin: true });
        setRoving(picker.value);
      });
    }

    if (coarsePointer && hint) hint.textContent = "Tap a state to see its numbers";
    stage.dataset.ready = "true";
  }
})();
