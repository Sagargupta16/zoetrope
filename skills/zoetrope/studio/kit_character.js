'use strict';
// Kit character: how a drawn character moves, and one simple figure that moves that way.
//
// Kit.character holds the movement. A film's own graphics.js uses it for a character of its own. Every function
// takes the time and gives the numbers of that one moment: nothing is kept between frames, so a frame is the same
// whether it is drawn first, last or alone.
//   settle(t, d)         0 to 1 with one small overshoot, still after d seconds (0.5)
//   track(keys, t, d)    a value that settles onto each key in turn: [{at, v}]; the first key stands from the start
//   blinks(seed, t)      how far the lids are shut (0 to 1): a blink every 2 to 5 s, shut in 60 ms, open in 90
//   lid(t)               one blink that starts at 0
//   gaze(looks, t)       {eye, head}, each {x, y} from -1 to 1: the eyes jump, the head follows 0.1 s later and the
//                        eyes swing back towards the middle as it arrives. looks: [{at, x, y, lag}]
//   walk(x, trips, t, k) {x, feet: [{x, y, down}, ...], bob, lean, speed}: each foot stands on one spot until it is
//                        lifted, and the last two steps bring both feet to rest. trips: [{at, to, d}], k the scale
//   hop(hops, t, k)      {y, squash}: a dip, the flight, a landing that gives and settles. hops: [{at, h}]; the feet
//                        leave the ground HOP.dip after at, and are back HOP.dip + HOP.air after it
//
// The device `figure` (an overlay, or a shot's media): {x, y, size, tone, coat, standing, life, looks, walk, hop,
// faces, blink}. Its settings are in references/studio.md.
(() => {
  const { h, lerp, remap, clamp, ease, spring, hash } = Stage;

  const settle = (t, d = 0.5) => {
    if (t <= 0) return 0;
    if (t >= d) return 1;
    // a damped spring (one overshoot of about 9%), its last trembling faded out so that it is still at d
    return 1 + (spring(t, 1.25 / d, 0.6) - 1) * (1 - ease.inOutCubic(remap(t, 0.7 * d, d)));
  };
  // each key adds its own settling step, so a key that arrives before the last one is still moves on smoothly
  const track = (keys, t, d) => keys.slice(1).reduce((v, key, i) => v + (key.v - keys[i].v) * settle(t - key.at, d), keys.length ? keys[0].v : 0);

  const SHUT = 0.06, HELD = 0.03, OPEN = 0.09;
  const lid = t => (t <= 0 ? 0 : t < SHUT ? t / SHUT : t < SHUT + HELD ? 1 : 1 - remap(t, SHUT + HELD, SHUT + HELD + OPEN));
  // one blink in every slot of 3.5 s, somewhere in its middle 1.5 s: the gaps run from 2 to 5 s and never repeat
  const blinks = (seed, t) => {
    const slot = Math.floor(t / 3.5);
    return lid(t - 3.5 * slot - 1 - 1.5 * hash(seed * 31.7 + slot));
  };

  const DART = 0.1, LAG = 0.1;
  const gaze = (looks, t) => {
    const all = [{ at: 0, x: 0, y: 0 }, ...looks.slice().sort((a, b) => a.at - b.at)];
    const on = axis => {
      const keys = all.map(l => ({ at: l.at, v: l[axis] || 0, lag: l.lag === undefined ? LAG : l.lag }));
      const aim = keys.slice(1).reduce((v, key, i) => v + (key.v - keys[i].v) * ease.outQuad(remap(t, key.at, key.at + DART)), 0);
      const head = track(keys.map(key => ({ at: key.at + key.lag, v: key.v })), t, 0.55);
      return { eye: clamp(aim * 1.25 - head * 0.75, -1, 1), head };
    };
    const x = on('x'), y = on('y');
    return { eye: { x: x.eye, y: y.eye }, head: { x: x.head, y: y.head } };
  };

  const STEP = 0.3, STRIDE = 105, STANCE = 34, LIFT = 30;
  // the trips as they are walked: n steps of T seconds each; one that is asked for too early waits for the one before it
  const route = (x, trips, k = 1) => {
    const legs = [];
    let from = x, free = -Infinity;
    for (const trip of trips.slice().sort((a, b) => a.at - b.at)) {
      const way = trip.to - from;
      if (!way) continue;
      const n = Math.max(2, trip.d ? Math.round(trip.d / STEP) : Math.ceil(Math.abs(way) / (STRIDE * k)) + 1);
      const T = trip.d ? trip.d / n : STEP, at = Math.max(trip.at, free);
      legs.push({ at, from, to: trip.to, way, n, T, end: n * T });
      from = trip.to;
      free = at + n * T;
    }
    return legs;
  };
  const walk = (x, trips, t, k = 1) => {
    const out = { x, feet: [{ x: x - STANCE * k, y: 0, down: true }, { x: x + STANCE * k, y: 0, down: true }], bob: 0, lean: 0, speed: 0 };
    for (const trip of route(x, trips, k)) {
      const { from, way, n, T, end } = trip, dir = Math.sign(way), lt = t - trip.at;
      if (lt <= 0) break;
      // the body: one step to get going, one to stop, an even pace between them
      const body = s => {
        const p = clamp(s, 0, end), top = way / (end - T);
        if (p < T) return from + (top * p * p) / (2 * T);
        if (p > end - T) return trip.to - (top * (end - p) * (end - p)) / (2 * T);
        return from + top * (p - T / 2);
      };
      // the feet take turns; each lands where the body will stand over it halfway through the time it is down
      const first = dir > 0 ? 1 : 0;
      for (const side of [0, 1]) {
        const off = (side ? 1 : -1) * STANCE * k, foot = out.feet[side];
        let stands = from + off;
        for (let i = side === first ? 0 : 1; i < n; i += 2) {
          const lands = i + 2 < n ? body((i + 1.5) * T + T / 2) + off : trip.to + off;
          const p = (lt - i * T) / T;
          if (p <= 0) break;
          if (p < 1) {
            foot.x = lerp(stands, lands, ease.inOutCubic(p));
            foot.y = LIFT * k * Math.sin(Math.PI * p);
            foot.down = false;
            break;
          }
          stands = lands;
          foot.x = stands;
        }
      }
      const going = Math.min(remap(lt, 0, T), 1 - remap(lt, end - T, end));
      out.x = body(lt);
      out.bob = 9 * k * going * (0.5 - 0.5 * Math.cos((2 * Math.PI * lt) / T));
      out.lean = dir * (settle(lt, 0.5) - settle(lt - end + T, 0.7));
      out.speed = going;
      if (lt < end) break;
    }
    return out;
  };

  const HOP = { dip: 0.24, air: 0.46, land: 0.6 };
  const hop = (hops, t, k = 1) => {
    const out = { y: 0, squash: 0 };
    let free = -Infinity; // when the feet are back: a hop asked for earlier waits, and dips out of the landing before it
    for (const one of hops.slice().sort((a, b) => a.at - b.at)) {
      const at = Math.max(one.at, free), lt = t - at, up = lt - HOP.dip, down = up - HOP.air;
      free = at + HOP.dip + HOP.air;
      if (lt <= 0 || down >= HOP.land) continue;
      // squash over 0 is low and wide, under 0 tall and thin
      if (up < 0) out.squash += 0.2 * ease.inOutCubic(remap(lt, 0, 0.17)) * (1 - ease.inQuad(remap(up, -0.06, 0)));
      else if (down < 0) {
        const p = up / HOP.air;
        out.y = 4 * (one.h || 190) * k * p * (1 - p);
        out.squash -= 0.09 * Math.sin(Math.PI * p) * Math.abs(1 - 2 * p);
      } else out.squash += 0.24 * Math.exp(-6.5 * down) * Math.sin(2 * Math.PI * 2.1 * down) * (1 - remap(down, 0.4, HOP.land));
    }
    return out;
  };

  Kit.character = { settle, track, blinks, lid, gaze, walk, hop, HOP };

  // ---- the figure: a round head on a coat, two legs, two arms and a tuft that arrives late
  const svgNode = (tag, attrs) => {
    const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
    set(el, attrs);
    return el;
  };
  const set = (el, attrs) => { for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, typeof v === 'number' ? v.toFixed(2) : v); };
  const INK = '#17161c';
  const TONES = { white: '#ffffff', red: '#ff6a5c', blue: '#6cc4ff', green: '#67dd94' };
  // mouth: how far its corners lie above (+) or below its middle, how far it is open, and the brows' lift
  const FACES = { calm: [5, 0, 0], happy: [17, 3, 5], surprised: [0, 24, 15], sad: [-13, 0, -3], blank: [0, 0, 0] };
  let figures = 0;

  // two bones from a to b; the joint bends towards side
  const bent = (ax, ay, bx, by, bone, side) => {
    const dx = bx - ax, dy = by - ay, far = Math.hypot(dx, dy) || 1, out = Math.sqrt(Math.max(0, bone * bone - (far * far) / 4)) * side;
    return 'M' + ax.toFixed(1) + ' ' + ay.toFixed(1) + 'Q' + (ax + dx / 2 + (dy / far) * out * 1.6).toFixed(1) + ' ' + (ay + dy / 2 - (dx / far) * out * 1.6).toFixed(1) + ' ' + bx.toFixed(1) + ' ' + by.toFixed(1);
  };

  Kit.graphic('figure', (wrap, spec, ctx) => {
    const k = (spec.size || 560) / 560, x0 = spec.x === undefined ? 540 : spec.x, ground = spec.y === undefined ? 980 : spec.y;
    const tone = TONES[spec.tone] || spec.tone || 'var(--accent)', coat = TONES[spec.coat] || spec.coat || '#2f8f83';
    const born = spec.at === undefined ? ctx.at : spec.at;
    const alive = spec.life !== false, id = 'figure-' + (figures += 1), seed = spec.seed || 1 + [...ctx.shot.id].reduce((n, c) => (n * 31 + c.charCodeAt(0)) % 997, 0);
    const trips = spec.walk || [], hops = spec.hop || [], faces = spec.faces || [];
    // a walk turns the eyes first, and looks back out of the picture once it stands
    const looks = (spec.looks || []).concat(...route(x0, trips, k).map((trip, i, all) => {
      const rest = trip.at + trip.end + 0.15, next = all[i + 1];
      const turn = { at: trip.at - 0.25, x: Math.sign(trip.way) * 0.9 };
      return next && next.at - 0.25 <= rest ? [turn] : [turn, { at: rest, x: 0 }];
    }));

    const svg = svgNode('svg', { width: Stage.W, height: Stage.H, viewBox: '0 0 ' + Stage.W + ' ' + Stage.H, style: 'position:absolute;left:0;top:0' });
    const part = (tag, attrs, into) => into.appendChild(svgNode(tag, attrs));
    const line = { stroke: INK, 'stroke-width': 7, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' };
    const shade = part('ellipse', { cx: 0, cy: 0, rx: 96, ry: 15, fill: 'rgba(0,0,0,0.38)' }, svg);
    const all = part('g', {}, svg);
    const limb = width => {
      const under = part('path', { fill: 'none', stroke: INK, 'stroke-width': width + 13, 'stroke-linecap': 'round' }, all);
      const over = part('path', { fill: 'none', stroke: INK, 'stroke-width': width, 'stroke-linecap': 'round' }, all);
      return { draw: d => { under.setAttribute('d', d); over.setAttribute('d', d); }, paint: c => over.setAttribute('stroke', c) };
    };
    const legs = [limb(15), limb(15)], shoes = [0, 1].map(() => part('path', { fill: '#2c2a35', ...line }, all));
    const arms = [limb(17), limb(17)];
    arms.forEach(arm => arm.paint(coat));
    const hands = [0, 1].map(() => part('circle', { r: 14, fill: tone, ...line }, all));
    const body = part('path', { d: 'M-50 -286Q0 -306 50 -286Q74 -214 78 -126Q0 -102 -78 -126Q-74 -214 -50 -286Z', fill: coat, ...line }, all);
    const head = part('g', {}, all);
    const tuft = part('path', { d: 'M-15 0Q-20 -34 -36 -46Q-4 -46 2 -20Q12 -50 36 -52Q16 -32 15 0Z', fill: INK }, head);
    part('path', { d: 'M0 -104C76 -104 116 -58 116 2C116 64 68 100 0 100C-68 100 -116 64 -116 2C-116 -58 -76 -104 0 -104Z', fill: tone, ...line }, head);
    const face = part('g', {}, head);
    const clips = [0, 1].map(i => part('ellipse', {}, part('clipPath', { id: id + '-' + i }, svg)));
    const eyes = [0, 1].map(i => {
      const white = part('ellipse', { fill: '#ffffff', ...line, 'stroke-width': 6 }, face);
      const inside = part('g', { 'clip-path': 'url(#' + id + '-' + i + ')' }, face);
      const pupil = part('circle', { r: 15, fill: INK }, inside), glint = part('circle', { r: 5, fill: '#ffffff' }, inside);
      const brow = part('path', { fill: 'none', ...line, 'stroke-width': 8 }, face);
      return { white, pupil, glint, brow };
    });
    const mouth = part('path', { ...line, fill: '#7c2f38' }, face);
    wrap.appendChild(svg);

    const named = name => FACES[name] || FACES.calm;
    const feel = [0, 1, 2].map(i => [{ at: 0, v: named(alive ? spec.face : spec.face || 'blank')[i] }, ...faces.map(f => ({ at: f.at, v: named(f.face)[i] }))]);
    return t => {
      // Breath and blinks run on the shot's own clock (the figure's, when it enters), so a changed gap earlier in the
      // film changes nothing here. The breath is at rest and the eyes are open at both ends of the shot, so a
      // standing figure goes on across a cut without a jump.
      const own = t - (spec.standing ? ctx.shot.t0 : born), left = ctx.shot.t1 - t;
      const step = walk(x0, trips, t, k), air = hop(hops, t, k), look = gaze(alive ? looks : [], t);
      const late = gaze(alive ? looks : [], t - 0.09).head;
      const breath = alive ? 0.008 * Math.sin((2 * Math.PI * own) / 3.4) * ease.inOutCubic(remap(left, 0, 0.6)) : 0;
      const lids = !alive ? 0 : Array.isArray(spec.blink) ? Math.max(0, ...spec.blink.map(b => lid(t - b.at))) : spec.blink === false ? 0 : blinks(seed, own) * remap(left, 0, 0.1);
      const rise = spec.standing ? 1 : settle(t - born, 0.5);
      const low = 1 - air.squash + breath, wide = 1 + 0.55 * air.squash - 0.4 * breath, up = (air.y + step.bob) / k;
      const [smile, open, brows] = feel.map(keys => track(keys, t, 0.35));

      set(all, { transform: 'translate(' + step.x.toFixed(2) + ' ' + ground + ') scale(' + (k * (2 - Math.max(rise, 0.01))).toFixed(4) + ' ' + (k * rise).toFixed(4) + ')' });
      const high = clamp(air.y / (260 * k));
      set(shade, { cx: step.x, cy: ground + 3, rx: 96 * k * rise * (1 - 0.45 * high), ry: 15 * k * rise * (1 - 0.45 * high), opacity: 1 - 0.55 * high });

      const lean = 5 * step.lean, tip = (lean * Math.PI) / 180, hip = -128 * low - up;
      const feet = step.feet.map(f => [(f.x - step.x) / k, -(f.y + air.y) / k]);
      feet.forEach(([fx, fy], i) => {
        // the knees point out when the figure faces us and go over, without a flip, to the side it turns to
        const turned = clamp(2 * look.head.x, -1, 1), away = turned + (i ? 1 : -1) * (1 - Math.abs(turned));
        const hx = (i ? 32 : -32) * wide;
        legs[i].draw(bent(hx, hip, fx, fy - 20, 56, -away * 0.9));
        // a lifted foot hangs by its heel: the toe points down, then up before it lands
        const lifted = step.feet[i].down ? 0 : 16 * Math.sin(2 * Math.PI * clamp(step.feet[i].y / (2 * LIFT * k)));
        const turn = clamp(look.head.x * 1.6 + (i ? 0.45 : -0.45), -1, 1), heel = -26 + 9 * Math.min(0, turn), toe = 26 + 9 * Math.max(0, turn), flat = -5 * Math.abs(turn);
        set(shoes[i], {
          d: 'M' + heel.toFixed(1) + ' 0Q' + heel.toFixed(1) + ' ' + (-24 + (turn < 0 ? -flat : 0)).toFixed(1) + ' ' + (-5 * turn).toFixed(1) + ' -26Q' + toe.toFixed(1) + ' ' + (-24 + (turn > 0 ? -flat : 0)).toFixed(1) + ' ' + toe.toFixed(1) + ' 0Z',
          transform: 'translate(' + fx.toFixed(2) + ' ' + fy.toFixed(2) + ') rotate(' + ((lifted + 14 * high) * turn).toFixed(2) + ')',
        });
      });
      // the coat and the head turn about the hips; the head is the later of the two to lean
      const spin = 'translate(0 ' + (hip + 128 * low).toFixed(2) + ') rotate(' + lean.toFixed(3) + ' 0 ' + (-128 * low).toFixed(2) + ')';
      set(body, { transform: spin + ' scale(' + (wide * (1 - 0.07 * Math.abs(late.x))).toFixed(4) + ' ' + low.toFixed(4) + ')' });
      const top = (px, py) => [px * Math.cos(tip) - (py - hip) * Math.sin(tip), hip + (py - hip) * Math.cos(tip) + px * Math.sin(tip)];
      [0, 1].forEach(i => {
        const side = i ? 1 : -1, [sx, sy] = top(side * 56 * wide, hip - 138 * low);
        // an arm swings against the leg on its side, and flies up in the air
        const swing = -0.38 * step.speed * (feet[i][0] - side * STANCE), lift = 95 * high + 26 * Math.max(0, -air.squash) * 10;
        const hx = sx + side * (34 + 30 * high) + swing, hy = sy + 104 * low - lift - 0.16 * Math.abs(swing);
        arms[i].draw(bent(sx, sy, hx, hy, 58, side * 0.7));
        set(hands[i], { cx: hx, cy: hy });
      });
      const [nx, ny] = top(0, hip - 150 * low);
      const nod = 7 * look.head.y, px = nx + 9 * look.head.x, py = ny - 86 + 12 * Math.max(0, air.squash) + nod;
      set(head, { transform: 'translate(' + px.toFixed(2) + ' ' + py.toFixed(2) + ') rotate(' + (3.5 * look.head.x + 0.6 * lean).toFixed(3) + ') scale(' + (1 + 0.3 * air.squash).toFixed(4) + ' ' + (1 - 0.3 * air.squash).toFixed(4) + ')' });
      set(tuft, { transform: 'translate(' + (-6 * look.head.x).toFixed(2) + ' -94) rotate(' + (34 * (late.x - look.head.x) - 2.2 * lean).toFixed(3) + ') scale(1 ' + (1 + 1.1 * air.squash).toFixed(4) + ')' });
      set(face, { transform: 'translate(' + (40 * look.head.x).toFixed(2) + ' ' + (16 * look.head.y).toFixed(2) + ')' });
      eyes.forEach((eye, i) => {
        const side = i ? 1 : -1, near = 1 - 0.2 * Math.max(0, side * look.head.x), cx = side * 42 * near, wideEye = 1 + 0.006 * brows;
        const box = { cx, cy: -6, rx: 27 * near, ry: Math.max(2.2, 33 * wideEye * (1 - lids)) };
        set(eye.white, box);
        set(clips[i], box);
        const ex = cx + 12 * look.eye.x * near, ey = -4 + 14 * look.eye.y;
        set(eye.pupil, { cx: ex, cy: ey });
        set(eye.glint, { cx: ex + 5, cy: ey - 6 });
        const by = -52 - brows + 7 * lids + 5 * look.eye.y;
        set(eye.brow, { d: 'M' + (cx - 19 * near).toFixed(1) + ' ' + (by + (i ? -2 : 3)).toFixed(1) + 'Q' + cx.toFixed(1) + ' ' + (by - 9).toFixed(1) + ' ' + (cx + 19 * near).toFixed(1) + ' ' + (by + (i ? 3 : -2)).toFixed(1) });
      });
      const m = 52, span = 25 - 0.35 * open;
      set(mouth, { d: 'M' + -span.toFixed(1) + ' ' + (m - smile * 0.5).toFixed(1) + 'Q0 ' + (m + smile * 0.9 - open * 0.9).toFixed(1) + ' ' + span.toFixed(1) + ' ' + (m - smile * 0.5).toFixed(1) + 'Q0 ' + (m + smile * 0.9 + open * 1.5).toFixed(1) + ' ' + -span.toFixed(1) + ' ' + (m - smile * 0.5).toFixed(1) + 'Z' });
    };
  });
})();
