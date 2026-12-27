# The race car's grip

How `src/vehicles/tyres.ts` gets its numbers. It covers the race car only; the buggies keep the simple rule in `physics.ts`, because races are run on it.
Each value is marked **S** (taken from a source), **D** (worked out from sourced values) or **J** (a judgement call). Published formula student
tyre data (the FSAE Tire Test Consortium's) is open to member teams only, so no slick was fitted: the car's numbers are general tyre data, checked
against what such cars do in competition. The sources were read as web pages or as search summaries of them; the ones marked * only as a summary.

## Friction

Force on an axle = `mu × ground × load × loadGrip × slideGrip × brush`, shared between cornering and driving or braking by the friction ellipse.

**Base, `mu` = 1.6 (D/J).** One tyre, a quarter of the car's weight, dry asphalt, at the limit at 50 km/h. Racing tyres reach up to 1.8 [1]; a student team
put its tyre at about 1.4 [2*]; the fastest official skidpad lap is 4.135 s [3]. The pad's inner circle is 15.25 m across [4*], so with the car's path at a radius
r of 8.5 to 9.1 m, `a = 4π²r/t²` is 2.0 to 2.1 g. Wings give a car like that some 13% more load at 14 m/s, which leaves a friction of 1.75 to 1.9 for the best car
there is. 1.6 is a good car, not the record. It was 1.5.

**Sliding speed, `slideGrip`.** Rubber on a rough road loses energy at the asperities; above about 1 cm/s they heat up, and friction falls as the sliding gets
faster (Persson [5]; the fall is slow, over decades of speed). The model uses `1 − 0.11 ln((s + 0.1) / 1.9)`, s in m/s.
- The 0.11 (D): a worn tyre on a dry road has 1.00, 0.95 and 0.90 at 50, 90 and 130 km/h [1, from Bosch]. The slip at the limit is a fixed share of the speed, so
  that is 10% over `ln(130/50)` = 0.96.
- The check: a locked wheel at 50 km/h slides at all of the 14 m/s, a rolling one at its best at about 1.8. The same line then gives locked / rolling = 0.78. Measured:
  0.75 / 0.85 = 0.88 [1, from Wong], and 0.65 from Burckhardt's curve for dry asphalt [6*]. One constant gives both effects.
- The 0.1 m/s (J) levels it off at a crawl; the peak is somewhere between 0.001 and 0.1 m/s [5].

In a bend at 5 m/s the rubber creeps at about 0.6 m/s against 1.8 at 14 m/s: 10% more grip in slow bends. That part of the low speed grip is physics.

**Load, `loadGrip`.** Friction falls as a tyre is pressed harder: 1.10 at 900 lb and 0.97 at 1800 lb [7, from Milliken], so `mu ∝ load^−0.18` (D, from a far heavier tyre).
Weight moves to the outer wheels by `a × height / track` (0.28 / 1.249 m), and the pair then holds less than two equally loaded tyres: 3% less at 1.4 g.
Downforce helps by a little less than it weighs, for the same reason.

**Slip angle, `brush`.** In the brush model the tread bends more toward the back of the contact patch until it slides there: `F/Fmax = 1 − (1 − x)³`, x = slip / slip at
which all of it slides = `3 × friction × load / cornering stiffness`. That is 0.17 rad on dry asphalt (J), which with `slideGrip` puts the best grip at 7.7°. Road tyres
peak at 6 to 10°, and 5.6 to 6.7° in the table of [7]. It implies a cornering stiffness of about 0.5 per degree of slip, over the load. Two things follow:
- On a slippery road the stiffness is the same and the limit lower, so it lets go at a smaller angle: about 5° in the wet, 3° on snow.
- More load moves the peak out with `load^0.26` (D, from the angles in [7]).

**The contact patch.** At 12 psi (83 kPa; student teams run 10 to 15 [8*]) a quarter of the car, 694 N, needs 84 cm²: 44 mm of the 190 mm wide tyre. A short patch is good for
grip [9]. It isn't in the model by itself.

**Relaxation length** is left out. It is about a wheel radius, 0.2 m (0.12 to 0.45 [10]): 40 ms at 5 m/s, less than the steering takes. Below 3 m/s slip is taken over 3 m/s instead, which
keeps the step stable.

## The car

- Under full power 13 m/s² moves `a × height / wheelbase` = 2.4 of the 4.8 m/s² of load on the front axle to the rear (D). This is why power in a slow bend made it run wide.
- Tightest turn: lock 0.42 rad, wheelbase 1.55 m: 3.5 m at the rear axle. Up to about 7 m/s the lock is the limit, above it the tyres.
- Downforce `aero.grip` 3 m² was there before. A student car measured 55 kgf at 60 km/h [11*]: 3.2 m² (D).
- Brakes: at 1.4 g the front axle carries 74% of the weight (D). The balance is 70% front (J, was 76): the rear reaches its limit first, so braking in a bend loosens the tail.
- The tyres damp the turn by themselves by some 230 / v per second (D, both axles' stiffness): at 10 m/s ten times the model's `calm`, until they slide.

## Ground

Friction over that of dry asphalt. Ordinary tyres: 0.85 dry [1]. The game's figure is the one in the code (`GROUND_GRIP`), at low speed.

| Ground | Dry | Wet | Where from |
|---|---|---|---|
| Asphalt, parking | 1 | 0.77 | S/D: 0.80 to 0.90 dry, 0.50 to 0.70 wet [1, Wong]; 0.65 / 0.85 on 0.2 mm of water at 50 km/h [1, Bosch] |
| Concrete, sidewalks | 1 | 0.85 | S/D: as asphalt dry; 0.80 wet = 0.94 [1, Wong], lowered (J) as campus walks are smoother than a road |
| Running track | 1 | 0.77 | J |
| Brick, pavers | 0.92 | 0.65 | J. Clay brick tests well [12*]; no figure found on tyres |
| Flagstone, granite slabs | 0.90 | 0.55, 0.50 | J |
| Belgian block, cobble | 0.85 | 0.40 | D/J: Burckhardt's rows for it [6*] peak at about 1.0 and 0.38 against 1.17 for dry asphalt = 0.85, 0.33; the wet one raised |
| Painted crossing | 0.95 | 0.60 | J. Markings can grip less than the road, above all in the wet [13*] |
| Wood deck | 0.80 | 0.45 | J |
| Dirt | 0.80 | 0.60 | S/D: earth road 0.68 dry, 0.55 / 0.40 to 0.50 wet [1, Wong] |
| Gravel | 0.70 | 0.65 | S/D: 0.60 dry [1, Wong]; wet J |
| Artificial turf | 0.70 | 0.55 | J |
| Grass | 0.50 | 0.24 | Dry J; wet S/D: 0.20 for a wet grassy field [14*] |
| Mulch, beds, sand | 0.50 | 0.40, 0.50 | J |
| Packed snow, over any of them | 0.24, in the game 0.43 | | S/D: 0.20 [1, Wong]; × `SNOW_HELP` |

Ice (0.10 [1]) isn't in the game. Manhole covers aren't a ground class, and no figure on them was found. In water the car gets 0.4 (J).

**Water and speed.** A rolling tyre floats on deep water at `10.35 √psi` mph (Horne [15]): 36 mph = 16 m/s at 12 psi (a road car at 35 psi: 61 mph). That takes about 2.5 mm of water [15]. The floating
speed goes with the water's depth to the power −1/6 [16*], so on the half millimetre taken for a wet street (J) it is 21 m/s (D). The water carries `(v / 21)²` of the load, times 0.2: what
the grooves leave (fitted to a new tyre: 0.65 of its dry grip on 1 mm at 50 km/h, 0.38 at 90 [1, Bosch]; the film here is between that and 0.2 mm). So on wet asphalt: 0.77 at rest, 0.70 at 14 m/s, 0.60 at 22, 0.45 at 30.
The car is taken to be on rain tyres in the wet, though it is drawn on slicks: a bald tyre keeps 0.21 at 90 km/h even on 0.2 mm [1, Bosch].

The car takes the mean of the ground under its left and right wheels, so two wheels on the grass cost half of what four do.
On a bridge deck the ground below does not count, but the weather does.

## Not physics: there for the fun

By name in the code, so nobody takes them for measurements:

| Name | Value | What it does |
|---|---|---|
| `help.ease` | 0.5 | slow bends: up to half the power is held back while the front tyres are at their limit. Real cars have torque control; that it reads the front tyres' limit exactly is the game's |
| `help.hold` | 1.05 | slow bends: a held key doesn't turn the wheels past 1.05 × the front tyres' best slip. A driver feels this |
| `help.calm`, `calmSlow` | 1.9, 0.6 /s | extra damping of the turn; less in slow bends, where it only worked against the front tyres (a sliding tail gets all of it) |
| `help.full`, `none` | 9, 16 m/s | all of the slow help below the first, none above the second, smooth between |
| `over` | 0.16 rad | at speed: full lock goes past the limit by this, so held too long it runs wide |
| `tc` | 0.84 | how much of the rear tyres' limit the traction aid keeps for the bend; it also lets go of the power as they slide |
| `rear` | 1.08 | rear tyres' grip over the front's: runs wide before it spins |
| `SNOW_HELP` | 1.8 | snow at 0.24 would take nearly twice as far to stop and hardly turn |

With all the help for slow bends off, the model by itself (with `mu`, `tc` and the brake balance as they are now) turns 73, 60 and 50° in a second under full power from 5, 8 and 11 m/s, against 60, 50 and 46° before
and 88, 81 and 58° with the help. So under half of the gain in slow bends under power is physics.

## What comes out

Full lock held for a second on dry asphalt, degrees turned, before the model and with it:

| From | 2 m/s | 5 | 8 | 11 | 14 | 22 |
|---|---|---|---|---|---|---|
| Full power | 59 → 74 | 60 → 88 | 50 → 81 | 46 → 58 | 44 → 46 | 42 → 40 |
| Coasting | 27 → 28 | 63 → 67 | 81 → 93 | 68 → 82 | 59 → 63 | 49 → 46 |

| | Before | Now | Real |
|---|---|---|---|
| Best steady cornering at 12.5 m/s, dry | 1.44 g | 1.51 g | 2.0 to 2.1 g for the record lap [3], 1.4 to 1.5 g for the 5.0 s that won in 2010 [17*]; 1.5 g shown by a driverless car [18] |
| The same, wet | 0.98 g | 1.14 g | student cars run a wet pad in Germany [19]; no lap time known to be wet |
| Stop from 20 m/s, dry | 14.2 m, 1.39 g | 14.1 m, 1.39 g | teams talk of 1.2 to 1.7 g [20*]; 1.5 g in a thesis [21*] |
| Stop from 20 m/s, wet / snow | 19.2 / 23.6 m | 18.1 / 27.6 m | |
| 0 to 45 mph, top speed | 2.45 s, 72.1 mph | 2.42 s, 72.1 mph | 0 to 62 mph in 1.9 s for a 190 kg car [18] |

Left out: tyre temperature and wear, camber, relaxation length, each wheel by itself (an axle is one), wheel spin (the slip ratio at the limit is taken as 0.1), puddles, one side on the grass.

## Sources

1. Friction tables quoted from J. Y. Wong, *Theory of Ground Vehicles*, and the Bosch *Automotive Handbook*: <https://hpwizard.com/tire-friction-coefficient.html>
2. *Student car, estimated tyre friction and braking: <https://www.scribd.com/document/525484038/1080312700-MIT>
3. Skidpad record: <https://en.wikipedia.org/wiki/Skidpad>
4. *Skidpad layout, FSAE rules: <https://fsae.engineering.columbia.edu/FSAE_Rules_2021_V1_files/part533.htm>
5. Persson, *Rubber friction: role of the flash temperature*: <https://ar5iv.labs.arxiv.org/html/cond-mat/0605273>
6. *Burckhardt's parameters (its table says "pebbles", taken here as cobble): <https://www.mechanics-industry.org/articles/meca/full_html/2024/01/mi230053/T2.html>
7. Load sensitivity, table from Milliken and Milliken: <https://en.wikipedia.org/wiki/Tire_load_sensitivity>
8. *Tyre pressures of student teams: <https://www.scribd.com/doc/36835708/Ttc-Sae-Paper>
9. Persson, *Rubber friction and tire dynamics*: <https://ar5iv.labs.arxiv.org/html/1007.2713>
10. Relaxation length: <https://en.wikipedia.org/wiki/Relaxation_length>
11. *Downforce of a student car, SAE 2013-32-9100: <https://saemobilus.sae.org/papers/aerodynamic-design-sr11-formula-sae-racing-car-2013-32-9100>
12. *Clay brick and the pendulum test, ASTM: <https://store.astm.org/stp19612s.html>
13. *Texas DOT on markings: <https://www.txdot.gov/manuals/des/rdw/chapter-20-motorcyclist-design-considerations/20-2-pavement-features/20-2-4-pavement-markings.html>
14. *Cenek, Jamieson and McLarin on roadside grass: <https://saferroadsconference.com/wp-content/uploads/2016/05/Peter-Cenek-Frictional-Characteristics-Roadside-Grass-Types.pdf>
15. Horne and Dreher's floating speed, and the depth it needs: <https://en.wikipedia.org/wiki/Aquaplaning>; the report: <https://ntrs.nasa.gov/citations/19640000612>
16. *Depth of the water and floating speed, Wray and Ehrlich: <https://ntrs.nasa.gov/api/citations/19740003931/downloads/19740003931.pdf>
17. *Formula Student Germany 2010, combustion cars, 5.013 s: <https://www.formulastudent.de/fileadmin/_migrated/content_uploads/2010_FSC_Competition_Results_Skid_Pad_01.pdf>
18. Driverless student car: <https://ar5iv.labs.arxiv.org/html/1905.05150>
19. The wet pad: <https://www.formulastudent.de/pr/news/details/article/finally-the-first-dynamic-event-takes-places-today-skidpad-1>
20. *Student teams on their braking: <https://www.fsae.com/forums/archive/index.php/t-6584.html>
21. *Braking of a driverless student car: <https://webthesis.biblio.polito.it/18714/1/tesi.pdf>
