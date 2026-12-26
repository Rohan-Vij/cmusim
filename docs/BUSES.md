# Buses

17 real Pittsburgh Regional Transit routes run through the map: 61A-D, 71A-D, 28X, 54, 58, 67, 69, 75, 81, 93, P3, all with the
standard 12 m bus in a plain livery. `data/bus_routes.json` holds the study: streets, stops, headways, hours, sources, and what is
assumed. It names streets, map edges and stop numbers, never lanes, so `npc_nav.json` can be rebuilt without touching it.

## How it runs
- `Timetable`: the departures of a New York service day are a pure function of the date, so all players see about the same buses.
  A trip's time is when it enters the map. `BusClock` follows the scene's clock and runs on by itself when that stands still.
- `BusPlan`: finds each route on the lanes: which turn, which lane for the next stop, when to change. Bus lanes are preferred.
- `BusService`: lets a bus in at the map's edge when it is due; one that finds no room for four minutes is dropped. On load and
  after a race the buses under way are placed about where they would be, out of sight. The simulation drives them like all traffic.
- A long bus swings out at tight corners (`Track.swing`), and cars beside it wait. `node scripts/bus-corners.mjs` finds the line
  that keeps the wheels off the kerbs of `streets.json`; run it after a change to the network, the kerbs or the routes.
- With the routes loaded there are no random buses. Without `bus_routes.json` they come back.

## Assumed
One weekday headway per route is published; the busier peaks and quieter evenings are ours (`shape`). So are the return ways of the
28X and the 58, the streets of the 69 (an older listing) and the Sunday headways (from the number of trips).

## Not served
- 18173 (Forbes at Margaret Morrison): the kerb lane beside it only turns right. Served as soon as the network has the bus-only
  movement straight on (`npc_lanes.py`); tried with that movement put in by hand.
- 1171 (Fifth at Bellefield): Webster Hall's entrance canopy (3 m up, at about -473, 203) hangs 1.3 m into the kerb lane, so
  `clearance.ts` lets only cars in.
- 2571 and 7653: at or past the edge of the map.
- Left out: 83, 82, 64, and the CMU and Pitt shuttles.

After a new network: the clearance table first (`npc-fit.mjs --write`), then `bus-corners.mjs`, then the tests. They print the stops
driven past, by route.

## Tests
`signs.test.mjs` checks that the signs stand outside both bus models. `node --test src/npc/cars/tests/buses.test.mjs` (a minute; `QUICK=1`: a quarter of it).
