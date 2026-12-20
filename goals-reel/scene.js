'use strict';
// Top 4 Goals of the Week: procedural 9:16 football reel.
// Everything (stadium, players, ball, graphics) is drawn here on a canvas, frame by frame.
// Teams, players and the league are fictional.

const W = 1080, H = 1920, FPS = 30;
const cv = document.getElementById('c');
const ctx = cv.getContext('2d');
const off = document.createElement('canvas'); off.width = W; off.height = H;
const octx = off.getContext('2d');

// ---------------------------------------------------------------- math
const clamp = (x, a, b) => x < a ? a : x > b ? b : x;
const lerp = (a, b, t) => a + (b - a) * t;
const inv = (a, b, x) => clamp((x - a) / (b - a), 0, 1);
const smooth = t => t * t * (3 - 2 * t);
const eOutC = t => 1 - Math.pow(1 - t, 3);
const eInC = t => t * t * t;
const eIO = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const eOutBack = t => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); };
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm = a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function hash(a, b) { let h = Math.imul(a, 374761393) + Math.imul(b, 668265263); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }

// Keyframe track. mode 'hermite' = smooth motion through keys; 'smooth' = eased hold-to-hold (no overshoot).
function track(keys, mode = 'hermite') {
  const n = keys[0].length - 1, L = keys.length - 1;
  const same = (a, b) => { for (let d = 1; d <= n; d++) if (Math.abs(a[d] - b[d]) > 1e-9) return false; return true; };
  const tans = keys.map((k, j) => {
    const z = new Array(n).fill(0);
    if (mode === 'smooth' || L === 0) return z;
    if ((j > 0 && same(keys[j - 1], k)) || (j < L && same(keys[j + 1], k))) return z;
    const a = keys[Math.max(0, j - 1)], b = keys[Math.min(L, j + 1)];
    const dt = b[0] - a[0];
    return Array.from({ length: n }, (_, d) => (b[d + 1] - a[d + 1]) / dt);
  });
  return t => {
    if (t <= keys[0][0]) return keys[0].slice(1);
    if (t >= keys[L][0]) return keys[L].slice(1);
    let i = 0; while (i < L - 1 && keys[i + 1][0] <= t) i++;
    const k0 = keys[i], k1 = keys[i + 1], h = k1[0] - k0[0], s = (t - k0[0]) / h, s2 = s * s, s3 = s2 * s;
    const h00 = 2 * s3 - 3 * s2 + 1, h10 = s3 - 2 * s2 + s, h01 = -2 * s3 + 3 * s2, h11 = s3 - s2;
    const out = new Array(n);
    for (let d = 0; d < n; d++) out[d] = h00 * k0[d + 1] + h10 * h * tans[i][d] + h01 * k1[d + 1] + h11 * h * tans[i + 1][d];
    return out;
  };
}

// ---------------------------------------------------------------- camera
function makeCam(pos, target, F) {
  const fwd = norm(sub(target, pos));
  const right = norm(cross(fwd, [0, 0, 1]));
  const up = cross(right, fwd);
  return { pos, fwd, right, up, F, shake: [0, 0] };
}
function toCam(c, p) { const d = sub(p, c.pos); return [dot(d, c.right), dot(d, c.up), dot(d, c.fwd)]; }
function projC(c, q) { return [W / 2 + c.F * q[0] / q[2] + c.shake[0], H / 2 - c.F * q[1] / q[2] + c.shake[1], q[2]]; }
function proj(c, p) { const q = toCam(c, p); return q[2] > 0.3 ? projC(c, q) : null; }
function clipNear(pts, near) {
  const out = [];
  for (let i = 0; i < pts.length; i++) {
    const a = pts[i], b = pts[(i + 1) % pts.length];
    const ain = a[2] >= near, bin = b[2] >= near;
    if (ain) out.push(a);
    if (ain !== bin) { const t = (near - a[2]) / (b[2] - a[2]); out.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, near]); }
  }
  return out;
}
function polyPath(g, c, pts) {
  const cp = clipNear(pts.map(p => toCam(c, p)), 0.4);
  if (cp.length < 3) return false;
  for (let i = 0; i < cp.length; i++) { const s = projC(c, cp[i]); i ? g.lineTo(s[0], s[1]) : g.moveTo(s[0], s[1]); }
  g.closePath(); return true;
}
function segWorld(g, c, a, b, wM, minPx = 0.8) {
  let qa = toCam(c, a), qb = toCam(c, b); const near = 0.4;
  if (qa[2] < near && qb[2] < near) return;
  if (qa[2] < near) { const t = (near - qa[2]) / (qb[2] - qa[2]); qa = [qa[0] + (qb[0] - qa[0]) * t, qa[1] + (qb[1] - qa[1]) * t, near]; }
  if (qb[2] < near) { const t = (near - qb[2]) / (qa[2] - qb[2]); qb = [qb[0] + (qa[0] - qb[0]) * t, qb[1] + (qa[1] - qb[1]) * t, near]; }
  const sa = projC(c, qa), sb = projC(c, qb);
  g.lineWidth = Math.max(minPx, c.F * wM / ((qa[2] + qb[2]) / 2));
  g.beginPath(); g.moveTo(sa[0], sa[1]); g.lineTo(sb[0], sb[1]); g.stroke();
}

// ---------------------------------------------------------------- kits
const SKIN = ['#f2cba8', '#e3b08a', '#c98f65', '#a06a45', '#7a4f33', '#56382a'];
const HAIR = ['#17110d', '#2b1d14', '#4e331f', '#9b6a3a', '#d8b679', '#0d0d0d'];
const TEAMS = {
  VAL: { name: 'VALEMONT FC', abbr: 'VAL', shirt: '#6a2fa0', shorts: '#f2c14e', socks: '#6a2fa0', num: '#f2c14e', label: '#ffffff' },
  IRB: { name: 'IRONBRIDGE TOWN', abbr: 'IRB', shirt: '#f3f3f3', shorts: '#1d2b4f', socks: '#f3f3f3', num: '#1d2b4f', label: '#1d2b4f' },
  NGR: { name: 'NORTHGATE ROVERS', abbr: 'NGR', shirt: '#f26b1d', shorts: '#151515', socks: '#f26b1d', num: '#151515', label: '#151515' },
  ASH: { name: 'ASHFORD ATHLETIC', abbr: 'ASH', shirt: '#73c7f2', shorts: '#ffffff', socks: '#73c7f2', num: '#0e2a47', label: '#0e2a47' },
  SEA: { name: 'SEAVIEW WANDERERS', abbr: 'SEA', shirt: '#ffd31a', shorts: '#1546a0', socks: '#ffd31a', num: '#1546a0', label: '#10306e' },
  GRP: { name: 'GRANITE PARK', abbr: 'GRP', shirt: '#1e1e22', shorts: '#1e1e22', socks: '#3ddc84', num: '#3ddc84', label: '#3ddc84' },
  HAR: { name: 'HARBOR CITY FC', abbr: 'HAR', shirt: '#1fc8e0', shorts: '#ffffff', socks: '#1fc8e0', num: '#06313a', label: '#06313a' },
  RED: { name: 'REDSTONE UNITED', abbr: 'RED', shirt: '#d0142f', shorts: '#121212', socks: '#d0142f', num: '#ffffff', label: '#ffffff' },
};
const GK = {
  IRB: { shirt: '#ff8a1f', shorts: '#1b1b1b', socks: '#ff8a1f', num: '#1b1b1b', glove: '#ffffff' },
  ASH: { shirt: '#b8f000', shorts: '#1b1b1b', socks: '#b8f000', num: '#1b1b1b', glove: '#ffffff' },
  GRP: { shirt: '#ff3ea5', shorts: '#ff3ea5', socks: '#ff3ea5', num: '#ffffff', glove: '#ffffff' },
  RED: { shirt: '#f2e500', shorts: '#1b1b1b', socks: '#f2e500', num: '#1b1b1b', glove: '#1b1b1b' },
};
const LIME = '#e8ff3a', INK = '#0b0f1a';

// ---------------------------------------------------------------- stadium
const SLOPE = Math.atan(0.55), CS = Math.cos(SLOPE), SN = Math.sin(SLOPE), TIER = 30.5;
const STANDS = [
  { o: [112.6, -35], u: [0, 1], v: [1, 0], len: 138 },   // behind the goal being attacked
  { o: [-6, 76.6], u: [1, 0], v: [0, 1], len: 117 },     // far side
  { o: [-6, -8.6], u: [1, 0], v: [0, -1], len: 117 },    // near side
];
const crowd = [[], [], []];
(function buildCrowd() {
  const r = rng(42);
  STANDS.forEach((st, si) => {
    for (let v = 0.45; v < TIER; v += 0.92) {
      for (let u = 0; u < st.len; u += 0.72) {
        if (r() < 0.1) continue;
        const uu = u + (r() - 0.5) * 0.3, vv = v + (r() - 0.5) * 0.15;
        const x = st.o[0] + st.u[0] * uu + st.v[0] * vv * CS;
        const y = st.o[1] + st.u[1] * uu + st.v[1] * vv * CS;
        const z = 1.5 + vv * SN;
        const k = r();
        crowd[si].push({ x, y, z, kind: k < 0.24 ? 2 : (k < 0.32 ? 1 : 0), shade: (r() * 5) | 0, ph: r() * 6.283, home: r() < 0.72, id: si * 100000 + crowd[si].length });
      }
    }
  });
})();
function standGeom(st) {
  const P = (u, v, z) => [st.o[0] + st.u[0] * u + st.v[0] * v, st.o[1] + st.u[1] * u + st.v[1] * v, z];
  const L = st.len, top = TIER * CS, ztop = 1.5 + TIER * SN;
  return {
    wall: [P(0, 0, 0), P(L, 0, 0), P(L, 0, 1.5), P(0, 0, 1.5)],
    tier: [P(0, 0, 1.5), P(L, 0, 1.5), P(L, top, ztop), P(0, top, ztop)],
    back: [P(0, top, ztop), P(L, top, ztop), P(L, top + 3, 27.5), P(0, top + 3, 27.5)],
    roof: [P(0, 9, 25.2), P(L, 9, 25.2), P(L, top + 3, 27.5), P(0, top + 3, 27.5)],
    fascia: [P(0, 9, 24.4), P(L, 9, 24.4), P(L, 9, 25.3), P(0, 9, 25.3)],
    lights: Array.from({ length: Math.floor(L / 3.4) }, (_, i) => P(1.5 + i * 3.4, 9.2, 24.9)),
    center: P(L / 2, top / 2, 8),
  };
}
const SG = STANDS.map(standGeom);

let boardTex = null;
function makeBoardTex() {
  const t = document.createElement('canvas'); t.width = 4096; t.height = 96; const g = t.getContext('2d');
  const msgs = [['NOVA LEAGUE', '#0d2b6b', '#ffffff'], ['MATCHWEEK 12', LIME, INK], ['GOAL OF THE WEEK', '#c8102e', '#ffffff'], ['NOVA LEAGUE', '#101318', LIME]];
  for (let i = 0; i < 8; i++) {
    const m = msgs[i % 4]; g.fillStyle = m[1]; g.fillRect(i * 512, 0, 512, 96);
    g.fillStyle = m[2]; g.font = '900 50px "Inter Display"'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(m[0], i * 512 + 256, 50);
    g.fillStyle = 'rgba(255,255,255,0.10)'; g.fillRect(i * 512, 0, 512, 10);
  }
  return t;
}
const BOARDS = [
  { a: [2, 71.5], b: [103, 71.5] },   // far touchline
  { a: [109, 65], b: [109, 3] },      // behind goal (runs right-to-left in y so text reads correctly)
];

// ---------------------------------------------------------------- pitch lines
const LINEQ = [];
(function buildLines() {
  const w = 0.12;
  const seg = (a, b) => {
    const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy), nx = -dy / l * w / 2, ny = dx / l * w / 2;
    LINEQ.push([[a[0] + nx, a[1] + ny, 0.01], [b[0] + nx, b[1] + ny, 0.01], [b[0] - nx, b[1] - ny, 0.01], [a[0] - nx, a[1] - ny, 0.01]]);
  };
  const arc = (cx, cy, r, a0, a1, n) => { for (let i = 0; i < n; i++) { const t0 = lerp(a0, a1, i / n), t1 = lerp(a0, a1, (i + 1) / n); seg([cx + r * Math.cos(t0), cy + r * Math.sin(t0)], [cx + r * Math.cos(t1), cy + r * Math.sin(t1)]); } };
  const spot = (cx, cy) => { const p = []; for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2; p.push([cx + 0.16 * Math.cos(a), cy + 0.16 * Math.sin(a), 0.01]); } LINEQ.push(p); };
  seg([0, 0], [105, 0]); seg([105, 0], [105, 68]); seg([105, 68], [0, 68]); seg([0, 68], [0, 0]);
  seg([52.5, 0], [52.5, 68]); arc(52.5, 34, 9.15, 0, Math.PI * 2, 64); spot(52.5, 34);
  for (const e of [{ x: 105, s: -1 }, { x: 0, s: 1 }]) {
    const X = v => e.x + e.s * v;
    seg([X(0), 13.84], [X(16.5), 13.84]); seg([X(16.5), 13.84], [X(16.5), 54.16]); seg([X(16.5), 54.16], [X(0), 54.16]);
    seg([X(0), 24.84], [X(5.5), 24.84]); seg([X(5.5), 24.84], [X(5.5), 43.16]); seg([X(5.5), 43.16], [X(0), 43.16]);
    spot(X(11), 34);
    const a = Math.acos(5.5 / 9.15);
    if (e.s < 0) arc(94, 34, 9.15, Math.PI - a, Math.PI + a, 20); else arc(11, 34, 9.15, -a, a, 20);
  }
  arc(0, 0, 1, 0, Math.PI / 2, 6); arc(105, 0, 1, Math.PI / 2, Math.PI, 6); arc(105, 68, 1, Math.PI, 1.5 * Math.PI, 6); arc(0, 68, 1, 1.5 * Math.PI, 2 * Math.PI, 6);
})();

// ---------------------------------------------------------------- goal + net
const G = { x: 105, y0: 30.34, y1: 37.66, h: 2.44, d: 2.0, bh: 2.15 };
const NETS = {
  back: { nu: 30, nv: 9, P: (u, v) => [G.x + G.d, lerp(G.y0, G.y1, u), G.bh * v], n: [1, 0, 0] },
  roof: { nu: 30, nv: 8, P: (u, v) => [G.x + G.d * v, lerp(G.y0, G.y1, u), lerp(G.h, G.bh, v)], n: [0, 0, 1] },
  sideL: { nu: 8, nv: 10, P: (u, v) => [G.x + G.d * u, G.y0, v * lerp(G.h, G.bh, u)], n: [0, -1, 0] },
  sideR: { nu: 8, nv: 10, P: (u, v) => [G.x + G.d * u, G.y1, v * lerp(G.h, G.bh, u)], n: [0, 1, 0] },
};
function netEnv(clip, t) {
  const u = t - clip.net.tg; if (u < 0) return 0;
  return Math.sin(Math.min(1, u / 0.1) * Math.PI / 2) * Math.exp(-Math.max(0, u - 0.1) * 3.2) * (1 + 0.3 * Math.sin(u * 28) * Math.exp(-u * 2));
}
function drawNetPlane(g, c, pl, clip, t) {
  const amp = netEnv(clip, t) * clip.net.A, hit = clip.net.hit;
  const grid = []; let zs = 0, cnt = 0;
  for (let i = 0; i <= pl.nu; i++) {
    grid[i] = [];
    for (let j = 0; j <= pl.nv; j++) {
      const u = i / pl.nu, v = j / pl.nv; let p = pl.P(u, v);
      if (amp > 0.001) {
        const dd = (p[0] - hit[0]) ** 2 + (p[1] - hit[1]) ** 2 + (p[2] - hit[2]) ** 2;
        const w = Math.exp(-dd / (2 * 0.6 * 0.6)) * Math.sin(Math.PI * u) * Math.sin(Math.PI * v);
        p = add(p, mul(pl.n, amp * w));
      }
      const q = toCam(c, p);
      if (q[2] > 0.4) { grid[i][j] = projC(c, q); zs += q[2]; cnt++; } else grid[i][j] = null;
    }
  }
  const zm = zs / Math.max(1, cnt);
  g.lineWidth = Math.max(0.6, c.F * 0.02 / zm); g.strokeStyle = 'rgba(232,238,245,0.45)';
  g.beginPath();
  for (let i = 0; i <= pl.nu; i++) { let st = false; for (let j = 0; j <= pl.nv; j++) { const s = grid[i][j]; if (!s) { st = false; continue; } if (!st) { g.moveTo(s[0], s[1]); st = true; } else g.lineTo(s[0], s[1]); } }
  for (let j = 0; j <= pl.nv; j++) { let st = false; for (let i = 0; i <= pl.nu; i++) { const s = grid[i][j]; if (!s) { st = false; continue; } if (!st) { g.moveTo(s[0], s[1]); st = true; } else g.lineTo(s[0], s[1]); } }
  g.stroke();
}
function drawGoal(g, c, clip, t, ballInside) {
  drawNetPlane(g, c, NETS.back, clip, t);
  if (ballInside) ballInside();
  drawNetPlane(g, c, NETS.sideL, clip, t);
  drawNetPlane(g, c, NETS.sideR, clip, t);
  drawNetPlane(g, c, NETS.roof, clip, t);
  g.lineCap = 'round';
  g.strokeStyle = 'rgba(200,205,212,0.8)';
  for (const y of [G.y0, G.y1]) { segWorld(g, c, [G.x + G.d, y, 0], [G.x + G.d, y, G.bh], 0.05); segWorld(g, c, [G.x, y, G.h], [G.x + G.d, y, G.bh], 0.05); segWorld(g, c, [G.x, y, 0.02], [G.x + G.d, y, 0.02], 0.05); }
  segWorld(g, c, [G.x + G.d, G.y0, G.bh], [G.x + G.d, G.y1, G.bh], 0.05);
  g.strokeStyle = 'rgba(0,0,0,0.25)';
  segWorld(g, c, [G.x, G.y0, 0], [G.x, G.y0, G.h], 0.15); segWorld(g, c, [G.x, G.y1, 0], [G.x, G.y1, G.h], 0.15); segWorld(g, c, [G.x, G.y0, G.h], [G.x, G.y1, G.h], 0.15);
  g.strokeStyle = '#f7f7f5';
  segWorld(g, c, [G.x, G.y0, 0], [G.x, G.y0, G.h], 0.12, 1.5); segWorld(g, c, [G.x, G.y1, 0], [G.x, G.y1, G.h], 0.12, 1.5); segWorld(g, c, [G.x, G.y0, G.h], [G.x, G.y1, G.h], 0.12, 1.5);
}

// ---------------------------------------------------------------- players
function P(team, num, skin, hair, keys, pose = {}, extra = {}) { return Object.assign({ team, num, skin: SKIN[skin], hair: HAIR[hair], keys, pose }, extra); }
function buildPlayer(o) {
  const p = Object.assign({}, o);
  p.pos = track(o.keys);
  const pt = (name, def) => o.pose[name] ? track(o.pose[name], 'smooth') : () => [def];
  p.lift = pt('lift', 0); p.rot = pt('rot', 0); p.arms = pt('arms', 0); p.kick = pt('kick', 0);
  const t0 = o.keys[0][0] - 1, t1 = o.keys[o.keys.length - 1][0] + 4;
  p.tab = []; p.t0 = t0; let d = 0, prev = p.pos(t0);
  for (let t = t0; t <= t1 + 1e-9; t += 1 / 240) { const q = p.pos(t); d += Math.hypot(q[0] - prev[0], q[1] - prev[1]); prev = q; p.tab.push(d); }
  p.dist = t => { const i = clamp((t - p.t0) * 240, 0, p.tab.length - 1), i0 = Math.floor(i), f = i - i0; return lerp(p.tab[i0], p.tab[Math.min(i0 + 1, p.tab.length - 1)], f); };
  p.vel = t => { const a = p.pos(t - 0.04), b = p.pos(t + 0.04); return [(b[0] - a[0]) / 0.08, (b[1] - a[1]) / 0.08]; };
  return p;
}
function kitFor(clip, team) {
  if (team === 'A') return TEAMS[clip.att];
  if (team === 'D') return TEAMS[clip.def];
  return GK[clip.def];
}

function drawPlayer(g, c, pl, t, clip, ballPos) {
  const [x, y] = pl.pos(t);
  const q = toCam(c, [x, y, 0]); if (q[2] < 1.2) return;
  const s0 = projC(c, q), sc = c.F / q[2];
  if (s0[0] < -300 || s0[0] > W + 300 || s0[1] < -200 || s0[1] > H + 600) return;
  const kit = kitFor(clip, pl.team);
  const v = pl.vel(t), sp = Math.hypot(v[0], v[1]);
  let dir;
  if (sp > 0.7) dir = [v[0] / sp, v[1] / sp];
  else { const lk = pl.look || [ballPos[0], ballPos[1]]; const dx = lk[0] - x, dy = lk[1] - y, l = Math.hypot(dx, dy) || 1; dir = [dx / l, dy / l]; }
  const side = dir[0] * c.right[0] + dir[1] * c.right[1];
  const fl = Math.hypot(c.fwd[0], c.fwd[1]) || 1;
  const toward = -(dir[0] * c.fwd[0] + dir[1] * c.fwd[1]) / fl;
  const run = clamp(sp / 7.5, 0, 1);
  const phase = pl.dist(t) * Math.PI * 2 / 1.9;
  const lift = pl.lift(t)[0], rotMag = pl.rot(t)[0], arms = pl.arms(t)[0], kick = pl.kick(t)[0];
  let rot = 0;
  if (Math.abs(rotMag) > 1e-4) { const hd = pl.dir || [0, 1]; const sg = Math.sign(hd[0] * c.right[0] + hd[1] * c.right[1]) || 1; rot = rotMag * sg; }
  g.save();
  g.translate(s0[0], s0[1]); g.scale(sc, sc);
  g.translate(0, -lift);
  g.translate(0, -0.95); g.rotate(rot); g.translate(0, 0.95);
  figure(g, kit, { phase, run, side, toward, arms, kick, sc, num: pl.num, skin: pl.skin, hair: pl.hair, gk: pl.team === 'G' });
  g.restore();
}

function figure(g, k, o) {
  const sa = Math.min(1, Math.abs(o.side) * 1.15), sgn = o.side >= 0 ? 1 : -1;
  const wf = 0.74 + 0.26 * (1 - sa);
  const lean = o.run * 0.1 * sgn * sa;
  const hipY = -0.95, shY = -1.47;
  const leg = (off, po) => {
    const sw = Math.sin(o.phase + po), cw = Math.cos(o.phase + po);
    const hx = off * wf, hy = hipY;
    const st = o.run;
    const fx = hx + sgn * sa * sw * 0.44 * st + off * 0.06;
    const fy = -Math.max(0, cw) * (0.12 + 0.2 * (1 - sa)) * st * 1.5;
    const kx = (hx + fx) / 2 + sgn * sa * 0.11 * st * (0.4 + 0.6 * Math.max(0, cw)) + off * 0.03;
    const ky = (hy + fy) / 2 - 0.02 - 0.06 * Math.max(0, cw) * st;
    return { hx, hy, kx, ky, fx, fy };
  };
  const L = leg(-0.1, 0), R = leg(0.1, Math.PI);
  if (o.kick > 0) {
    const kk = o.kick, ks = sa > 0.25 ? sgn : 1;
    R.fx = lerp(R.fx, 0.1 * wf + ks * 0.62, kk); R.fy = lerp(R.fy, -0.5, kk);
    R.kx = lerp(R.kx, 0.1 * wf + ks * 0.34, kk); R.ky = lerp(R.ky, -0.68, kk);
    L.fx = lerp(L.fx, -0.08 * wf - ks * 0.12, kk); L.fy = lerp(L.fy, 0, kk);
  }
  const limb = (a, b, c2, col1, col2, w) => {
    g.strokeStyle = col1; g.lineWidth = w; g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke();
    g.strokeStyle = col2; g.lineWidth = w * 0.98; g.beginPath(); g.moveTo(b[0], b[1]); g.lineTo(c2[0], c2[1]); g.stroke();
  };
  g.lineCap = 'round'; g.lineJoin = 'round';
  // legs: thigh skin, sock below knee, boot
  for (const lg of [L, R]) {
    limb([lg.hx, lg.hy], [lg.kx, lg.ky], [lg.fx, lg.fy], o.skin, k.socks, 0.13);
    g.fillStyle = '#121212'; g.beginPath(); g.ellipse(lg.fx + sgn * sa * 0.05, lg.fy - 0.03, 0.09, 0.05, 0, 0, Math.PI * 2); g.fill();
  }
  // shorts
  g.fillStyle = k.shorts;
  g.beginPath(); g.moveTo(-0.2 * wf, -1.0); g.lineTo(0.2 * wf, -1.0); g.lineTo(0.22 * wf, -0.76); g.lineTo(0.02, -0.74); g.lineTo(-0.02, -0.74); g.lineTo(-0.22 * wf, -0.76); g.closePath(); g.fill();
  // torso
  g.save(); g.translate(lean * 0.6, 0);
  const tg = g.createLinearGradient(0, shY, 0, -0.95);
  tg.addColorStop(0, k.shirt); tg.addColorStop(1, shade(k.shirt, -0.18));
  g.fillStyle = tg; g.strokeStyle = tg; g.lineWidth = 0.07;
  g.beginPath(); g.moveTo(-0.24 * wf, shY); g.lineTo(0.24 * wf, shY); g.lineTo(0.19 * wf, -0.97); g.lineTo(-0.19 * wf, -0.97); g.closePath(); g.fill(); g.stroke();
  // arms
  const shL = [-0.22 * wf, shY + 0.05], shR = [0.22 * wf, shY + 0.05];
  const hand = (sh, side, po) => {
    const sw = Math.sin(o.phase + po);
    const swing = [sh[0] * 1.15 - sgn * sa * sw * 0.32 * o.run, shY + 0.6 - 0.1 * o.run - Math.abs(sw) * 0.06 * o.run];
    const out = [sh[0] + side * 0.62, shY + 0.02];
    const up = [sh[0] * 1.2 + side * 0.12, shY - 0.6];
    let hp;
    if (o.arms < 0.5) { const f = o.arms * 2; hp = [lerp(swing[0], out[0], f), lerp(swing[1], out[1], f)]; }
    else { const f = (o.arms - 0.5) * 2; hp = [lerp(out[0], up[0], f), lerp(out[1], up[1], f)]; }
    const el = [(sh[0] + hp[0]) / 2 + side * 0.07, (sh[1] + hp[1]) / 2 + 0.02];
    return { el, hp };
  };
  const aL = hand(shL, -1, Math.PI), aR = hand(shR, 1, 0);
  for (const [sh, a] of [[shL, aL], [shR, aR]]) {
    limb(sh, a.el, a.hp, k.shirt, o.skin, 0.1);
    g.fillStyle = o.gk ? k.glove : o.skin; g.beginPath(); g.arc(a.hp[0], a.hp[1], o.gk ? 0.065 : 0.05, 0, Math.PI * 2); g.fill();
  }
  // number on the back
  if (o.toward < -0.2 && o.sc * 0.26 > 6) {
    g.save(); g.scale(1 / o.sc, 1 / o.sc);
    g.fillStyle = k.num; g.font = `900 ${0.27 * o.sc}px "Inter Display"`; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.globalAlpha = clamp((-o.toward - 0.2) * 3, 0, 1);
    g.fillText(String(o.num), 0, -1.2 * o.sc);
    g.restore();
  }
  // head
  const hx = lean, hy = -1.66, hr = 0.115;
  g.fillStyle = o.skin; g.fillRect(hx - 0.045, -1.56, 0.09, 0.08);
  g.beginPath(); g.arc(hx, hy, hr, 0, Math.PI * 2); g.fill();
  g.save(); g.beginPath(); g.arc(hx, hy, hr + 0.002, 0, Math.PI * 2); g.clip();
  g.fillStyle = o.hair;
  if (o.toward < -0.1) g.fillRect(hx - hr, hy - hr, hr * 2, hr * 1.55);
  else if (sa > 0.6) { g.beginPath(); g.arc(hx - sgn * 0.03, hy - 0.04, hr, 0, Math.PI * 2); g.fill(); }
  else g.fillRect(hx - hr, hy - hr, hr * 2, hr * 0.8);
  g.restore();
  g.restore();
}
function shade(hex, f) {
  const n = parseInt(hex.slice(1), 16); let r = n >> 16, gg = (n >> 8) & 255, b = n & 255;
  if (f < 0) { r *= 1 + f; gg *= 1 + f; b *= 1 + f; } else { r += (255 - r) * f; gg += (255 - gg) * f; b += (255 - b) * f; }
  return `rgb(${r | 0},${gg | 0},${b | 0})`;
}

// ---------------------------------------------------------------- ball
function buildBall(segs, players) {
  const fns = [];
  segs.forEach((sg, i) => {
    let f;
    const prevAt = tt => fns[i - 1](tt);
    if (sg.type === 'still') f = () => sg.p;
    else if (sg.type === 'track') { const tr = track(sg.keys); f = tt => tr(tt); }
    else if (sg.type === 'roll') {
      const p0 = sg.p0 || prevAt(sg.t0);
      f = tt => { const u = clamp((tt - sg.t0) / (sg.t1 - sg.t0), 0, 1), s = 1 - Math.pow(1 - u, 1.8) * (1 - u * 0) ; const ss = lerp(u, s, 0.6); return [lerp(p0[0], sg.p1[0], ss), lerp(p0[1], sg.p1[1], ss), 0.11]; };
    } else if (sg.type === 'fly') {
      const p0 = sg.p0 || prevAt(sg.t0), p1 = sg.p1;
      const dx = p1[0] - p0[0], dy = p1[1] - p0[1], L = Math.hypot(dx, dy) || 1, rx = dy / L, ry = -dx / L;
      const cu = sg.curve || 0, cx = (p0[0] + p1[0]) / 2 + rx * cu * 2, cy = (p0[1] + p1[1]) / 2 + ry * cu * 2;
      const drag = sg.drag ?? 0.2;
      f = tt => {
        const u = clamp((tt - sg.t0) / (sg.t1 - sg.t0), 0, 1), s = u + drag * u * (1 - u);
        const a = (1 - s) * (1 - s), b = 2 * (1 - s) * s, c2 = s * s;
        return [a * p0[0] + b * cx + c2 * p1[0], a * p0[1] + b * cy + c2 * p1[1], p0[2] + (p1[2] - p0[2]) * s + 4 * sg.h * s * (1 - s)];
      };
    } else if (sg.type === 'dribble') {
      const pl = players[sg.player], rate = sg.rate || 2.0;
      f = tt => {
        const p = pl.pos(tt), v = pl.vel(tt), sp = Math.hypot(v[0], v[1]) || 1;
        const tau = ((rate * (tt - sg.t1)) % 1 + 1) % 1;
        const d = 0.35 + 0.75 * Math.sin(Math.PI * tau) * clamp(sp / 5, 0.3, 1);
        return [p[0] + v[0] / sp * d, p[1] + v[1] / sp * d, 0.11 + 0.05 * Math.sin(Math.PI * tau)];
      };
    }
    fns.push(f);
  });
  return tt => {
    for (let i = 0; i < segs.length; i++) if (tt < segs[i].t1 || i === segs.length - 1) return fns[i](tt);
  };
}
function drawBall(g, c, ball, t) {
  const p = ball(t);
  const q = toCam(c, p); if (q[2] < 0.6) return;
  const s = projC(c, q), r = Math.max(2.4, c.F * 0.115 / q[2]);
  // motion streak
  const pb = ball(t - 0.05), qb = toCam(c, pb);
  const spd = Math.hypot(p[0] - pb[0], p[1] - pb[1], p[2] - pb[2]) / 0.05;
  if (spd > 9 && qb[2] > 0.6) {
    const sb = projC(c, qb);
    const gr = g.createLinearGradient(s[0], s[1], sb[0], sb[1]);
    gr.addColorStop(0, 'rgba(255,255,255,0.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    g.strokeStyle = gr; g.lineCap = 'round'; g.lineWidth = r * 1.7;
    g.beginPath(); g.moveTo(s[0], s[1]); g.lineTo(sb[0], sb[1]); g.stroke();
  }
  const gr = g.createRadialGradient(s[0] - r * 0.35, s[1] - r * 0.4, r * 0.1, s[0], s[1], r);
  gr.addColorStop(0, '#ffffff'); gr.addColorStop(0.65, '#e4e7ec'); gr.addColorStop(1, '#8d939c');
  g.fillStyle = gr; g.beginPath(); g.arc(s[0], s[1], r, 0, Math.PI * 2); g.fill();
  if (r > 5) {
    const spin = (p[0] + p[1]) * 1.7;
    g.fillStyle = 'rgba(25,28,36,0.85)';
    for (let i = 0; i < 3; i++) {
      const a = spin + i * 2.094, d = r * 0.48, px = s[0] + Math.cos(a) * d, py = s[1] + Math.sin(a) * d * 0.85;
      g.beginPath(); for (let k = 0; k < 5; k++) { const b = a + k * 1.2566; const qx = px + Math.cos(b) * r * 0.22, qy = py + Math.sin(b) * r * 0.22; k ? g.lineTo(qx, qy) : g.moveTo(qx, qy); } g.closePath(); g.fill();
    }
    g.beginPath(); g.arc(s[0], s[1], r * 0.2, 0, Math.PI * 2); g.fill();
  }
}

// ---------------------------------------------------------------- clips
const C4 = {
  id: 'C4', rank: 4, title: 'FREE KICK', att: 'VAL', def: 'IRB', scoreBefore: [1, 1], scoreAfter: [2, 1], minute: "88'",
  scorer: { num: 10, name: 'TOMÁS VELLA' }, goalT: 2.25, dur: 4.4,
  net: { hit: [107, 31.1, 1.95], tg: 2.33, A: 0.5 },
  events: [{ t: 0.3, type: 'whistle' }],
  players: [
    P('A', 10, 2, 0, [[0, 79.6, 26.4], [0.95, 79.6, 26.4], [1.25, 80.9, 27.2], [1.5, 81.8, 27.85], [1.75, 82.9, 28.5], [2.3, 84.0, 28.9], [2.55, 84.6, 28.4], [4.4, 90.6, 21.6]],
      { kick: [[1.36, 0], [1.5, 1], [1.72, 0]], arms: [[2.5, 0], [2.8, 0.5], [4, 0.5]] }, { look: [105, 34] }),
    P('A', 9, 4, 1, [[0, 93.5, 36.5], [1.5, 93.6, 36.3], [2.3, 96.2, 35.4], [2.7, 96.6, 34.8], [4, 93.5, 30]], { arms: [[2.5, 0], [2.8, 1], [4, 1]] }),
    P('A', 5, 1, 2, [[0, 94.2, 40.6], [1.5, 94.4, 40.4], [2.3, 96.8, 39.6], [4, 95, 36]]),
    P('A', 7, 0, 3, [[0, 92.0, 25.4], [1.5, 92.3, 25.6], [2.3, 95.0, 27.0], [4, 92.5, 26]]),
    P('D', 4, 3, 0, [[0, 91.25, 28.76], [4, 91.25, 28.76]], { lift: [[1.5, 0], [1.68, 0.5], [1.9, 0]] }, { look: [82, 28] }),
    P('D', 6, 1, 1, [[0, 91.10, 29.34], [4, 91.10, 29.34]], { lift: [[1.52, 0], [1.7, 0.48], [1.92, 0]] }, { look: [82, 28] }),
    P('D', 8, 5, 0, [[0, 90.95, 29.92], [4, 90.95, 29.92]], { lift: [[1.5, 0], [1.69, 0.52], [1.9, 0]] }, { look: [82, 28] }),
    P('D', 14, 2, 4, [[0, 90.80, 30.50], [4, 90.80, 30.50]], { lift: [[1.53, 0], [1.71, 0.46], [1.93, 0]] }, { look: [82, 28] }),
    P('D', 3, 4, 0, [[0, 95.2, 37.3], [1.5, 95.3, 37.1], [2.3, 97.0, 36.3], [4, 96.5, 35.5]]),
    P('D', 5, 0, 2, [[0, 95.9, 41.1], [1.5, 96.0, 40.9], [2.3, 97.6, 40.3], [4, 97, 39]]),
    P('D', 2, 3, 1, [[0, 93.1, 24.6], [1.5, 93.3, 24.8], [2.3, 95.8, 26.1], [4, 95, 26]]),
    P('G', 1, 1, 0, [[0, 104.0, 34.4], [1.6, 104.1, 33.9], [1.85, 104.1, 33.6], [2.2, 104.4, 32.4], [4, 104.4, 32.4]],
      { lift: [[1.85, 0], [2.12, 0.55], [2.35, 0.4], [2.62, -0.72]], rot: [[1.85, 0], [2.15, 1.25], [2.62, 1.52]], arms: [[1.8, 0], [1.98, 1]] }, { dir: [0, -1], look: [82, 28] }),
  ],
  ball: [
    { type: 'still', t0: -9, t1: 1.5, p: [82, 28, 0.11] },
    { type: 'fly', t0: 1.5, t1: 2.25, p1: [105, 31.0, 2.12], h: 2.25, curve: 1.1, drag: 0.3 },
    { type: 'track', t0: 2.25, t1: 99, keys: [[2.25, 105, 31.0, 2.12], [2.36, 106.55, 31.1, 1.98], [2.45, 106.75, 31.15, 1.85], [2.75, 106.6, 31.2, 0.11], [2.88, 106.5, 31.25, 0.3], [3.0, 106.45, 31.3, 0.11], [4, 106.3, 31.4, 0.11]] },
  ],
  camKeys: [[0, 66.5, 22.5, 5.8, 95, 31.5, 1.0, 2300], [1.45, 68.3, 23.2, 5.5, 96, 31.5, 1.0, 2350], [2.25, 72.5, 25, 5.2, 103.5, 31.5, 1.6, 2500], [2.9, 73.5, 25.5, 5.0, 101, 30.5, 1.3, 2300], [4.4, 73, 20.5, 5.5, 91.5, 24, 1.0, 2000]],
};

const C3 = {
  id: 'C3', rank: 3, title: 'THE CURLER', att: 'NGR', def: 'ASH', scoreBefore: [0, 0], scoreAfter: [1, 0], minute: "34'",
  scorer: { num: 7, name: 'JAYDEN OKORO' }, goalT: 2.55, dur: 4.7,
  net: { hit: [107, 31.0, 1.9], tg: 2.63, A: 0.5 },
  events: [],
  players: [
    P('A', 6, 3, 0, [[0, 74.0, 30.2], [0.25, 74.6, 30.6], [0.6, 75.6, 31.4], [2, 78.5, 33.5], [4.3, 82, 35]], { kick: [[0.12, 0], [0.25, 0.9], [0.42, 0]] }),
    P('A', 7, 4, 5, [[0, 80.4, 45.2], [0.6, 81.0, 43.6], [0.95, 81.6, 42.6], [1.35, 83.0, 41.7], [1.7, 83.5, 41.3], [1.95, 84.1, 41.0], [2.6, 85.0, 41.6], [3.3, 87.2, 44.6], [4.7, 89.6, 48.2]],
      { kick: [[1.56, 0], [1.7, 1], [1.92, 0]], arms: [[2.65, 0], [2.95, 0.5], [4.3, 0.5]] }),
    P('A', 9, 1, 2, [[0, 93.6, 34.2], [1.7, 94.2, 34.4], [2.4, 97.5, 34.9], [2.8, 98.2, 35.2], [4.3, 95, 38]], { arms: [[2.7, 0], [3.0, 1]] }),
    P('A', 11, 2, 1, [[0, 91.6, 25.4], [1.7, 92.2, 25.8], [2.4, 95.0, 27.3], [4.3, 93, 30]]),
    P('D', 4, 0, 3, [[0, 88.6, 38.4], [1.0, 87.4, 39.2], [1.7, 85.5, 40.1], [1.9, 85.2, 40.3], [4.3, 85.8, 40.0]], { kick: [[1.6, 0], [1.78, 0.85], [2.0, 0]] }),
    P('D', 5, 5, 0, [[0, 95.6, 35.6], [1.7, 95.8, 35.3], [2.5, 96.8, 34.4], [4.3, 96.5, 34.8]]),
    P('D', 3, 2, 1, [[0, 96.0, 30.6], [1.7, 96.2, 30.8], [2.5, 97.2, 31.2], [4.3, 97, 31.5]]),
    P('D', 2, 1, 4, [[0, 92.4, 27.0], [1.7, 92.8, 27.4], [2.5, 93.8, 28.6], [4.3, 94, 29]]),
    P('G', 1, 3, 0, [[0, 103.9, 34.6], [1.7, 103.9, 34.2], [2.05, 104.0, 33.7], [2.5, 104.4, 32.3], [4.3, 104.4, 32.3]],
      { lift: [[2.05, 0], [2.35, 0.6], [2.5, 0.5], [2.78, -0.72]], rot: [[2.05, 0], [2.4, 1.28], [2.8, 1.52]], arms: [[2.0, 0], [2.2, 1]] }, { dir: [0, -1] }),
  ],
  ball: [
    { type: 'still', t0: -9, t1: 0.25, p: [75.0, 31.0, 0.11] },
    { type: 'roll', t0: 0.25, t1: 0.95, p1: [82.0, 42.1] },
    { type: 'roll', t0: 0.95, t1: 1.38, p1: [83.5, 41.2] },
    { type: 'roll', t0: 1.38, t1: 1.7, p1: [83.95, 40.95] },
    { type: 'fly', t0: 1.7, t1: 2.55, p1: [105, 30.9, 2.08], h: 1.55, curve: 2.4, drag: 0.25 },
    { type: 'track', t0: 2.55, t1: 99, keys: [[2.55, 105, 30.9, 2.08], [2.65, 106.55, 31.1, 1.95], [2.74, 106.75, 31.2, 1.8], [3.02, 106.6, 31.3, 0.11], [3.15, 106.5, 31.35, 0.28], [3.27, 106.45, 31.4, 0.11], [4.3, 106.3, 31.5, 0.11]] },
  ],
  camKeys: [[0, 65, 47.5, 7.5, 85, 37.5, 0.6, 2050], [1.0, 66.5, 47.5, 7.2, 87.5, 37.5, 0.7, 2100], [1.7, 69, 46.5, 7.0, 91, 37, 0.9, 2150], [2.55, 74, 43.5, 6.2, 103.5, 32, 1.4, 2350], [3.2, 75, 44, 6.0, 97, 38.5, 1.2, 2150], [4.7, 74, 46.5, 6.2, 89.5, 46.5, 1.0, 2050]],
};

const C2 = {
  id: 'C2', rank: 2, title: 'SOLO RUN', att: 'SEA', def: 'GRP', scoreBefore: [2, 2], scoreAfter: [3, 2], minute: "79'",
  scorer: { num: 11, name: 'ELIAS NORDQVIST' }, goalT: 3.85, dur: 5.8, tOff: 0.35,
  net: { hit: [107, 35.3, 0.4], tg: 3.95, A: 0.4 },
  events: [],
  players: [
    P('A', 11, 0, 4, [[0, 70.0, 33.5], [0.55, 74.6, 33.2], [0.78, 76.2, 31.3], [1.1, 78.9, 30.1], [1.45, 82.0, 31.5], [1.68, 83.7, 34.0], [2.0, 86.6, 35.5], [2.25, 89.0, 35.0], [2.6, 92.4, 34.6], [2.95, 96.0, 34.1], [3.15, 97.8, 34.6], [3.35, 99.2, 36.6], [3.55, 100.6, 37.3], [3.9, 101.7, 37.0], [4.3, 102.3, 39.5], [5.5, 100.5, 45.5]],
      { lift: [[2.12, 0], [2.27, 0.42], [2.42, 0]], kick: [[3.45, 0], [3.55, 0.8], [3.72, 0]], arms: [[4.0, 0], [4.3, 1], [5.5, 1]] }),
    P('D', 6, 3, 0, [[0, 77.6, 33.6], [0.55, 76.6, 33.2], [0.8, 76.3, 32.6], [1.2, 76.6, 31.6], [2.4, 82.0, 32.6], [5.5, 90, 34]], { kick: [[0.62, 0], [0.76, 0.85], [0.95, 0]] }),
    P('D', 4, 5, 0, [[0, 87.2, 31.4], [1.2, 85.0, 32.0], [1.6, 84.3, 32.6], [1.9, 84.6, 33.8], [2.8, 87.5, 34.8], [5.5, 95, 36]], { kick: [[1.5, 0], [1.66, 0.85], [1.85, 0]] }),
    P('D', 5, 2, 1, [[0, 93.4, 37.6], [1.5, 91.6, 36.4], [1.95, 90.3, 35.4], [2.5, 88.7, 34.4], [5.5, 88.7, 34.4]],
      { lift: [[1.95, 0], [2.1, -0.68], [5.5, -0.72]], rot: [[1.95, 0], [2.12, 1.4], [5.5, 1.45]] }, { dir: [1, 0.6] }),
    P('A', 9, 4, 0, [[0, 91.5, 42.5], [2.0, 95, 42.2], [3.4, 98.6, 41.6], [5.5, 99, 44]], { arms: [[4.0, 0], [4.3, 1]] }),
    P('D', 3, 1, 2, [[0, 93.0, 44.3], [2.0, 96.0, 43.6], [3.4, 98.4, 42.6], [5.5, 99, 43]]),
    P('A', 7, 2, 3, [[0, 84.5, 24.0], [2.0, 90, 25.6], [3.4, 95.5, 28.2], [5.5, 97, 31]]),
    P('D', 2, 0, 1, [[0, 91.0, 27.0], [2.0, 93.6, 28.0], [3.4, 96.5, 29.8], [5.5, 97, 31]]),
    P('G', 1, 4, 0, [[0, 104.3, 34.2], [1.8, 103.0, 34.4], [2.6, 101.4, 34.8], [3.05, 99.9, 35.1], [3.3, 99.6, 35.0], [5.5, 99.6, 35.0]],
      { lift: [[3.05, 0], [3.25, -0.68], [5.5, -0.72]], rot: [[3.05, 0], [3.27, 1.42], [5.5, 1.48]], arms: [[2.8, 0], [3.05, 0.8]] }, { dir: [0, -1] }),
  ],
  ball: [
    { type: 'dribble', t0: -9, t1: 3.55, player: 0, rate: 2.2 },
    { type: 'fly', t0: 3.55, t1: 3.85, p1: [105, 35.4, 0.3], h: 0.12, curve: 0, drag: 0.1 },
    { type: 'track', t0: 3.85, t1: 99, keys: [[3.85, 105, 35.4, 0.3], [3.97, 106.6, 35.35, 0.35], [4.1, 106.75, 35.3, 0.11], [4.4, 106.6, 35.3, 0.11], [5.5, 106.5, 35.3, 0.11]] },
  ],
  camFn: (clip, t) => {
    const pl = clip.P[0];
    let sx = 0, sy = 0;
    for (let k = -6; k <= 6; k++) { const q = pl.pos(clamp(t + k * 0.06, -1, 3.75)); sx += q[0]; sy += q[1]; }
    const qx = sx / 13, qy = sy / 13;
    const g1 = smooth(inv(2.7, 3.85, t)), g2 = smooth(inv(4.2, 5.4, t));
    let tx = lerp(qx + 9, 103.2, g1), ty = lerp(lerp(qy, 34, 0.3), 35.2, g1), tz = 0.7;
    let px = lerp(qx - 15, 86.5, g1), py = lerp(lerp(qy, 34, 0.5) - 1.5, 32.5, g1), pz = lerp(8.5, 7.0, g1);
    tx = lerp(tx, 100.8, g2); ty = lerp(ty, 41.5, g2); px = lerp(px, 87.5, g2); py = lerp(py, 35, g2);
    return [px, py, pz, tx, ty, tz, lerp(lerp(1950, 2250, g1), 2050, g2)];
  },
};

const C1 = {
  id: 'C1', rank: 1, title: 'BICYCLE KICK', att: 'HAR', def: 'RED', scoreBefore: [1, 1], scoreAfter: [2, 1], minute: "90+3'",
  scorer: { num: 9, name: 'RAFA DELGADO' }, goalT: 2.2, dur: 3.3,
  net: { hit: [107, 35.9, 1.6], tg: 2.29, A: 0.5 },
  events: [],
  players: [
    P('A', 9, 2, 0, [[0, 95.0, 30.0], [1.0, 96.8, 31.8], [1.45, 97.6, 32.8], [1.6, 97.65, 32.95], [1.85, 97.7, 33.0], [2.3, 97.8, 33.1], [3.0, 97.8, 33.1], [3.5, 96.8, 31.5], [4.6, 94.5, 26.5]],
      { lift: [[1.45, 0], [1.62, 0.18], [1.85, 0.62], [2.04, 0.3], [2.2, -0.6], [2.75, -0.72], [3.05, 0]], rot: [[1.45, 0], [1.65, 0.95], [1.85, 2.55], [2.05, 2.05], [2.2, 1.57], [2.75, 1.57], [3.05, 0]],
        kick: [[1.72, 0], [1.85, 1], [2.0, 0.2]], arms: [[1.4, 0], [1.6, 0.5], [2.2, 0.5], [2.9, 0], [3.2, 0.5]] }, { dir: [1, 0], look: [95, 10] }),
    P('A', 7, 5, 0, [[0, 91.2, 7.0], [0.6, 93.6, 8.4], [0.85, 94.5, 9.0], [1.4, 95.4, 10.0], [2.3, 95.8, 10.6], [3.2, 96.5, 14], [4.6, 97, 22]], { kick: [[0.72, 0], [0.85, 1], [1.05, 0]], arms: [[2.4, 0], [2.7, 1]] }),
    P('D', 3, 1, 1, [[0, 95.6, 12.6], [0.85, 95.2, 10.7], [1.5, 95.4, 10.6], [4.6, 95.5, 11]], { kick: [[0.75, 0], [0.88, 0.8], [1.05, 0]] }),
    P('D', 4, 4, 0, [[0, 98.4, 30.8], [1.4, 98.5, 33.4], [2.0, 98.7, 33.6], [4.6, 99.0, 33.8]], { lift: [[1.62, 0], [1.8, 0.38], [2.0, 0]], arms: [[1.55, 0], [1.75, 0.9], [2.1, 0]] }),
    P('D', 5, 0, 2, [[0, 100.2, 36.6], [1.8, 100.8, 38.2], [4.6, 101, 38.5]]),
    P('D', 2, 3, 0, [[0, 97.0, 38.6], [1.8, 98.4, 36.9], [4.6, 98.6, 36.5]]),
    P('A', 10, 1, 3, [[0, 93.4, 37.6], [1.8, 96.4, 36.6], [3.0, 97, 36], [4.6, 96, 34]], { arms: [[2.4, 0], [2.7, 1]] }),
    P('A', 11, 4, 1, [[0, 92.4, 26.0], [1.8, 95.4, 28.4], [4.6, 95.6, 29]]),
    P('G', 1, 2, 0, [[0, 104.0, 32.6], [1.7, 104.1, 33.4], [1.95, 104.1, 33.6], [2.25, 104.3, 34.3], [4.6, 104.3, 34.3]],
      { lift: [[1.95, 0], [2.22, 0.32], [2.45, 0.2], [2.65, -0.72]], rot: [[1.95, 0], [2.22, 0.95], [2.65, 1.52]], arms: [[1.9, 0], [2.1, 1]] }, { dir: [0, 1], look: [97, 33] }),
  ],
  ball: [
    { type: 'dribble', t0: -9, t1: 0.85, player: 1, rate: 2.0 },
    { type: 'fly', t0: 0.85, t1: 1.85, p1: [97.75, 33.1, 2.25], h: 4.0, curve: -0.8, drag: 0.15 },
    { type: 'fly', t0: 1.85, t1: 2.2, p1: [105, 35.7, 1.7], h: 0.2, curve: 0, drag: 0.1 },
    { type: 'track', t0: 2.2, t1: 99, keys: [[2.2, 105, 35.7, 1.7], [2.3, 106.6, 35.85, 1.55], [2.4, 106.8, 35.9, 1.4], [2.68, 106.6, 35.9, 0.11], [2.8, 106.5, 35.9, 0.28], [2.92, 106.45, 35.9, 0.11], [4.6, 106.3, 35.9, 0.11]] },
  ],
  camKeys: [[0, 84, -14, 9, 94, 12, 0.6, 2000], [0.85, 85.5, -12.5, 8.8, 95.5, 19, 1.0, 2100], [1.45, 89, -10, 8.0, 99.2, 31.5, 1.5, 3200], [2.2, 90, -9.5, 7.8, 101, 33.5, 1.5, 3100], [3.3, 90, -9.5, 7.8, 99.8, 32.8, 1.2, 2800], [4.6, 89, -10, 8.2, 97, 28, 1.2, 2400]],
  replayKeys: [[1.2, 95.6, 22.6, 1.8, 98.2, 33.2, 1.7, 1900], [1.75, 95.9, 22.8, 1.8, 98.4, 33.3, 1.8, 2050], [2.05, 96.6, 23.0, 1.8, 101.5, 34.2, 1.7, 2000], [2.35, 97.0, 23.2, 1.9, 103.5, 35.2, 1.5, 1950], [3.3, 96.5, 23.0, 1.9, 99, 33.2, 1.2, 1800]],
};

const CL = { C1, C2, C3, C4 };
for (const k in CL) {
  const c = CL[k];
  c.P = c.players.map(buildPlayer);
  c.ballFn = buildBall(c.ball, c.P);
  if (c.camKeys) c.camTrack = track(c.camKeys);
  if (c.replayKeys) c.replayTrack = track(c.replayKeys);
  c.shotT = c.ball.filter(b => b.type === 'fly').slice(-1)[0].t0;
  c.excite = t => {
    let e = 0.28 + 0.3 * smooth(inv(c.shotT - 1.4, c.shotT, t));
    const u = t - c.goalT; if (u > 0) e = Math.max(e, Math.exp(-u * 0.3));
    return e;
  };
}

// ---------------------------------------------------------------- timeline
const SEG = [
  { type: 'hook', dur: 1.75, clip: 'C4' },
  { type: 'clip', clip: 'C4', dur: C4.dur },
  { type: 'clip', clip: 'C3', dur: C3.dur },
  { type: 'clip', clip: 'C2', dur: C2.dur - C2.tOff },
  { type: 'clip', clip: 'C1', dur: C1.dur },
  { type: 'replay', clip: 'C1', dur: 4.4, from: 1.2, speed: 0.45 },
  { type: 'outro', clip: 'C1', dur: 2.5 },
];
let acc = 0; for (const s of SEG) { s.start = acc; acc += s.dur; }
const TOTAL = acc;
function segAt(T) { for (let i = 0; i < SEG.length; i++) if (T < SEG[i].start + SEG[i].dur || i === SEG.length - 1) return { seg: SEG[i], i, u: T - SEG[i].start }; }

function clipCam(clip, t, replay) {
  let k;
  if (replay) k = clip.replayTrack(t);
  else if (clip.camFn) k = clip.camFn(clip, t);
  else k = clip.camTrack(t);
  let F = k[6];
  const c0 = makeCam([k[0], k[1], k[2]], [k[3], k[4], k[5]], F);
  const u = t - clip.goalT;
  if (u > 0 && !replay) {
    c0.F *= 1 + 0.07 * Math.exp(-u * 3.5) * smooth(Math.min(1, u / 0.08));
    const a = 16 * Math.exp(-u * 5);
    c0.shake = [a * Math.sin(u * 71), a * Math.cos(u * 53)];
  }
  return c0;
}
function hookCam(u) {
  const s = eIO(clamp(u / 1.75, 0, 1));
  return makeCam([lerp(62, 65, s), lerp(10, 16, s), lerp(14, 9, s)], [lerp(95, 95.5, s), lerp(33, 32, s), 0.8], lerp(1500, 1900, s));
}

// ---------------------------------------------------------------- scene
function drawScene(g, clip, t, c, T) {
  // sky / dark bowl
  const sky = g.createLinearGradient(0, 0, 0, H);
  sky.addColorStop(0, '#02040a'); sky.addColorStop(0.5, '#08101e'); sky.addColorStop(1, '#0c1626');
  g.fillStyle = sky; g.fillRect(0, 0, W, H);

  // stands far -> near
  const order = [0, 1, 2].map(i => ({ i, d: toCam(c, SG[i].center)[2] })).sort((a, b) => b.d - a.d);
  const ex = clip.excite(t);
  const pal = crowdPalette(clip);
  const fi = Math.floor(T * FPS);
  for (const { i } of order) {
    const sg = SG[i];
    if (toCam(c, sg.center)[2] < -30) continue;
    g.fillStyle = '#080b11'; g.beginPath(); if (polyPath(g, c, sg.back)) g.fill();
    g.fillStyle = '#111622'; g.beginPath(); if (polyPath(g, c, sg.tier)) g.fill();
    drawCrowd(g, c, crowd[i], pal, ex, t, fi);
    g.fillStyle = '#0c1018'; g.beginPath(); if (polyPath(g, c, sg.wall)) g.fill();
    g.fillStyle = '#0e131c'; g.beginPath(); if (polyPath(g, c, sg.roof)) g.fill();
    g.fillStyle = '#2a3140'; g.beginPath(); if (polyPath(g, c, sg.fascia)) g.fill();
    drawRoofLights(g, c, sg.lights);
  }

  // ground
  g.fillStyle = '#123020'; g.beginPath(); polyPath(g, c, [[-12, -8.6, 0], [112.6, -8.6, 0], [112.6, 76.6, 0], [-12, 76.6, 0]]); g.fill();
  for (const par of [0, 1]) {
    g.fillStyle = par ? '#2f8a43' : '#277a3a';
    g.beginPath();
    for (let i = -2; i < 22; i++) { if (((i % 2) + 2) % 2 !== par) continue; const x0 = i * 5.25, x1 = Math.min(112.6, x0 + 5.25); polyPath(g, c, [[x0, -6, 0], [x1, -6, 0], [x1, 74, 0], [x0, 74, 0]]); }
    g.fill();
  }
  g.fillStyle = 'rgba(255,255,255,0.035)'; g.beginPath();
  for (let j = 0; j < 12; j += 2) { const y0 = -6 + j * 6.8; polyPath(g, c, [[-10.5, y0, 0], [112.6, y0, 0], [112.6, y0 + 6.8, 0], [-10.5, y0 + 6.8, 0]]); }
  g.fill();
  g.fillStyle = 'rgba(246,248,244,0.9)'; g.beginPath(); for (const qd of LINEQ) polyPath(g, c, qd); g.fill();

  // boards
  if (!boardTex) boardTex = makeBoardTex();
  for (const b of BOARDS) drawBoard(g, c, b.a, b.b, 0.95, (T * 160) % 2048);

  // shadows
  const ball = clip.ballFn, bp = ball(t);
  g.fillStyle = 'rgba(0,0,0,0.13)'; g.beginPath();
  for (const pl of clip.P) {
    const [x, y] = pl.pos(t);
    for (const a of [0.785, 2.356, 3.927, 5.498]) groundEllipse(g, c, x + Math.cos(a) * 0.8, y + Math.sin(a) * 0.8, 0.85, 0.2, a);
  }
  g.fill();
  g.fillStyle = 'rgba(0,0,0,0.32)'; g.beginPath();
  for (const pl of clip.P) { const [x, y] = pl.pos(t); groundEllipse(g, c, x, y, 0.38, 0.3, 0); }
  g.fill();
  g.fillStyle = `rgba(0,0,0,${0.42 * clamp(1 - bp[2] / 7, 0.15, 1)})`; g.beginPath(); groundEllipse(g, c, bp[0], bp[1], 0.13, 0.13, 0); g.fill();

  // entities, far to near
  const ents = clip.P.map(pl => { const p = pl.pos(t); return { d: toCam(c, [p[0], p[1], 0.9])[2], f: () => drawPlayer(g, c, pl, t, clip, bp) }; });
  const inside = bp[0] > G.x + 0.05;
  ents.push({ d: toCam(c, [G.x + 1, 34, 1.1])[2], f: () => drawGoal(g, c, clip, t, inside ? () => drawBall(g, c, ball, t) : null) });
  if (!inside) ents.push({ d: toCam(c, bp)[2], f: () => drawBall(g, c, ball, t) });
  ents.sort((a, b) => b.d - a.d);
  for (const e of ents) e.f();
}

function groundEllipse(g, c, cx, cy, ax, ay, ang) {
  const pts = [], ca = Math.cos(ang), sa = Math.sin(ang);
  for (let i = 0; i < 14; i++) { const a = i / 14 * Math.PI * 2, ex = Math.cos(a) * ax, ey = Math.sin(a) * ay; pts.push([cx + ex * ca - ey * sa, cy + ex * sa + ey * ca, 0.015]); }
  polyPath(g, c, pts);
}

const palCache = {};
function crowdPalette(clip) {
  if (palCache[clip.id]) return palCache[clip.id];
  const dark = ['#1a1e26', '#242934', '#2e323b', '#383635', '#272c3b'];
  const light = ['#aeb2b9', '#cfc8ba', '#9ea7b5', '#c2c2c2', '#b7ab9a'];
  const mk = (arr, f) => arr.map(h => shade(h, f));
  const home = TEAMS[clip.att].shirt, away = TEAMS[clip.def].shirt;
  const p = {
    0: [mk(dark, 0), mk(dark, -0.25)],
    1: [mk(light, -0.15), mk(light, -0.4)],
    home: [[0, -0.1, -0.2, -0.3, -0.4].map(f => shade(home, f)), [0, -0.1, -0.2, -0.3, -0.4].map(f => shade(home, f - 0.25))],
    away: [[0, -0.1, -0.2, -0.3, -0.4].map(f => shade(away, f)), [0, -0.1, -0.2, -0.3, -0.4].map(f => shade(away, f - 0.25))],
  };
  palCache[clip.id] = p; return p;
}
function drawCrowd(g, c, pts, pal, ex, t, fi) {
  const F = c.F, px = c.pos[0], py = c.pos[1], pz = c.pos[2];
  const fw = c.fwd, rt = c.right, up = c.up, shx = c.shake[0], shy = c.shake[1];
  const jump = ex > 0.55 ? (ex - 0.55) * 0.55 : 0;
  const flashes = [];
  for (let i = 0; i < pts.length; i++) {
    const p = pts[i];
    const z = p.z + (jump ? jump * Math.max(0, Math.sin(t * 10 + p.ph)) : 0);
    const dx = p.x - px, dy = p.y - py, dz = z - pz;
    const qz = dx * fw[0] + dy * fw[1] + dz * fw[2]; if (qz < 2) continue;
    const sx = W / 2 + F * (dx * rt[0] + dy * rt[1] + dz * rt[2]) / qz + shx;
    if (sx < -8 || sx > W + 8) continue;
    const sy = H / 2 - F * (dx * up[0] + dy * up[1] + dz * up[2]) / qz + shy;
    if (sy < -8 || sy > H + 8) continue;
    const s = F / qz, w = Math.max(1, 0.46 * s), h = Math.max(1, 0.6 * s);
    const lit = (p.z < 7) ? 0 : 1;
    let col;
    if (p.kind === 2) col = (p.home ? pal.home : pal.away)[lit][p.shade];
    else col = pal[p.kind][lit][p.shade];
    g.fillStyle = col; g.fillRect(sx - w / 2, sy - h, w, h);
    if (s > 7) { g.fillStyle = '#9a7660'; g.fillRect(sx - w * 0.22, sy - h - 0.24 * s, w * 0.44, 0.24 * s); }
    if (ex > 0.62 && hash(fi, p.id) < 0.0016) flashes.push([sx, sy - h, s]);
  }
  if (flashes.length) {
    g.save(); g.globalCompositeOperation = 'lighter';
    for (const [x, y, s] of flashes) {
      const r = Math.max(5, s * 0.9);
      const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, 'rgba(255,255,255,0.95)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = gr; g.fillRect(x - r, y - r, r * 2, r * 2);
    }
    g.restore();
  }
}
function drawRoofLights(g, c, lights) {
  g.save(); g.globalCompositeOperation = 'lighter';
  for (const L of lights) {
    const s = proj(c, L); if (!s || s[2] < 12) continue;
    if (s[0] < -60 || s[0] > W + 60 || s[1] < -60 || s[1] > H + 60) continue;
    const k = c.F / s[2], r = clamp(k * 1.1, 4, 26);
    const gr = g.createRadialGradient(s[0], s[1], 0, s[0], s[1], r);
    gr.addColorStop(0, 'rgba(255,255,250,0.95)'); gr.addColorStop(0.18, 'rgba(235,242,255,0.55)'); gr.addColorStop(1, 'rgba(160,190,255,0)');
    g.fillStyle = gr; g.fillRect(s[0] - r, s[1] - r, r * 2, r * 2);
  }
  g.restore();
}
function drawBoard(g, c, a, b, h, scroll) {
  const len = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.ceil(len / 3), ppm = 96 / h;
  for (let i = 0; i < n; i++) {
    const s0 = i / n, s1 = (i + 1) / n;
    const P0 = [lerp(a[0], b[0], s0), lerp(a[1], b[1], s0), h], P1 = [lerp(a[0], b[0], s1), lerp(a[1], b[1], s1), h], P2 = [P0[0], P0[1], 0];
    const q0 = toCam(c, P0), q1 = toCam(c, P1), q2 = toCam(c, P2);
    if (q0[2] < 1 || q1[2] < 1 || q2[2] < 1) continue;
    const p0 = projC(c, q0), p1 = projC(c, q1), p2 = projC(c, q2);
    if (Math.max(p0[0], p1[0]) < -50 || Math.min(p0[0], p1[0]) > W + 50) continue;
    const sw = (s1 - s0) * len * ppm, tx = (scroll + s0 * len * ppm) % 2048;
    g.setTransform((p1[0] - p0[0]) / sw, (p1[1] - p0[1]) / sw, (p2[0] - p0[0]) / 96, (p2[1] - p0[1]) / 96, p0[0], p0[1]);
    g.drawImage(boardTex, tx, 0, sw, 96, 0, 0, sw + 1, 96);
  }
  g.setTransform(1, 0, 0, 1, 0, 0);
}

// ---------------------------------------------------------------- overlays
function txt(g, s, x, y, o = {}) {
  g.save();
  g.font = `${o.it ? 'italic ' : ''}${o.w || 900} ${o.size || 60}px ${o.f || '"Inter Display"'}`;
  g.textAlign = o.align || 'center'; g.textBaseline = o.base || 'alphabetic';
  g.letterSpacing = (o.ls || 0) + 'px';
  g.translate(x, y); if (o.scale) g.scale(o.scale, o.scale);
  g.globalAlpha *= (o.alpha ?? 1);
  if (o.shadow) { g.fillStyle = o.shadow; g.fillText(s, o.sx ?? 6, o.sy ?? 6); }
  if (o.stroke) { g.lineJoin = 'round'; g.lineWidth = o.sw || 8; g.strokeStyle = o.stroke; g.strokeText(s, 0, 0); }
  g.fillStyle = o.color || '#fff'; g.fillText(s, 0, 0);
  g.restore();
}
function measure(g, s, size, w = 900, ls = 0) { g.save(); g.font = `${w} ${size}px "Inter Display"`; g.letterSpacing = ls + 'px'; const m = g.measureText(s).width; g.restore(); return m; }

function scorebug(g, clip, t, alpha = 1) {
  const scored = t >= clip.goalT + 0.15;
  const sc = scored ? clip.scoreAfter : clip.scoreBefore;
  const A = TEAMS[clip.att], D = TEAMS[clip.def];
  const x = 60, y = 236, h = 76;
  g.save(); g.globalAlpha = alpha;
  // league badge
  g.fillStyle = LIME; g.beginPath(); g.roundRect(x, y, h, h, 14); g.fill();
  txt(g, 'NL', x + h / 2, y + 52, { size: 36, color: INK });
  // main
  let cx = x + h + 8;
  const wAbbr = 92, wScore = 128;
  const wMain = 10 + wAbbr + wScore + wAbbr + 10;
  g.fillStyle = 'rgba(10,14,24,0.92)'; g.beginPath(); g.roundRect(cx, y, wMain, h, 14); g.fill();
  g.fillStyle = A.shirt; g.fillRect(cx, y + 12, 7, h - 24);
  g.fillStyle = D.shirt; g.fillRect(cx + wMain - 7, y + 12, 7, h - 24);
  txt(g, A.abbr, cx + 10 + wAbbr / 2, y + 51, { size: 34, w: 800 });
  const pop = scored ? clamp(1 - (t - clip.goalT - 0.15) / 0.7, 0, 1) : 0;
  const sx = cx + 10 + wAbbr;
  g.fillStyle = pop > 0 ? LIME : '#ffffff';
  g.beginPath(); g.roundRect(sx + 6, y + 9, wScore - 12, h - 18, 10); g.fill();
  const bump = 1 + 0.25 * Math.sin(Math.min(1, pop * 1.4) * Math.PI) * (pop > 0 ? 1 : 0);
  txt(g, `${sc[0]} – ${sc[1]}`, sx + wScore / 2, y + 52, { size: 38, color: INK, scale: bump });
  txt(g, D.abbr, sx + wScore + wAbbr / 2, y + 51, { size: 34, w: 800 });
  // minute
  cx += wMain + 8;
  const wm = measure(g, clip.minute, 32, 800) + 34;
  g.fillStyle = 'rgba(10,14,24,0.92)'; g.beginPath(); g.roundRect(cx, y, wm, h, 14); g.fill();
  txt(g, clip.minute, cx + wm / 2, y + 50, { size: 32, w: 800, color: '#d9dee8' });
  g.restore();
}

function rankTag(g, clip, t) {
  if (t > 1.5) return;
  const a = inv(0, 0.24, t), out = inv(1.15, 1.5, t);
  const A = TEAMS[clip.att];
  const s = lerp(1.45, 1, eOutBack(a));
  const al = Math.min(1, a * 2) * (1 - out);
  const yy = 640 - out * 60;
  g.save(); g.globalAlpha = al;
  g.translate(540, yy); g.scale(s, s); g.translate(-540, -yy);
  txt(g, `#${clip.rank}`, 540, yy, { size: 300, color: '#ffffff', shadow: A.shirt === '#f3f3f3' ? '#1d2b4f' : A.shirt, sx: 12, sy: 12 });
  const label = clip.title, lw = measure(g, label, 78, 900, 4) + 90;
  g.save(); g.translate(540, yy + 95); g.transform(1, 0, -0.2, 1, 0, 0);
  g.fillStyle = A.shirt; g.fillRect(-lw / 2, -58, lw, 112);
  g.restore();
  txt(g, label, 540, yy + 122, { size: 78, color: A.label, ls: 4 });
  g.restore();
}

const CONF = (() => { const r = rng(9); return Array.from({ length: 150 }, () => ({ a: r() * Math.PI * 2, v: 500 + r() * 1300, rot: r() * 6, vr: (r() - 0.5) * 20, c: (r() * 4) | 0, w: 10 + r() * 10, h: 6 + r() * 6, up: 300 + r() * 700 })); })();
function goalBurst(g, clip, t) {
  const u = t - clip.goalT - 0.12; if (u < 0 || u > 1.05) return;
  const A = TEAMS[clip.att];
  if (clip.textY === undefined) {
    const gp = proj(clipCam(clip, clip.goalT + 0.12, false), [G.x, 34, 1.2]);
    const gy = gp ? gp[1] : 700;
    clip.textY = gy < 900 ? clamp(gy + 430, 980, 1120) : clamp(gy - 420, 560, 760);
  }
  const cx = 540, cy = clip.textY;
  if (u < 0.16) { g.fillStyle = `rgba(255,255,255,${0.55 * (1 - u / 0.16)})`; g.fillRect(0, 0, W, H); }
  // rays
  const ra = clamp(1 - u / 1.05, 0, 1) * Math.min(1, u / 0.1);
  g.save(); g.globalCompositeOperation = 'lighter'; g.globalAlpha = 0.28 * ra;
  g.translate(cx, cy); g.rotate(u * 0.6);
  for (let i = 0; i < 18; i++) { g.fillStyle = i % 2 ? A.shirt : '#ffffff'; g.beginPath(); g.moveTo(0, 0); const a0 = i / 18 * Math.PI * 2, a1 = a0 + 0.12; g.lineTo(Math.cos(a0) * 1500, Math.sin(a0) * 1500); g.lineTo(Math.cos(a1) * 1500, Math.sin(a1) * 1500); g.closePath(); g.fill(); }
  g.restore();
  // confetti
  const cols = [A.shirt, LIME, '#ffffff', A.shorts];
  g.save();
  for (const p of CONF) {
    const x = cx + Math.cos(p.a) * p.v * u, y = cy + Math.sin(p.a) * p.v * u * 0.8 - p.up * u + 1600 * u * u;
    g.save(); g.translate(x, y); g.rotate(p.rot + p.vr * u); g.globalAlpha = clamp(1.2 - u, 0, 1);
    g.fillStyle = cols[p.c]; g.fillRect(-p.w / 2, -p.h / 2, p.w, p.h); g.restore();
  }
  g.restore();
  // text
  const s = u < 0.2 ? lerp(2.3, 1, eOutBack(u / 0.2)) : (u > 0.8 ? lerp(1, 0.6, eInC(inv(0.8, 1.05, u))) : 1 + 0.02 * Math.sin(u * 20));
  const al = u > 0.8 ? 1 - inv(0.8, 1.05, u) : 1;
  txt(g, 'GOAL!', cx, cy + 90, { size: 260, it: true, scale: s, alpha: al, color: '#ffffff', stroke: A.shirt === '#f3f3f3' ? '#1d2b4f' : A.shirt, sw: 18, shadow: 'rgba(0,0,0,0.45)', sx: 10, sy: 14 });
}

function lowerThird(g, clip, u) {
  if (u < 0) return;
  const A = TEAMS[clip.att];
  const a = eOutC(inv(0, 0.32, u));
  const x = lerp(-900, 60, a), y = 1240, w = 820, h = 156;
  g.save();
  // GOAL tag
  g.fillStyle = LIME; g.beginPath(); g.roundRect(x, y - 52, 150, 44, 8); g.fill();
  txt(g, 'GOAL', x + 75, y - 19, { size: 30, color: INK, ls: 3 });
  g.fillStyle = '#ffffff'; g.beginPath(); g.roundRect(x, y, w, h, 16); g.fill();
  g.fillStyle = A.shirt; g.beginPath(); g.roundRect(x, y, 150, h, [16, 0, 0, 16]); g.fill();
  if (A.shirt === '#f3f3f3') { g.strokeStyle = '#dfe3ea'; g.lineWidth = 2; g.stroke(); }
  txt(g, `${clip.scorer.num}`, x + 75, y + 104, { size: 84, color: A.label });
  txt(g, clip.scorer.name, x + 182, y + 78, { size: 60, color: INK, align: 'left' });
  txt(g, `${A.name}  ·  ${clip.minute}`, x + 184, y + 124, { size: 32, w: 700, color: '#596173', align: 'left', ls: 1 });
  g.restore();
}

function hookOverlay(g, u) {
  g.fillStyle = 'rgba(4,7,14,0.28)'; g.fillRect(0, 0, W, H);
  const gr = g.createLinearGradient(0, 500, 0, 1300); gr.addColorStop(0, 'rgba(4,7,14,0)'); gr.addColorStop(0.5, 'rgba(4,7,14,0.45)'); gr.addColorStop(1, 'rgba(4,7,14,0)');
  g.fillStyle = gr; g.fillRect(0, 500, W, 800);
  const s1 = lerp(1.14, 1, eOutC(inv(0, 0.22, u)));
  txt(g, 'TOP 4', 540, 840, { size: 330, scale: s1, color: '#ffffff', shadow: LIME, sx: 0, sy: 14 });
  const a2 = eOutC(inv(0.18, 0.4, u));
  txt(g, 'GOALS OF THE WEEK', 540, 970 + (1 - a2) * 40, { size: 92, alpha: a2, ls: 2 });
  const a3 = eOutC(inv(0.5, 0.75, u));
  const bw = measure(g, 'NOVA LEAGUE · MATCHWEEK 12', 38, 800, 3) + 60;
  g.save(); g.globalAlpha = a3; g.fillStyle = LIME; g.beginPath(); g.roundRect(540 - bw / 2, 1010 + (1 - a3) * 30, bw, 64, 10); g.fill(); g.restore();
  txt(g, 'NOVA LEAGUE · MATCHWEEK 12', 540, 1055 + (1 - a3) * 30, { size: 38, w: 800, color: INK, ls: 3, alpha: a3 });
  // countdown hint
  const a4 = eOutC(inv(0.9, 1.15, u));
  txt(g, '4 → 1', 540, 1200, { size: 54, w: 800, color: 'rgba(255,255,255,0.85)', alpha: a4, ls: 6 });
}

function replayTag(g, u) {
  const a = eOutC(inv(0, 0.25, u));
  const x = lerp(-300, 60, a), y = 336;
  g.save();
  g.fillStyle = 'rgba(10,14,24,0.92)'; g.beginPath(); g.roundRect(x, y, 318, 62, 12); g.fill();
  const pulse = 0.55 + 0.45 * Math.sin(u * 8);
  g.fillStyle = `rgba(255,59,59,${pulse})`; g.beginPath(); g.arc(x + 32, y + 31, 11, 0, Math.PI * 2); g.fill();
  txt(g, 'REPLAY', x + 56, y + 44, { size: 34, w: 900, align: 'left', ls: 3 });
  txt(g, 'SLOW-MO', x + 214, y + 43, { size: 24, w: 800, align: 'left', color: LIME, ls: 2 });
  g.restore();
  // cinematic edge bars
  g.fillStyle = 'rgba(0,0,0,0.35)'; g.fillRect(0, 0, 14, H); g.fillRect(W - 14, 0, 14, H);
}

function outroOverlay(g, u) {
  const a = eOutC(inv(0, 0.3, u));
  txt(g, 'WHICH GOAL', 540, 470 - (1 - a) * 40, { size: 112, alpha: a });
  txt(g, 'WAS YOUR #1?', 540, 590 - (1 - a) * 40, { size: 112, alpha: a, color: LIME });
  const clips = [C4, C3, C2, C1];
  clips.forEach((cl, i) => {
    const col = i % 2, row = (i / 2) | 0;
    const x = 70 + col * 480, y = 680 + row * 330, w = 460, h = 300;
    const b = eOutBack(inv(0.15 + i * 0.08, 0.45 + i * 0.08, u));
    if (b <= 0) return;
    const A = TEAMS[cl.att];
    g.save(); g.translate(x + w / 2, y + h / 2); g.scale(b, b); g.translate(-(x + w / 2), -(y + h / 2));
    g.fillStyle = 'rgba(10,14,24,0.9)'; g.beginPath(); g.roundRect(x, y, w, h, 20); g.fill();
    g.fillStyle = A.shirt; g.beginPath(); g.roundRect(x, y, w, 16, [20, 20, 0, 0]); g.fill();
    txt(g, `#${cl.rank}`, x + 30, y + 150, { size: 120, align: 'left', color: '#ffffff' });
    txt(g, cl.title, x + 30, y + 208, { size: 44, align: 'left' });
    txt(g, cl.scorer.name, x + 30, y + 248, { size: 28, w: 700, align: 'left', color: '#c8cfdb' });
    txt(g, A.name, x + 30, y + 280, { size: 22, w: 800, align: 'left', color: A.shirt === '#1e1e22' ? '#3ddc84' : A.shirt, ls: 2 });
    g.restore();
  });
  const a2 = eOutC(inv(0.7, 1.0, u));
  const pulse = 1 + 0.04 * Math.sin(u * 7);
  txt(g, 'COMMENT 1, 2, 3 OR 4 👇', 540, 1420, { size: 56, alpha: a2, scale: pulse, ls: 1 });
}

function stinger(g, p, col) {
  // three slanted bars sweeping left -> right; full cover at p = 0.5
  const bars = [{ c: col, d: 0 }, { c: '#ffffff', d: 0.08 }, { c: INK, d: 0.16 }];
  for (const b of bars) {
    const q = clamp((p - b.d) / (1 - 0.16), 0, 1);
    const x = lerp(-2.4 * W, 1.6 * W, eIO(q));
    g.save(); g.translate(x, 0); g.transform(1, 0, -0.35, 1, 0, 0);
    g.fillStyle = b.c; g.fillRect(0, -100, W * 1.9, H + 200);
    g.restore();
  }
}

function vignette(g) {
  const gr = g.createRadialGradient(540, 960, 520, 540, 960, 1280);
  gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(0,0,0,0.5)');
  g.fillStyle = gr; g.fillRect(0, 0, W, H);
}

// ---------------------------------------------------------------- frame
window.renderFrame = function (f, fmt) {
  const T = f / FPS;
  const { seg, i, u } = segAt(T);
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.filter = 'none'; ctx.globalAlpha = 1;
  if (seg.type === 'hook') {
    drawScene(ctx, C4, 0, hookCam(u), T);
    hookOverlay(ctx, u);
  } else if (seg.type === 'clip') {
    const clip = CL[seg.clip], t = u + (clip.tOff || 0);
    drawScene(ctx, clip, t, clipCam(clip, t, false), T);
    scorebug(ctx, clip, t);
    rankTag(ctx, clip, u);
    goalBurst(ctx, clip, t);
    if (clip.id !== 'C1') lowerThird(ctx, clip, t - clip.goalT - 0.85);
  } else if (seg.type === 'replay') {
    const clip = CL[seg.clip], tc = seg.from + u * seg.speed;
    drawScene(octx, clip, tc, clipCam(clip, tc, true), T);
    ctx.filter = 'saturate(0.8) contrast(1.08)'; ctx.drawImage(off, 0, 0); ctx.filter = 'none';
    scorebug(ctx, clip, clip.goalT + 1);
    replayTag(ctx, u);
    lowerThird(ctx, clip, u - 2.9);
  } else {
    const clip = CL[seg.clip];
    drawScene(octx, clip, clip.dur + 0.4 + u * 0.3, clipCam(clip, 3.3, false), T);
    const b = eOutC(inv(0, 0.35, u));
    ctx.filter = `blur(${(b * 14).toFixed(1)}px) brightness(${(1 - b * 0.5).toFixed(2)})`; ctx.drawImage(off, 0, 0); ctx.filter = 'none';
    outroOverlay(ctx, u);
  }
  // transitions
  for (let k = 1; k < SEG.length; k++) {
    const Tb = SEG[k].start, d = T - Tb;
    if (Math.abs(d) > 0.24) continue;
    const nxt = SEG[k];
    if (nxt.type === 'clip') stinger(ctx, (d + 0.24) / 0.48, TEAMS[CL[nxt.clip].att].shirt);
    else if (nxt.type === 'replay') { const a = 1 - Math.abs(d) / 0.24; ctx.fillStyle = `rgba(255,255,255,${0.9 * a * a})`; ctx.fillRect(0, 0, W, H); }
  }
  vignette(ctx);
  if (fmt === 'png') return cv.toDataURL('image/png');
  return cv.toDataURL('image/jpeg', 0.95);
};

window.getInfo = function () {
  const out = [];
  const clipEvents = clip => {
    const ev = clip.events.map(e => Object.assign({}, e));
    for (const b of clip.ball) {
      if (b.type === 'fly') ev.push({ t: b.t0, type: 'kick', s: b.h > 1 ? 1 : 0.7 });
      if (b.type === 'roll') ev.push({ t: b.t0, type: 'kick', s: 0.4 });
      if (b.type === 'dribble') { const rate = b.rate || 2; for (let k = 1; k < 40; k++) { const tt = b.t1 - k / rate; if (tt < 0) break; ev.push({ t: tt, type: 'touch' }); } }
    }
    ev.push({ t: clip.goalT, type: 'goal' }); ev.push({ t: clip.net.tg, type: 'net' });
    return ev;
  };
  for (const s of SEG) {
    if (s.type === 'hook') { out.push({ t: 0, type: 'hit' }, { t: 0.18, type: 'hit2' }, { t: 0.5, type: 'hit2' }); }
    if (s.type === 'clip') {
      const c = CL[s.clip];
      out.push({ t: s.start, type: 'whoosh' });
      const to = c.tOff || 0;
      for (const e of clipEvents(c)) if (e.t - to >= 0 && e.t - to < s.dur) out.push(Object.assign(e, { t: s.start + e.t - to }));
    }
    if (s.type === 'replay') {
      const c = CL[s.clip];
      out.push({ t: s.start, type: 'replay' });
      for (const e of clipEvents(c)) { const tt = (e.t - s.from) / s.speed; if (tt >= 0 && tt < s.dur) out.push(Object.assign(e, { t: s.start + tt, slow: true })); }
    }
    if (s.type === 'outro') out.push({ t: s.start, type: 'outro' });
  }
  return { total: TOTAL, fps: FPS, frames: Math.round(TOTAL * FPS), segments: SEG.map(s => ({ type: s.type, clip: s.clip, start: s.start, dur: s.dur })), events: out.sort((a, b) => a.t - b.t) };
};
