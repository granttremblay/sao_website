// Regenerates assets/data/us_states.json — the Albers USA state outlines the
// "SAO Across America" map (across-america.html) draws.
//
// This is a ONE-TIME/RARELY-RUN generator, not part of any build. The site has
// no build step: the committed JSON is what ships, and nothing on the page
// depends on node or d3. You only need to run this if you want different
// geometry (a new simplification level, a different projection or canvas size).
//
//   cd /tmp && mkdir geo && cd geo && npm init -y
//   npm install d3-geo topojson-client topojson-simplify us-atlas
//   node /path/to/assets/scripts/generate_us_geometry.mjs 0.3 > /dev/null
//   cp geometry.json /path/to/assets/data/us_states.json
//
// The argument is the fraction of vertices to retain. 0.3 is what shipped:
// ~54KB of path data with Cape Cod, Long Island, the Delmarva peninsula and
// Michigan's Upper Peninsula still legible. Simplification happens in TOPOLOGY
// space (presimplify/simplify on the topology, not on extracted features) so
// that a border shared by two states keeps the exact same vertices on both
// sides. Simplify the features separately and you get hairline gaps and
// overlaps along every state line.
//
// Puerto Rico is absent by construction: geoAlbersUsa() has no projection for
// it and returns null, so it never reaches the output. DC survives, but at
// 3.5 x 4.2 units it is far too small to hover or fill with an image, which is
// why the map draws it an offset chip (see map_v1.js).

import fs from 'node:fs';
import {createRequire} from 'node:module';
import {geoAlbersUsa, geoPath} from 'd3-geo';
import {feature} from 'topojson-client';
import {presimplify, simplify, quantile} from 'topojson-simplify';

const require = createRequire(import.meta.url);
const topo = require('us-atlas/states-10m.json');

const FIPS = {'01':'AL','02':'AK','04':'AZ','05':'AR','06':'CA','08':'CO','09':'CT','10':'DE','11':'DC','12':'FL','13':'GA','15':'HI','16':'ID','17':'IL','18':'IN','19':'IA','20':'KS','21':'KY','22':'LA','23':'ME','24':'MD','25':'MA','26':'MI','27':'MN','28':'MS','29':'MO','30':'MT','31':'NE','32':'NV','33':'NH','34':'NJ','35':'NM','36':'NY','37':'NC','38':'ND','39':'OH','40':'OK','41':'OR','42':'PA','44':'RI','45':'SC','46':'SD','47':'TN','48':'TX','49':'UT','50':'VT','51':'VA','53':'WA','54':'WV','55':'WI','56':'WY'};

// Simplify in topology space so shared borders stay shared (no gaps/overlaps).
const RETAIN = Number(process.argv[2] || 0.12);
let t = presimplify(topo);
t = simplify(t, quantile(t, RETAIN));

const fc = feature(t, t.objects.states);
const feats = fc.features.filter(f => FIPS[f.id]);

const W = 960, H = 600;
const projection = geoAlbersUsa().fitExtent([[6, 6], [W - 6, H - 6]], {type: 'FeatureCollection', features: feats});
const path = geoPath(projection);

const r = n => Math.round(n * 10) / 10;
const out = [];
for (const f of feats) {
  const d = path(f);
  if (!d) { console.error('NO PATH', f.id); continue; }
  const [[x0, y0], [x1, y1]] = path.bounds(f);
  const c = path.centroid(f);
  out.push({
    abbr: FIPS[f.id],
    name: f.properties.name,
    d: d.replace(/([\d.]+),([\d.]+)/g, (m, a, b) => `${r(+a)},${r(+b)}`),
    bbox: [r(x0), r(y0), r(x1 - x0), r(y1 - y0)],
    centroid: [r(c[0]), r(c[1])]
  });
}
out.sort((a, b) => a.abbr.localeCompare(b.abbr));
fs.writeFileSync(new URL('./geometry.json', import.meta.url), JSON.stringify(out));
const bytes = out.reduce((s, o) => s + o.d.length, 0);
console.log(`retain=${RETAIN} states=${out.length} pathBytes=${(bytes/1024).toFixed(1)}KB`);
console.log('missing:', Object.values(FIPS).filter(a => !out.find(o => o.abbr === a)).join(',') || 'none');
