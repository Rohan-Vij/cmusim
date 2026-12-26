// No tree trunk of the built data stands where cars drive or park: the carriageways of streets.json (bridges
// included), its crosswalks and the landscape's, and every parking bay. Trees in medians, lot islands and parks are fine.
// pipeline/tree_trunks.py clear_roads() moves them, and build_landscape.py fails on one it missed.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

const load = (name) => JSON.parse(readFileSync(new URL(`../../../public/data/${name}.json`, import.meta.url), 'utf8'))
const { trees } = load('trees')
const streets = load('streets')
const parked = load('parked_cars')

/** Distance from (x, y) to segment a-b, or Infinity beyond its ends when `flat`. */
function toSegment(x, y, [ax, ay], [bx, by], flat = false) {
  const dx = bx - ax, dy = by - ay
  const u = ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1)
  if (flat && (u < 0 || u > 1)) return Infinity
  const k = Math.max(0, Math.min(1, u))
  return Math.hypot(x - ax - k * dx, y - ay - k * dy)
}

const list = (bad) => assert.deepEqual(bad, [], `${bad.length} trunks`)

test('no trunk stands in a street carriageway', () => {
  const bad = []
  for (const t of trees)
    for (const r of streets.roads)
      for (let i = 1; i < r.path.length; i++) {
        const d = r.width / 2 - toSegment(t.x, t.y, r.path[i - 1], r.path[i])
        if (d > 0) { bad.push(`${t.id} ${d.toFixed(2)} m inside ${r.name}`); break }
      }
  list(bad)
})

test('no trunk stands on a crosswalk', () => {
  const walks = [...streets.crosswalks, ...load('landscape').crosswalks]
  list(trees.filter((t) => walks.some((c) => toSegment(t.x, t.y, c.a, c.b, true) < (c.width ?? 3) / 2)).map((t) => t.id))
})

test('no trunk stands in a parking bay', () => {
  const at = Object.fromEntries(parked.fields.map((f, i) => [f, i]))
  const bad = []
  for (const s of parked.stalls) {
    const h = (s[at.sh] * Math.PI) / 180, sin = Math.sin(h), cos = Math.cos(h)
    for (const t of trees) {
      const dx = t.x - s[at.sx], dy = t.y - s[at.sy]
      const r = dx * cos - dy * sin, l = dx * sin + dy * cos
      if (Math.abs(r) < s[at.sw] / 2 && Math.abs(l - (s[at.sk] ?? 0) * r) < s[at.sd] / 2) bad.push(`${t.id} in a bay of lot ${s[at.lot]}`)
    }
  }
  list(bad)
})
