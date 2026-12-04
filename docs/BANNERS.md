# Campus banners: where they are, and what they look like

Research for the `banner` landscape object (`src/landscape/banners.ts`). Sources: Google Street View
(reference only; nothing is copied into the repo or used as a texture) and CMU's banner policies
(Facilities Management Services "Banners", the Student Handbook "Advertising on campus").
Positions are local metres (x east, y north); headings are compass degrees.

## What CMU actually hangs

| Kind | Where seen | Look | Imagery |
|---|---|---|---|
| Lamp-post banner, single panel on two arms | Walk from Forbes Ave down to the Cut, between Warner Hall and the UC | Black lantern lamps. One light event banner (red title, photo block); one cardinal-red banner with a white mark near the UC's north-west pavilion. About 0.55-0.6 m x 1.1-1.2 m, bottom about 2.3 m | Nov 2017 |
| Lamp-post banner, single panel | Lawn north of Hunt Library, by the CFA lawn path | Modern disc-top lamps (about 4.5 m). Cardinal red, white "Carnegie Mellon" type set vertically, light grey footer band. About 0.6 x 1.25 m, bottom about 2.4 m | Nov 2017 |
| Lamp-post campaign banner | Doherty Hall's east entrance (arched door facing the Cut) | Grey-green globe lamp. Purple with a gold disc reading "We", then "cultivate!", then "the curious and the collaborative" | Jun 2013 |
| Entrance banner | Over Doherty Hall's entrance | Student-organization banners hang here; per the policy they need approval and are reserved first come, first served. Wording rotates, so the model uses generic text | Policy text |
| Facade banners | Purnell Center (north-east porch): red "Drama" panel, a magenta pier banner, a wide red "Celebrating..." banner | Left to the Purnell hero model, which owns that facade (its manifest already notes the Drama banner) | Nov 2017 |
| Forbes Ave street poles | Craig St to past Morewood Ave | No banners on the tall gooseneck poles in any Street View year (Sep 2019, Nov 2020, Sep 2022, Apr 2023, Nov 2024). None are placed there | 2019-2024 |
| The Mall, the Cut lawn, Margaret Morrison St | The lamps carried no banners in the 2013 / 2017 imagery | None placed | 2013, 2017 |
| Tech St, Frew St, Margaret Morrison St, Schenley Dr, Forbes Ave (re-checked) | No banner on any lamp or pole along them in the newest drive-by imagery; Schenley Dr has no lamps where it passes campus. The walks inside campus have no imagery newer than the 2013 / 2017 trekker, so the placements below still rest on it | None placed | Nov 2024 |

No double (paired) banners showed up in the imagery around the AOI. The `count: 2` option exists for them anyway.

## Placed banners (data/landscape)

| Spec id | Spec | Mount | x, y | Heading | Design | Panel w x h, bottom | On |
|---|---|---|---|---|---|---|---|
| `banner_walk_w0` | the_cut | pole | 207.96, -89.12 | 14 | `event_white` | 0.55 x 1.1, 2.3 | existing lamp `the_cut:lamp_w.0` |
| `banner_uc_nw` | the_cut | pole + lantern post | 238.0, -100.0 (±8 m) | 0 | `cmu_mark` | 0.6 x 1.2, 2.3 | own post (no lamp in the data) |
| `banner_doherty_lamp` | campus_banners | pole + globe post | 149.0, -290.2 (±3 m) | 340 | `we_cultivate` | 0.6 x 1.2, 2.3 | own post |
| `banner_doherty_entrance` | campus_banners | wall | 136.83, -296.24 | 105.8 | `doherty_entrance` | 4.6 x 1.15, 7.2 | Doherty east pavilion facade |
| `banner_hunt_w` | campus_banners | pole + disc post | 156.2, -400.1 (±4 m) | 0 | `cmu_red` | 0.6 x 1.25, 2.4 | own post |
| `banner_hunt_e` | campus_banners | pole + disc post | 170.1, -400.6 (±6 m) | 70 | `cmu_red` | 0.6 x 1.25, 2.4 | own post |

Positions come from triangulating Street View bearings against OSM footprints. Where a spec lamp exists, the banner
uses its exact position.

## Designs (procedural; `BANNER_DESIGNS` in src/landscape/banners.ts)

No logos or photos are reproduced. Each design is plain colour fields, a generated tartan sett (red / black / grey /
white) and canvas text in generic serif and sans fonts.

- `cmu_red`: cardinal red `#c41230`, "Carnegie / Mellon / University" between two white rules, grey `cmu.edu` footer.
- `cmu_mark`: red, a large "CMU", the full name below, a tartan hem.
- `cmu_tartan`: tartan field with a red name panel (spare, for future placements).
- `event_white`: off-white, red title bars, a muted photo-like block, "University Center".
- `we_cultivate`: purple `#4b2d83`, gold disc with "We", "cultivate!", "the curious and the collaborative" (the observed 2013 campaign wording).
- `doherty_entrance`: wide tartan field, red panel, "Carnegie Mellon University / Doherty Hall".

## Adding one

```json
{"id": "banner_x", "type": "banner", "x": 0, "y": 0, "heading": 0, "design": "cmu_red",
 "mount": "pole", "count": 1, "size": [0.6, 0, 1.2], "height": 2.3, "pole": "disc"}
```

- `mount`: `pole` puts the banner on a lamp at x, y, with the panel running out along heading + 90 (`count: 2` adds the mirrored panel). `blade` projects from a wall plate. `wall` hangs the banner flat, facing `heading`, with the facade behind it.
- `pole` is optional. Leave it out when a lamp already stands at x, y. Otherwise set `lantern`, `globe` or `disc`; that post lights the ground at night like a lamp.
- Validate with `cd pipeline && uv run python build_landscape.py --check <area>`, then rebuild `public/data/landscape.json`.
