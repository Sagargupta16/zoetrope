'use strict';
// Kit atlas: a full-frame globe with one continuous camera flight, for films whose picture is a map.
// Use it as a shot's media: {"kind": "none", "graphic": "atlas", ...}. Every time is a cue or absolute seconds
// (build.py resolves it) and every value is a pure function of film time, so one map can run through several shots.
//   moves  [{at, lon, lat, zoom, d, ease}]  the camera: the first entry stands from the start, each later one
//          is a flight of d seconds (1.6). zoom 1 shows the whole globe 960 px wide. follow: N flies with the
//          head of arcs[N]; lead (degrees) looks ahead of it. along: N glides over arcs[N] from km to toKm until
//          t1: seen from above itself a great circle is a straight line on the frame. drift (degrees a second) turns the globe slowly.
//   arcs   [{from: [lon, lat], to: [lon, lat], t0, t1, out, long, tone, boat, plane, bird, dashed, km}]  a great circle drawn
//          from t0 to t1; long: true takes the long way round; km: true writes the distance at its head.
//          pace: [{at, km}] says where the head is at given moments, so it passes each place on its word.
//          rest: a time after which it stays as a thin, faded line without its head and distance
//          fine: true draws no glow: use it with a small width where the route passes close to a coast, or the
//          line covers land it does not touch. size scales the boat or the bird.
//          via: [[lon, lat], ...] bends the route through those points, for a track that is no great circle
//          (strong: true keeps the line itself bright).
//   marks  [{at, out, lon, lat, text, side, tone, size}]  a pin and its label (side: right, left, up, down);
//          icon: castle, church, arch, train, book, car, pod or pyramid stands a small drawing on the pin;
//          a second line goes after \n, and a line between two stars is lit
//          plain: true writes the name of a place on the map itself, with no pin and no box
//   lines  [{at, out, d, lon, lat0, lat1, tone}]  a meridian drawn from lat0 to lat1
//   tints  [{at, out, poly: [[lon, lat], ...], tone}]  colours the land inside a rough outline
//   flat   {at, out, arc, y}  a flat map in a panel with the same route on it
//   blur (0.5) the shutter of the motion blur on fast flights, as a part of a frame; false leaves it out
//   cy (860) the globe's centre on the frame; dim (0 to 1) darkens the map under an end card
//   and leaves out the heads and distances.
// tone is accent, white, red, blue or green. Coastlines: atlas_land.json (Natural Earth, public domain).
(() => {
  const { W, H, h, lerp, remap, clamp, ease, hash } = Stage;
  const { graphic, pop } = Kit;
  const RAD = Math.PI / 180, KM = 6371.0088;
  const TONES = { white: '#ffffff', red: '#ff5a4d', blue: '#5cc8ff', green: '#5be38a' };
  const vec = (lon, lat) => [Math.cos(lat * RAD) * Math.cos(lon * RAD), Math.cos(lat * RAD) * Math.sin(lon * RAD), Math.sin(lat * RAD)];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const unit = a => { const n = Math.hypot(...a) || 1; return a.map(x => x / n); };
  const lonlat = v => [Math.atan2(v[1], v[0]) / RAD, Math.asin(clamp(v[2], -1, 1)) / RAD];

  // ---- the coastlines, read once and shared by every shot
  let land = null, wait = null;
  const read = () => {
    if (!wait) {
      wait = fetch('/studio/atlas_land.json').then(r => r.json()).then(data => {
        land = data.rings.map(flat => {
          const n = flat.length / 2, p = new Float32Array(n * 3), deg = new Float32Array(n * 2), seam = new Uint8Array(n);
          let lon = 0, lat = 0, south = 0;
          for (let i = 0; i < n; i++) {
            lon += flat[i * 2]; lat += flat[i * 2 + 1];
            const v = vec(lon / 100, lat / 100);
            p.set(v, i * 3);
            deg[i * 2] = lon / 100; deg[i * 2 + 1] = lat / 100;
            // the cut of the flat map at 180 degrees and along the pole is no coast: it is filled, never stroked
            seam[i] = Math.abs(lon) >= 17999 || lat <= -8999 ? 1 : 0;
            south += lat / 100 / n;
          }
          return { n, p, deg, seam, ice: south < -62 || (south > 66 && deg[0] > -74 && deg[0] < -11 && n > 300) };
        });
      });
    }
    Stage.state.loads.push(wait);
  };
  const holds = (ring, lon, lat) => {
    let odd = false;
    const d = ring.deg;
    for (let i = 0, j = ring.n - 1; i < ring.n; j = i++) {
      const y1 = d[i * 2 + 1], y2 = d[j * 2 + 1];
      if ((y1 > lat) !== (y2 > lat) && lon < ((d[j * 2] - d[i * 2]) * (lat - y1)) / (y2 - y1) + d[i * 2]) odd = !odd;
    }
    return odd;
  };

  // ---- great circles
  // via: the route as one smooth curve through the given points (a tracked animal, a ship's track), not a great circle
  const curve = spec => {
    const p = [spec.from, ...spec.via, spec.to].map(x => vec(...x)), pts = [], run = [0];
    for (let i = 0; i < p.length - 1; i++) {
      const [a, b, c, d] = [p[Math.max(0, i - 1)], p[i], p[i + 1], p[Math.min(p.length - 1, i + 2)]];
      for (let k = i ? 1 : 0; k <= 32; k++) {
        const u = k / 32;
        pts.push(unit(b.map((_, j) => 0.5 * (2 * b[j] + (c[j] - a[j]) * u + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * u * u + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * u * u * u))));
      }
    }
    for (let i = 1; i < pts.length; i++) run.push(run[i - 1] + Math.acos(clamp(dot(pts[i - 1], pts[i]), -1, 1)));
    return {
      length: run[run.length - 1],
      at: s => {
        let i = 1;
        while (i < run.length - 1 && run[i] < s) i++;
        const u = clamp((s - run[i - 1]) / (run[i] - run[i - 1] || 1));
        return unit(pts[i - 1].map((x, j) => lerp(x, pts[i][j], u)));
      },
    };
  };
  const circle = spec => {
    if (spec.via) return curve(spec);
    const a = vec(...spec.from), b = vec(...spec.to);
    const short = Math.acos(clamp(dot(a, b), -1, 1));
    const axis = unit(cross(a, b)).map(x => (spec.long ? -x : x));
    const side = cross(axis, a), length = spec.long ? 2 * Math.PI - short : short;
    return { length, at: s => { const c = Math.cos(s), k = Math.sin(s); return a.map((x, i) => x * c + side[i] * k); } };
  };

  // ---- small generic drawings that stand on a pin: [colour, outline, dark details], on a 100 by 100 field
  const box = (x, y, w, d) => 'M' + x + ' ' + y + 'h' + w + 'v' + d + 'h' + -w + 'Z';
  const disc = (x, y, r) => 'M' + (x - r) + ' ' + y + 'a' + r + ' ' + r + ' 0 1 0 ' + 2 * r + ' 0a' + r + ' ' + r + ' 0 1 0 ' + -2 * r + ' 0Z';
  const ICONS = {
    castle: ['#ffffff', [8, 16, 24, 70, 78, 86].map(x => box(x, 32, 6, 10)).join('') + [36, 47, 58].map(x => box(x, 14, 6, 10)).join('') + box(8, 40, 22, 54) + box(70, 40, 22, 54) + box(28, 56, 44, 38) + box(36, 22, 28, 72), 'M43 94V80a7 7 0 0 1 14 0V94Z' + box(47, 36, 6, 14) + box(16, 54, 5, 12) + box(79, 54, 5, 12)],
    church: ['#ffffff', box(12, 26, 20, 68) + box(68, 26, 20, 68) + 'M12 28L22 8L32 28ZM68 28L78 8L88 28ZM28 94V54L50 34L72 54V94Z', disc(50, 60, 7) + 'M44 94V82a6 6 0 0 1 12 0V94Z' + box(19, 40, 6, 16) + box(75, 40, 6, 16)],
    arch: ['#ffffff', 'M16 94V50C16 28 36 14 50 6C64 14 84 28 84 50V94Z', 'M27 94V54C27 44 34 36 44 30V94ZM56 94V30C66 36 73 44 73 54V94Z'],
    train: ['#ffffff', box(12, 44, 50, 26) + box(58, 26, 28, 44) + box(54, 20, 36, 8) + box(18, 24, 12, 22) + box(38, 36, 10, 10) + box(6, 68, 84, 8) + disc(24, 82, 10) + disc(48, 82, 10) + disc(74, 82, 10), box(65, 34, 14, 14) + disc(24, 82, 4) + disc(48, 82, 4) + disc(74, 82, 4)],
    book: ['#ffffff', 'M50 26C38 16 22 16 6 20V80C22 76 38 76 50 86C62 76 78 76 94 80V20C78 16 62 16 50 26Z', box(48, 28, 4, 54) + box(16, 36, 22, 4) + box(16, 48, 22, 4) + box(62, 36, 22, 4) + box(62, 48, 22, 4)],
    car: ['#ffffff', 'M6 70V52L24 48L36 28H72L84 48L94 52V70Z' + disc(28, 72, 13) + disc(74, 72, 13), 'M33 47L41 34H52V47ZM57 47V34H69L77 47Z' + disc(28, 72, 6) + disc(74, 72, 6)],
    pod: ['#e8902f', 'M50 4C78 22 82 62 50 96C18 62 22 22 50 4Z', 'M50 10C46 36 46 64 50 90C54 64 54 36 50 10ZM36 24C28 44 30 62 40 78C36 60 34 42 36 24ZM64 24C72 44 70 62 60 78C64 60 66 42 64 24Z'],
    pyramid: ['#f2cf7a', 'M50 14L96 88H4Z', 'M50 14L64 88H96Z'],
  };

  graphic('atlas', (wrap, spec, ctx) => {
    read();
    const canvas = h('canvas', { width: W, height: H, style: { position: 'absolute', left: '0', top: '0' } });
    wrap.appendChild(canvas);
    const g = canvas.getContext('2d');
    const accent = () => getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#ffd60a';
    const tone = name => TONES[name] || accent();
    const cy = spec.cy === undefined ? 860 : spec.cy;
    const arcs = (spec.arcs || []).map(a => Object.assign({}, a, { path: circle(a) }));
    const grown = (a, t) => {
      if (!a.pace) return a.path.length * (a.ease === 'inout' ? ease.inOutCubic : ease.linear)(remap(t, a.t0, a.t1));
      // through the given points on a smooth, never backward curve (a monotone cubic), so the head has no jerks
      const p = [{ at: a.t0, km: 0 }, ...a.pace, { at: a.t1, km: a.path.length * KM }], n = p.length;
      if (t <= p[0].at) return 0;
      if (t >= p[n - 1].at) return a.path.length;
      const slope = i => (p[i + 1].km - p[i].km) / (p[i + 1].at - p[i].at);
      const rate = i => (i === 0 ? slope(0) : i === n - 1 ? 0 : (2 * slope(i - 1) * slope(i)) / (slope(i - 1) + slope(i)));
      let i = 0;
      while (t > p[i + 1].at) i++;
      const d = p[i + 1].at - p[i].at, u = (t - p[i].at) / d, v = 1 - u;
      return (p[i].km * (1 + 2 * u) * v * v + rate(i) * d * u * v * v + p[i + 1].km * u * u * (3 - 2 * u) - rate(i + 1) * d * u * u * v) / KM;
    };

    // ---- the camera
    const moves = spec.moves && spec.moves.length ? spec.moves : [{ lon: 0, lat: 20, zoom: 1 }];
    const goal = (m, t) => {
      if (m.follow !== undefined) {
        const a = arcs[m.follow];
        return { v: a.path.at(clamp(grown(a, t) + (m.lead || 0) * RAD, 0, a.path.length)), z: m.zoom || 1 };
      }
      if (m.along !== undefined) return { v: arcs[m.along].path.at(lerp(m.km, m.toKm === undefined ? m.km : m.toKm, ease.linear(remap(t, m.at, m.t1 === undefined ? m.at + 1 : m.t1))) / KM), z: m.zoom || 1 };
      return { v: vec(m.lon + (m.drift || 0) * (t - (m.at === undefined ? ctx.at : m.at)), m.lat), z: m.zoom || 1 };
    };
    const camera = t => {
      let now = goal(moves[0], t);
      for (let i = 1; i < moves.length; i++) {
        const m = moves[i];
        if (t <= m.at) break;
        const next = goal(m, t), p = ease[m.ease || 'inOutCubic'](remap(t, m.at, m.at + (m.d || 1.6)));
        const w = Math.acos(clamp(dot(now.v, next.v), -1, 1));
        const s = Math.sin(w) || 1, ka = w < 1e-5 ? 1 - p : Math.sin((1 - p) * w) / s, kb = w < 1e-5 ? p : Math.sin(p * w) / s;
        now = { v: unit(now.v.map((x, k) => x * ka + next.v[k] * kb)), z: Math.exp(lerp(Math.log(now.z), Math.log(next.z), p)) };
      }
      return now;
    };

    // ---- labels are DOM text, so the checks can read them
    const words = m => {
      const rows = (m.text || '').split('\n');
      return rows.length < 2 ? Kit.mark(rows[0], m.hot) : rows.map(row => h('div', {}, Kit.mark(row, m.hot)));
    };
    const marks = (spec.marks || []).map(m => {
      const pin = h('div', { class: 'k-pin' }), box = h('div', { class: m.plain ? 'k-atlas-name' : 'k-call', 'data-role': 'label' }, words(m));
      if (m.plain) pin.style.display = 'none';
      const hold = h('div', { style: { position: 'absolute', left: '0', top: '0' } }, m.text ? [box] : []);
      box.style.position = 'relative';
      if (m.size) box.style.fontSize = m.size + 'px';
      if (m.tone) pin.style.background = tone(m.tone);
      const icon = ICONS[m.icon] ? h('div', { style: { position: 'absolute', left: '-80px', top: '-184px', width: '160px', height: '160px', transformOrigin: '50% 100%' } }) : null;
      if (icon) {
        const [fill, body, dark] = ICONS[m.icon];
        icon.innerHTML = '<svg viewBox="-6 -6 112 112" width="160" height="160"><path d="' + body + '" fill="' + fill + '" stroke="#07182c" stroke-width="9" stroke-linejoin="round" paint-order="stroke"/><path d="' + dark + '" fill="#07182c" fill-opacity="' + (m.icon === 'pyramid' ? 0.28 : 0.86) + '"/></svg>';
      }
      const spot = h('div', { style: { position: 'absolute', left: '0', top: '0' } }, [...(icon ? [icon] : []), pin, hold]);
      wrap.appendChild(spot);
      return { m, v: vec(m.lon, m.lat), pin, box, hold, spot, icon };
    });
    const counts = arcs.map(a => {
      if (!a.km) return null;
      const el = h('div', { class: 'k-atlas-km', 'data-role': 'number' });
      wrap.appendChild(el);
      return el;
    });
    const stars = Array.from({ length: 150 }, (_, i) => [hash(i + 1) * W, hash(i + 201) * H, 0.7 + hash(i + 401) * 1.6, 0.25 + hash(i + 601) * 0.6]);

    // ---- the flat map (equirectangular): the picture that bends a straight route
    let flat = null;
    if (spec.flat) {
      const w = 936, tall = 468;
      const board = h('canvas', { width: w, height: tall, style: { position: 'absolute', left: '0', top: '0' } });
      const panel = h('div', { style: { position: 'absolute', left: (W - w) / 2 + 'px', top: (spec.flat.y || 330) + 'px', width: w + 'px', height: tall + 'px', border: '4px solid #fff', borderRadius: '18px', overflow: 'hidden', boxShadow: '0 18px 60px rgba(0,0,0,0.6)', boxSizing: 'border-box' } }, [board]);
      wrap.appendChild(panel);
      const b = board.getContext('2d'), at = (lon, lat) => [((lon + 180) / 360) * w, ((90 - lat) / 180) * tall];
      flat = t => {
        const f = spec.flat, on = t >= f.at && (f.out === undefined || t < f.out);
        panel.style.display = on ? 'block' : 'none';
        if (!on) return;
        pop(panel, t, f.at, { rise: 40 });
        b.fillStyle = '#1b5f97'; b.fillRect(0, 0, w, tall);
        for (const ice of [false, true]) {
          b.beginPath();
          for (const ring of land) if (ring.ice === ice) { for (let i = 0; i < ring.n; i++) { const q = at(ring.deg[i * 2], ring.deg[i * 2 + 1]); i ? b.lineTo(q[0], q[1]) : b.moveTo(q[0], q[1]); } b.closePath(); }
          b.fillStyle = ice ? '#e6f1f7' : '#8fbd7c'; b.fill('evenodd');
        }
        const a = arcs[f.arc || 0], len = a.path.length * ease.inOutCubic(remap(t, f.at + 0.15, f.at + 1.1));
        b.beginPath();
        for (let i = 0, last = null; i <= 300; i++) {
          const [lon, lat] = lonlat(a.path.at((len * i) / 300)), q = at(lon, lat);
          last !== null && Math.abs(lon - last) < 180 ? b.lineTo(q[0], q[1]) : b.moveTo(q[0], q[1]);
          last = lon;
        }
        b.lineCap = b.lineJoin = 'round'; b.strokeStyle = 'rgba(6,20,34,0.7)'; b.lineWidth = 15; b.stroke(); b.strokeStyle = tone(a.tone); b.lineWidth = 8; b.stroke();
      };
    }

    const paint = t => {
      if (flat) flat(t);
      const cam = camera(t), R = 480 * cam.z, cx = W / 2;
      // the camera's own axes: e points east on the frame, n north, v to the viewer
      const e = unit(Math.abs(cam.v[2]) > 0.9999 ? [0, 1, 0] : cross([0, 0, 1], cam.v)), n = cross(cam.v, e);
      const put = p => [cx + dot(p, e) * R, cy - dot(p, n) * R, dot(p, cam.v)];

      const sky = g.createRadialGradient(cx, cy, R * 0.6, cx, cy, Math.max(1500, R * 1.5));
      sky.addColorStop(0, '#14365c'); sky.addColorStop(1, '#050a16');
      g.fillStyle = sky; g.fillRect(0, 0, W, H);
      if (R < 1300) for (const [x, y, r, a] of stars) { g.globalAlpha = a; g.fillStyle = '#fff'; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
      g.globalAlpha = 1;
      const halo = g.createRadialGradient(cx, cy, R * 0.97, cx, cy, R * 1.17);
      halo.addColorStop(0, 'rgba(110,190,255,0.75)'); halo.addColorStop(0.35, 'rgba(80,160,255,0.26)'); halo.addColorStop(1, 'rgba(60,130,255,0)');
      g.fillStyle = halo; g.beginPath(); g.arc(cx, cy, R * 1.17, 0, 7); g.fill();

      g.save();
      g.beginPath(); g.arc(cx, cy, R, 0, 7); g.clip();
      const sea = g.createRadialGradient(cx - R * 0.35, cy - R * 0.4, R * 0.1, cx, cy, R * 1.05);
      sea.addColorStop(0, '#2a7fbd'); sea.addColorStop(0.55, '#17568c'); sea.addColorStop(1, '#0a2c54');
      g.fillStyle = sea; g.fillRect(0, 0, W, H);

      // graticule: every 15 degrees, finer when the camera is close
      const step = cam.z > 5 ? 5 : 15, [clon] = lonlat(cam.v);
      g.strokeStyle = 'rgba(255,255,255,0.11)'; g.lineWidth = 2; g.beginPath();
      const trace = (count, at) => { let on = false; for (let i = 0; i <= count; i++) { const q = put(at(i)); if (q[2] > 0) { on ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1]); on = true; } else on = false; } };
      for (let lon = -180; lon < 180; lon += step) if (Math.abs(((lon - clon + 540) % 360) - 180) <= 90) trace(60, i => vec(lon, -90 + i * 3));
      for (let lat = -90 + step; lat < 90; lat += step) trace(120, i => vec(i * 3, lat));
      g.stroke();

      // the land: hidden points are pushed out to the rim, so a ring cut by the horizon still closes along it
      const [alon, alat] = lonlat(cam.v.map(x => -x));
      const fill = new Path2D(), ice = new Path2D(), coast = new Path2D();
      for (const ring of land) {
        const { n: count, p, seam } = ring;
        let any = false;
        const xs = ring.xs || (ring.xs = new Float32Array(count)), ys = ring.ys || (ring.ys = new Float32Array(count)), vis = ring.vis || (ring.vis = new Uint8Array(count));
        let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
        for (let i = 0; i < count; i++) {
          const a = p[i * 3], b = p[i * 3 + 1], c = p[i * 3 + 2];
          let x = a * e[0] + b * e[1] + c * e[2], y = a * n[0] + b * n[1] + c * n[2];
          const z = a * cam.v[0] + b * cam.v[1] + c * cam.v[2];
          vis[i] = z > 0 ? 1 : 0;
          if (z > 0) any = true; else { const k = 1.03 / (Math.hypot(x, y) || 1e-6); x *= k; y *= k; }
          x = cx + x * R; y = cy - y * R;
          xs[i] = x; ys[i] = y;
          if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
        }
        if (!any || x1 < -40 || x0 > W + 40 || y1 < -40 || y0 > H + 40) continue;
        const into = ring.ice ? ice : fill;
        into.moveTo(xs[0], ys[0]);
        for (let i = 1; i < count; i++) {
          if (!vis[i] && !vis[i - 1]) {
            // two hidden points far apart on the rim (a coast that passes behind the camera's far side): go
            // round the rim between them, or the straight line would cut across the globe
            const a = Math.atan2(ys[i - 1] - cy, xs[i - 1] - cx);
            const turn = ((Math.atan2(ys[i] - cy, xs[i] - cx) - a + 3 * Math.PI) % (2 * Math.PI)) - Math.PI;
            const steps = Math.floor(Math.abs(turn) / 0.15);
            for (let k = 1; k <= steps; k++) into.lineTo(cx + Math.cos(a + (turn * k) / (steps + 1)) * R * 1.03, cy + Math.sin(a + (turn * k) / (steps + 1)) * R * 1.03);
          }
          into.lineTo(xs[i], ys[i]);
        }
        into.closePath();
        // a ring round the point behind the globe closes along the wrong half of the rim: turn it inside out
        if (count > 300 && holds(ring, alon, alat)) { into.moveTo(cx + R * 1.03, cy); into.arc(cx, cy, R * 1.03, 0, 2 * Math.PI); }
        let on = false;
        for (let i = 0; i < count; i++) {
          const ok = vis[i] && !(seam[i] && seam[(i + count - 1) % count]);
          if (ok && on) coast.lineTo(xs[i], ys[i]); else if (vis[i]) coast.moveTo(xs[i], ys[i]);
          on = !!vis[i];
        }
      }
      g.lineJoin = 'round';
      const wide = clamp(cam.z, 1, 3);
      for (const [w, a] of [[34, 0.07], [20, 0.1], [9, 0.16]]) { g.strokeStyle = 'rgba(150,225,255,' + a + ')'; g.lineWidth = w * wide; g.stroke(coast); }
      const green = g.createRadialGradient(cx - R * 0.35, cy - R * 0.4, R * 0.1, cx, cy, R * 1.05);
      green.addColorStop(0, '#b9d68c'); green.addColorStop(0.55, '#7fb077'); green.addColorStop(1, '#3f7a5f');
      g.fillStyle = green; g.fill(fill, 'evenodd');
      g.fillStyle = '#e6f1f7'; g.fill(ice, 'evenodd');
      for (const s of spec.tints || []) {
        const a = remap(t, s.at, s.at + 0.5) * (s.out === undefined ? 1 : 1 - remap(t, s.out - 0.4, s.out));
        if (a <= 0) continue;
        g.save(); g.clip(fill, 'evenodd');
        g.beginPath();
        s.poly.forEach(([lon, lat], i) => { const q = put(vec(lon, lat)); i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1]); });
        g.closePath(); g.globalAlpha = 0.82 * a; g.fillStyle = tone(s.tone); g.fill(); g.restore();
      }
      // a darker edge inside the coast lifts the land off the sea
      g.save(); g.clip(fill, 'evenodd'); g.strokeStyle = 'rgba(16,52,44,0.34)'; g.lineWidth = 13 * wide; g.stroke(coast); g.restore();
      g.strokeStyle = 'rgba(244,252,240,0.85)'; g.lineWidth = 2.4; g.stroke(coast);
      const night = g.createRadialGradient(cx - R * 0.45, cy - R * 0.5, R * 0.5, cx - R * 0.1, cy - R * 0.1, R * 1.25);
      night.addColorStop(0, 'rgba(3,10,26,0)'); night.addColorStop(0.6, 'rgba(3,10,26,0.16)'); night.addColorStop(1, 'rgba(3,10,26,0.72)');
      g.fillStyle = night; g.fillRect(0, 0, W, H);

      // ---- lines on the globe
      const draw = (points, color, width, alpha = 1, fine = false) => {
        for (const [w, a] of fine ? [[width, 1]] : [[width * 3.6, 0.2], [width * 1.9, 0.34], [width, 1]]) {
          g.strokeStyle = color; g.globalAlpha = a * alpha; g.lineWidth = w; g.beginPath();
          let on = false;
          for (const p of points) { if (p[2] > 0) { on ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]); on = true; } else on = false; }
          g.stroke();
        }
        g.globalAlpha = 1;
      };
      g.lineCap = 'round';
      for (const l of spec.lines || []) {
        const p = ease.inOutCubic(remap(t, l.at, l.at + (l.d || 0.9)));
        if (p <= 0 || (l.out !== undefined && t >= l.out)) continue;
        const a = l.lat0 === undefined ? 80 : l.lat0, b = lerp(a, l.lat1 === undefined ? -80 : l.lat1, p);
        draw(Array.from({ length: 61 }, (_, i) => put(vec(l.lon, lerp(a, b, i / 60)))), tone(l.tone), 7);
      }
      arcs.forEach((a, i) => {
        const len = grown(a, t), el = counts[i];
        if (el) el.style.opacity = '0';
        if (t < a.t0 || (a.out !== undefined && t >= a.out)) return;
        const count = Math.max(2, Math.ceil(len / RAD)), gone = a.rest === undefined ? 0 : remap(t, a.rest, a.rest + 0.35);
        if (a.dashed) g.setLineDash([26, 20]);
        draw(Array.from({ length: count + 1 }, (_, k) => put(a.path.at((len * k) / count))), tone(a.tone), (a.width || 10) * (1 - (a.strong ? 0 : 0.4 * gone)), a.strong ? 1 : 1 - 0.55 * gone, a.fine);
        g.setLineDash([]);
        const q = put(a.path.at(len));
        if (q[2] <= 0.02 || gone >= 1 || spec.dim) return;
        g.globalAlpha = 1;
        const c = tone(a.tone), beat = (t - a.t0) % 1.1 / 1.1;
        if (t < a.t1) { g.strokeStyle = c; g.globalAlpha = 1 - beat; g.lineWidth = 6; g.beginPath(); g.arc(q[0], q[1], 18 + beat * 52, 0, 7); g.stroke(); g.globalAlpha = 1; }
        if (a.boat) {
          // a small sailing boat riding the line, always upright so it reads at a glance
          const bob = Math.sin((t - a.t0) * 5) * 3;
          g.save(); g.translate(q[0], q[1] + bob - 6); g.scale(1.5 * (a.size || 1), 1.5 * (a.size || 1)); g.lineWidth = 5; g.strokeStyle = '#07182c'; g.lineJoin = 'round';
          const part = (color, pts) => { g.fillStyle = color; g.beginPath(); pts.forEach(([x, y], k) => (k ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); g.stroke(); g.fill(); };
          part('#ffffff', [[2, -52], [2, -8], [32, -8]]); part(c, [[-4, -42], [-4, -8], [-26, -8]]); part('#ffffff', [[-32, -2], [34, -2], [22, 16], [-20, 16]]);
          g.restore();
        } else if (a.plane) {
          // seen from above, its nose along the line
          const back = put(a.path.at(Math.max(0, len - 0.02))), on = put(a.path.at(len + 0.02));
          g.save(); g.translate(q[0], q[1]); g.rotate(Math.atan2(on[1] - back[1], on[0] - back[0]) + Math.PI / 2); g.scale(1.5, 1.5);
          g.beginPath();
          [[0, -40], [6, -30], [7, -12], [38, 10], [38, 18], [7, 8], [5, 26], [15, 34], [15, 40], [0, 36]].forEach(([x, y], k) => (k ? g.lineTo(x, y) : g.moveTo(x, y)));
          [[-15, 40], [-15, 34], [-5, 26], [-7, 8], [-38, 18], [-38, 10], [-7, -12], [-6, -30]].forEach(([x, y]) => g.lineTo(x, y));
          g.closePath(); g.lineJoin = 'round'; g.lineWidth = 7; g.strokeStyle = '#07182c'; g.stroke(); g.fillStyle = '#ffffff'; g.fill(); g.restore();
        } else if (a.bird) {
          // a flying bird: two wings that beat, upright so it reads at a glance
          const up = Math.sin((t - a.t0) * 9) * 16, k = 1.7 * (a.size || 1);
          g.save(); g.translate(q[0], q[1] - 4); g.scale(k, k); g.lineJoin = 'round'; g.lineCap = 'round';
          const shape = () => { g.beginPath(); g.moveTo(-38, -10 - up); g.quadraticCurveTo(-16, -14 - up * 0.4, 0, 2); g.quadraticCurveTo(16, -14 - up * 0.4, 38, -10 - up); g.quadraticCurveTo(14, -2 - up * 0.2, 5, 13); g.lineTo(0, 24); g.lineTo(-5, 13); g.quadraticCurveTo(-14, -2 - up * 0.2, -38, -10 - up); g.closePath(); };
          shape(); g.lineWidth = 7; g.strokeStyle = '#07182c'; g.stroke(); g.fillStyle = '#ffffff'; g.fill(); g.restore();
        } else { g.fillStyle = '#fff'; g.beginPath(); g.arc(q[0], q[1], 13, 0, 7); g.fill(); g.strokeStyle = c; g.lineWidth = 7; g.stroke(); }
        if (el) {
          el.textContent = (Math.round((len * KM) / 10) * 10).toLocaleString('en-US') + ' km';
          el.style.opacity = String(1 - gone);
          el.style.transform = 'translate(-50%,0) translate(' + clamp(q[0], 230, W - 230).toFixed(1) + 'px,' + clamp(q[1] + 44, 260, 980).toFixed(1) + 'px)';
        }
      });
      g.restore();
      if (spec.dim) { g.fillStyle = 'rgba(4,9,20,' + spec.dim + ')'; g.fillRect(0, 0, W, H); }

      for (const k of marks) {
        const { m } = k, q = put(k.v), gone = m.out !== undefined && t >= m.out;
        const seen = clamp((q[2] - 0.05) / 0.12), on = t >= m.at && !gone && seen > 0 && q[0] > -20 && q[0] < W + 20;
        k.spot.style.display = on ? 'block' : 'none';
        if (!on) continue;
        k.spot.style.opacity = seen.toFixed(3);
        // a name that would be cut by the frame's edge is not written (its pin stays)
        k.w = k.w || k.box.offsetWidth;
        const s = m.plain ? 'on' : m.side || 'right';
        const left = q[0] + (s === 'left' ? -34 - k.w : s === 'right' ? 34 : -k.w / 2);
        k.hold.style.opacity = clamp(Math.min(left - 40, W - 40 - left - k.w) / 24).toFixed(3);
        k.spot.style.transform = 'translate(' + q[0].toFixed(2) + 'px,' + q[1].toFixed(2) + 'px)';
        pop(k.pin, t, m.at, { from: 0.2, rise: 0, f: 4.2, z: 0.45 });
        pop(k.box, t, m.at + 0.12, { rise: 18 });
        if (k.icon) pop(k.icon, t, m.at, { from: 0.3, rise: 0, f: 3.4, z: 0.5 });
        k.hold.style.transform = s === 'on' ? 'translate(-50%,-50%)' : s === 'left' ? 'translate(-100%,-50%) translateX(-34px)' : s === 'up' ? 'translate(-50%,-100%) translateY(-32px)' : s === 'down' ? 'translate(-50%,0) translateY(32px)' : 'translate(34px,-50%)';
      }
    };

    // ---- motion blur: on a fast flight the finished map is laid over itself at the places it has while the
    // frame's shutter is open, and averaged, as a camera would record it. The map is drawn once, so the blur costs
    // little; the labels are DOM text and stay sharp. A frame that moves under 5 px in that time is left as it is.
    const shutter = spec.blur === false ? 0 : (spec.blur === undefined ? 0.5 : spec.blur) / Stage.state.fps;
    let sum = null;
    return t => {
      paint(t);
      const a = camera(t - shutter / 2), b = camera(t + shutter / 2);
      const travel = 480 * Math.max(a.z, b.z) * Math.acos(clamp(dot(a.v, b.v), -1, 1)) + 900 * Math.abs(Math.log(b.z / a.z));
      if (travel < 5) return;
      const half = Math.min(8, Math.ceil(travel / 10)), here = camera(t);
      if (!sum) { sum = document.createElement('canvas'); sum.width = W; sum.height = H; }
      const s = sum.getContext('2d');
      s.setTransform(1, 0, 0, 1, 0, 0); s.globalAlpha = 1; s.drawImage(canvas, 0, 0);
      for (let i = 1; i <= 2 * half; i++) {
        const k = i % 2 ? (i + 1) / 2 : -i / 2, c = camera(t + (k * shutter) / (2 * half + 1));
        // where the point under the camera now stands in that moment's frame, and how much larger the map is
        const e = unit(Math.abs(c.v[2]) > 0.9999 ? [0, 1, 0] : cross([0, 0, 1], c.v)), n = cross(c.v, e), q = c.z / here.z;
        const x = dot(here.v, e) * 480 * c.z, y = -dot(here.v, n) * 480 * c.z;
        s.setTransform(q, 0, 0, q, (W / 2) * (1 - q) + x, cy * (1 - q) + y);
        s.globalAlpha = 1 / (i + 1);
        s.drawImage(canvas, 0, 0);
      }
      g.drawImage(sum, 0, 0);
    };
  });
})();
