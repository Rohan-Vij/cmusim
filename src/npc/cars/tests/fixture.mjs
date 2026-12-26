// A small hand-made street grid as NavData, and signals over it: nx x ny junctions `gap` m apart, the first east-west
// street an avenue with two lanes each way, junctions alternately signalled and stop-controlled, edges open.
export function grid({ nx = 4, ny = 3, gap = 120, signal = (i, j) => (i + j) % 2 === 0 } = {}) {
  const lanes = [], turns = [], junctions = [], nodes = [], edges = [];
  const R = 11; // stop lines this far from the junction's middle
  const W = 3.4;
  const id = (i, j) => j * nx + i;
  const inn = new Map(), out = new Map(); // junction -> [{lane, dir, off}]
  const dirs = [[1, 0], [0, 1], [-1, 0], [0, -1]];
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    junctions.push({ id: id(i, j), at: [i * gap, j * gap], control: signal(i, j) ? 'signal' : 'stop', phases: [], walk: [] });
    inn.set(id(i, j), []); out.set(id(i, j), []);
  }
  const has = (i, j) => i >= 0 && j >= 0 && i < nx && j < ny;
  const addRoad = (i, j, d, count, speed) => {
    // from junction (i, j) (or the edge) towards dirs[d]
    const [dx, dy] = dirs[d], a = [i * gap, j * gap], b = [(i + dx) * gap, (j + dy) * gap];
    const A = has(i, j), B = has(i + dx, j + dy);
    if (!A && !B) return;
    for (let k = 0; k < count; k++) {
      const off = W * (k + 0.5), rx = dy * off, ry = -dx * off;
      const lane = { id: lanes.length, road: `r${d % 2}_${d % 2 ? i : j}`, speed, width: W, junction: B ? id(i + dx, j + dy) : -1, edgeIn: !A, edgeOut: !B, stops: speed > 12 && k === count - 1 ? [gap * 0.5] : [],
        path: [[a[0] + dx * (A ? R : 0) + rx, a[1] + dy * (A ? R : 0) + ry], [b[0] - dx * (B ? R : 0) + rx, b[1] - dy * (B ? R : 0) + ry]] };
      lanes.push(lane);
      if (B) inn.get(id(i + dx, j + dy)).push({ lane, d, k, count });
      if (A) out.get(id(i, j)).push({ lane, d, k, count });
    }
  };
  for (let j = 0; j < ny; j++) for (let i = -1; i <= nx; i++) for (const d of [0, 2]) addRoad(i, j, d, j === 0 ? 2 : 1, j === 0 ? 13 : 11);
  for (let i = 0; i < nx; i++) for (let j = -1; j <= ny; j++) for (const d of [1, 3]) addRoad(i, j, d, 1, 11);
  for (const jn of junctions) {
    for (const f of inn.get(jn.id)) for (const t of out.get(jn.id)) {
      const turn = (t.d - f.d + 4) % 4; // 0 straight, 1 left, 3 right, 2 u
      if (turn === 2) continue;
      if (turn === 0 && t.k !== f.k) continue;
      if (turn === 1 && (f.k !== 0 || t.k !== 0)) continue;
      if (turn === 3 && (f.k !== f.count - 1 || t.k !== t.count - 1)) continue;
      const p0 = f.lane.path[1], p3 = t.lane.path[0], [ax, ay] = dirs[f.d], [bx, by] = dirs[t.d];
      const dist = Math.hypot(p3[0] - p0[0], p3[1] - p0[1]) * 0.39;
      const path = [];
      for (let q = 0; q <= 12; q++) {
        const u = q / 12, v = 1 - u;
        const c1 = [p0[0] + ax * dist, p0[1] + ay * dist], c2 = [p3[0] - bx * dist, p3[1] - by * dist];
        path.push([0, 1].map((n) => v * v * v * p0[n] + 3 * v * v * u * c1[n] + 3 * v * u * u * c2[n] + u * u * u * p3[n]));
      }
      turns.push({ id: turns.length, from: f.lane.id, to: t.lane.id, path, kind: turn === 0 ? 'straight' : turn === 1 ? 'left' : 'right', junction: jn.id, conflicts: [], crosswalks: [] });
    }
    if (jn.control === 'signal') jn.phases = [0, 1].map((ax) => inn.get(jn.id).filter((f) => f.d % 2 === ax).map((f) => f.lane.id));
  }
  return { lanes, turns, junctions, nodes, edges, spots: [] };
}

/** 28 s green, 3.5 s yellow, 2 s all red per phase */
export function signalsFor(nav, G = 26, Y = 3.5, R = 2) {
  const of = new Map();
  for (const j of nav.junctions) if (j.control === 'signal') j.phases.forEach((p, k) => p.forEach((l) => of.set(l, { j: j.id, k, n: j.phases.length })));
  return {
    lane(id, time) {
      const o = of.get(id);
      if (!o) return 'green';
      const cyc = o.n * (G + Y + R), t = (((time + o.j * 7) % cyc) + cyc) % cyc - o.k * (G + Y + R);
      return t >= 0 && t < G ? 'green' : t >= G && t < G + Y ? 'yellow' : 'red';
    },
    walk: () => false,
  };
}
