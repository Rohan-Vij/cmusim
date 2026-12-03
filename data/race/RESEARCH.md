# Sweepstakes course: modelling brief

Research for the race mode: where every course feature is and what it looks like on Raceday, organised by course
section. Positions are given as course arc length `s` (metres along the current `data/race/course.json` centre line,
whose index 0 is 30.7 m before today's start) and/or local `(x, y)` (pipeline frame, x east, y north). `lat` is the
signed offset from the centre line, **positive = left** of the direction of travel. All `s` values were computed
against the current course.json, so they stay valid until the line itself is rebuilt.

**Applied.** `build_course.py` now places the lines from the landmarks below and the rebuilt line starts where Tech
St does, at the Margaret Morrison St junction, 12.0 m before the old index 0. Add 12.0 to every `s` in this brief to
get the value in today's course.json (start 18.1, T12 129.3 to 143.1, finish 1394.1).

Scope note: this brief covers geometry and appearance only. Rules are quoted only where they fix a painted line or
a piece of course furniture.

## Sources used

- **Sweepstakes Rules, Regulations and Procedures**, LaTeX source of the official rulebook, CMUBuggy/rules on GitHub,
  last commit "2026 rule change update" on 2026-08-14: https://github.com/CMUBuggy/rules (chapters cited below:
  [CourseDescription.tex](https://github.com/CMUBuggy/rules/blob/master/CourseDescription.tex),
  [Definitions.tex](https://github.com/CMUBuggy/rules/blob/master/Definitions.tex),
  [RaceRulesRegsProcs.tex](https://github.com/CMUBuggy/rules/blob/master/RaceRulesRegsProcs.tex),
  [CommonRaceFreeroll.tex](https://github.com/CMUBuggy/rules/blob/master/CommonRaceFreeroll.tex),
  [Awards.tex](https://github.com/CMUBuggy/rules/blob/master/Awards.tex),
  [BuggyReqs.tex](https://github.com/CMUBuggy/rules/blob/master/BuggyReqs.tex)). The BAA bylaws page points to this
  repo as the current rules: https://cmubuggy.org/news/references/sweepstakes-bylaws/
- BAA course reference: https://cmubuggy.org/reference/course, and the same page with its maps,
  https://cmubuggy.org/news/?p=7909 (segment maps, the Porter Hall window aerial and the elevation profile, hosted on
  photos.smugmug.com. They were viewed, not saved).
- BAA Raceday FAQ: https://cmubuggy.org/news/raceday/faq/
- Raceday video: "2026 CMU Buggy Raceday - Men's Finals Heat 4 (Spirit A | SDC A)",
  https://www.youtube.com/watch?v=zbc8pTmnlc4 (frames checked at race clock 0:00 to 2:11), and "Introduction To
  Buggy: The Buggy Course (2025)", https://www.youtube.com/watch?v=TPKQenBolWY (drone and ground shots of every
  section, plus its transcript).
- Google Street View (imagery from Sep 2022 and Nov 2024) at the positions listed in each section.
- OpenStreetMap: the repo's extract (`data/raw/aoi_-300_-780_+600_+280/osm.json`) plus node 303455197 (Bigelow statue),
  https://www.openstreetmap.org/node/303455197
- Repo: `public/data/buildings.json` footprints, `blender/reference/porter_hall/NOTES.md` and
  `blender/reference/baker_hall/NOTES.md` (lidar-fitted wall positions in the campus u/v grid).

---

## Course corrections for course.json

The current line follows the right streets. The club's satellite map draws the same route, including the
**Flagstaff Hill (east) carriageway** past the Bigelow monument
([chute map](https://photos.smugmug.com/photos/i-kJPXmSk/0/874b3588/O/i-kJPXmSk.png)). The section boundaries are
the problem. They were anchored on street junctions, but the rulebook defines every painted line from a building
landmark, and those landmarks put several boundaries 9 to 35 m from where course.json has them. The rulebook also
defines three **45 ft (13.72 m) transition zones** that course.json does not have.

| field | now | recommended | evidence |
|---|---|---|---|
| `start` (Lane 1 start line) | 30.7 | **6.0** | Hill 1 end line (below) minus the BAA's 365 ft (111.25 m). Lands at the north end of the Highmark Center frontage, just past the Margaret Morrison St zebra crossing (OSM node 3192430396, s -1.5). The rules place the line by "the northernmost Sweepstakes plaque in the sidewalk next to Highmark" ([CourseDescription.tex](https://github.com/CMUBuggy/rules/blob/master/CourseDescription.tex)). Raceday video shows the buggies lined up just past that crossing ([heat video, 1:20](https://www.youtube.com/watch?v=zbc8pTmnlc4)). The DEM height there (946.6 ft) matches the BAA profile's 945 ft start ([profile](https://photos.smugmug.com/photos/i-DbPCv4r/0/e3f88ccb/O/i-DbPCv4r.png)). |
| Lane 2 / Lane 3 start lines | none | 6.0 + 1.83 / 6.0 + 3.66 | Lane 2 starts 6 ft and Lane 3 12 ft south (downhill) of Lane 1, a stagger for the right turn onto Schenley Dr (CourseDescription.tex). |
| `hill1.to` (Hill 1 end line, Lane 1) | 142.0 | **117.2** | Rule: 14 ft 5 in (4.39 m) south of the line extending the north edge of the Hall of the Arts' south-east corner. That corner is the stair tower jog at (273.4, -471.6) in the OSM footprint (way 1002857138), which projects to s 112.9; adding 4.39 m gives 117.2. The rules call Hill 1 "approximately 410 feet", which is 365 ft plus the 45 ft transition, matching the BAA table. The old 142 is the Tech/Frew junction node, 25 m further on. |
| new `t12` (Hill 1-2 transition zone) | none | **117.2 to 130.9** | Each transition zone runs from a hill's end line to a line 45 ft further on (CourseDescription.tex "Zones"). Lanes 2 and 3 are shifted +1.83 and +3.66 m. |
| `hill2.from` | 142.0 | **130.9** | Hill 2 starts at the transition zone's end line. |
| `hill2.to` / `freeroll.from` (the usual release) | 206.3 | keep **~195 to 207** | The Hill 2 pushing zone legally runs to the Bigelow monument (below), but pushers let go between the crest and the Schenley Dr ladder crosswalk ([BAA course](https://cmubuggy.org/reference/course)). That crosswalk is OSM node 270186904 at s 206.7, so the current 206.3 is a good "latest release". 130.9 + 211 ft (BAA Hill 2 length) gives 195.2 as the typical release. |
| new `lanesEnd` | none | **345.1** | The three lanes run from the start to a line about 58 ft (17.7 m) east of the centre line of the gravel path from Schenley Dr to Circuit Rd. That path is OSM way 346090832 (surface=dirt), which meets the course at s 362.8. |
| new `bigelow` (legal Hill 2 / Hill 3 boundary) | none | **769.3**, at (-144.5, -533.0), lat +11.5 | Hill 2 ends at a line perpendicular to Schenley Dr through the centre of the Edward Manning Bigelow monument, and Hill 3 starts there. This line is not painted (CourseDescription.tex). The monument stands on a round grass island (OSM way 874465345, about 19 x 17 m) in the median. |
| `chute.flag` | 788.0 | keep 788 as the callout; put the **flagger stand at ~815 ± 20, left (outside) curb** | The chute flagger stands on the southern (outside) curb of Schenley Dr "just east of" its junction with Frew St, holding the flag out on a pole ([CommonRaceFreeroll.tex](https://github.com/CMUBuggy/rules/blob/master/CommonRaceFreeroll.tex)). In the 2026 video the buggy is "coming into the chute flag" about 7 s of race time before it is in the bale-lined turn. **Low confidence**: no photo fixes the stand to the metre. |
| `chute.apex` | 868.0 | keep | The Schenley Dr / Frew St OSM node. The racing line is not verified (see The Chute). |
| `chute.window0` | 998.0 | keep (the driveway edge is s 994 to 998) | Window 0 is the edge of the Porter / Scaife driveway ([BAA course](https://cmubuggy.org/reference/course)). The driveway crossing is OSM node 13419336561 at s 991.7, and Porter's SW corner (lidar, Porter NOTES) is at s 995.4. With 998, the BAA's Hill 3 length of 223 ft ends exactly at the rulebook's Hill 3 line below. |
| `hill3.to` (Hill 3 end line) | 1102.0 | **1066.7** | Rule: 60 ft (18.29 m) east of the centre line of the western-most doorway on Porter Hall's south side. That is the spine's Frew St door, OSM `entrance=yes` node 9255060570 at s 1047.9, with the spine axis at u 34.9 (s 1048.8) in the Porter NOTES; 1048.4 + 18.29 = 1066.7. The BAA gives "about 50 ft past the lower entrance" (1063.6). The old 1102 is the Porter/Baker party wall, 35 m too far. |
| `hill3.from` | 1034.0 | the legal zone starts at **769.3**; the pickup is dynamic | The Hill 3 pusher may touch the buggy anywhere from the monument line on, and waits on Frew St for the buggy to roll out (see Rollout). 1034 is Window ~11. Use it as a "latest pickup" if a fixed number is needed. |
| new `t34` | none | **1066.7 to 1080.4** | 45 ft transition zone. |
| `hill4.from` | 1102.0 | **1080.4** | |
| `hill4.to` (Hill 4 end line) | 1225.1 | **1204.5** | Rule: 60 ft west of the line extending Baker Hall's eastern-most face. The lidar-fitted Baker east gable is at u 209.2 (Baker NOTES, "gable on the east face (u 209.2)"), which is (103.4, -421.3) and projects to s 1222.8; 1222.8 - 18.29 = 1204.5. Gives Hill 4 = 124.1 m = 407 ft (BAA 404 ft). |
| new `t45` | none | **1204.5 to 1218.2** | 45 ft transition zone. |
| `hill5.from` | 1225.1 | **1218.2** | |
| `finish` | 1391.0 | **1382.2** | Rule: 5 ft 6 in west of the east face of the brick window-well wall on the Hall of the Arts' south side, and 19 ft 6 in (5.94 m) west of the first HoA corner east of that wall. The west face of the SE stair-tower block, (259.7, -478.2), projects to s 1388.1; 1388.1 - 5.94 = 1382.2. Independent check: Window 0 + 223 + 45 + 404 + 45 + 544 ft = 998 + 384.4 = 1382.4. Gives Hill 5 = 164.0 m = 538 ft (BAA 544 ft). The Street View pano at that point looks straight at the tower's west edge (Nov 2024, [pano](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=40.440570,-79.942562&heading=10)). **Medium confidence**: the window-well wall was not seen directly. |
| `length` | 1360.2 | 1376.2 (6.0 to 1382.2) | 1.8 % over the published 0.84 mi (1,352 m), or 4,418 ft (1,347 m). The difference is the freeroll, measured on the road centre line here rather than on a racing line. Don't stretch the hills to hide it; their lengths now match the published ones to within 7 m each. |
| `startWgs` / `finishWgs` | | 40.441604, -79.941634 / 40.440570, -79.942562 | From the recommended s. |

Build-script consequences, for whoever applies these (no code was changed):

- `build_course.py` keeps 30 m of road before the start. Tech St way 264432818 begins at the Margaret Morrison St
  junction, which is only about 18 m before the new start (s -12, the stop sign at OSM node 104683089), so the run-in
  clamps there. That is fine: on Raceday the street north of the start is the buggy staging area.
- The anchors should become the rule landmarks above: the HoA stair-tower north edge, the Porter spine door (OSM
  9255060570), the Baker east gable (Baker NOTES u 209.2), and the HoA tower west face for the finish. They replace
  `TOP_OF_TECH` and `PORTER_BAKER` plus published lengths.
- The derived positions in `phases.ts` (hill callouts, FINAL PUSH = finish - 60) move with the sections.
- Per-hill climb with the new boundaries, from course.json `z`: Hill 1 +6.1 m over 111.2 m (5.5 %); Hill 3 (Window 0
  to its line) +5.2 m over 68.7 m (7.5 %, the steepest, as the BAA says); Hill 4 +5.5 m over 124.1 m (4.4 %); Hill 5
  +2.4 m over 164.0 m (1.5 %); freeroll from the 206.7 release to the apex -17.6 m over 661 m (about -2.7 % on
  average). The BAA profile has the same shape: start 945 ft, crest 972 ft just inside Hill 2, low point 909.5 ft at
  the Chute, finish 968 ft ([profile](https://photos.smugmug.com/photos/i-DbPCv4r/0/e3f88ccb/O/i-DbPCv4r.png)).

### Transition-zone lines (the hand-off markers to paint and to use in gameplay)

All are white transverse lines across the full road or lane. Each zone is 45 ft long and "as wide as the street or
lane on which it is located". Inside it the outgoing and incoming pushers may both touch the buggy
([Definitions.tex](https://github.com/CMUBuggy/rules/blob/master/Definitions.tex)). A pusher's position is
the front of their forward-most foot. A pusher may touch the buggy only on their own hill or in the transition zone
with the same number, and the Hill 5 pusher must be touching it when the nose crosses the finish
([RaceRulesRegsProcs.tex](https://github.com/CMUBuggy/rules/blob/master/RaceRulesRegsProcs.tex) "Pushing"). The
course video puts it simply: "Transitions must take place between the designated markers"
([intro video](https://www.youtube.com/watch?v=TPKQenBolWY)).

| line | s (Lane 1 / centre) | (x, y) | notes |
|---|---|---|---|
| start, Lane 1 / 2 / 3 | 6.0 / 7.8 / 9.7 | (328.0, -377.1) | staggered 6 ft per lane; measured to the edge farthest from Hill 1 |
| Hill 1 end = T12 start, Lane 1 / 2 / 3 | 117.2 / 119.0 / 120.9 | (292.3, -482.4) | per lane, painted across that lane only |
| T12 end = Hill 2 start | 130.9 / 132.7 / 134.6 | (288.0, -495.4) | |
| Hill 2 end (Bigelow) | 769.3 | (-137.4, -523.9) | **not painted** |
| Hill 3 end = T34 start | 1066.7 | (-55.0, -409.3) | full width of Frew St |
| T34 end = Hill 4 start | 1080.4 | (-41.8, -412.8) | |
| Hill 4 end = T45 start | 1204.5 | (78.1, -445.0) | |
| T45 end = Hill 5 start | 1218.2 | (91.3, -448.5) | |
| finish | 1382.2 | (249.4, -492.0) | measured to the edge nearest Hill 5 |

---

## Painted markings (whole course)

- Lines are white (or another easily visible colour), **2 to 6 in (5 to 15 cm) wide**. Measurements are to their
  centre lines, except the start line (edge farthest from Hill 1) and the finish line (edge nearest Hill 5)
  ([CourseDescription.tex](https://github.com/CMUBuggy/rules/blob/master/CourseDescription.tex) "Lines").
- Painted for Raceday: the lanes on Hills 1 and 2, the start line, the finish line, and the start and end of each of
  the three transition zones. They are painted at least two weeks before the races
  ([RaceRulesRegsProcs.tex](https://github.com/CMUBuggy/rules/blob/master/RaceRulesRegsProcs.tex) "Lane and Zone
  Markings").
- **Lanes**: three lanes, each **7 ft (2.13 m)** wide, with lane lines **3.0 to 3.5 in (8 to 9 cm)** thick. Lane 1
  is the westernmost (on the right going south), then Lane 2, then Lane 3. On Tech St, Lane 1's right edge is
  **6 ft 6 in (1.98 m)** from the west curb, narrowing to **4 ft** at the closest approach about halfway between Frew
  St and Schenley Dr. On Schenley Dr, Lane 1's right edge is **8 ft (2.44 m)** south of the north curb. A single
  line perpendicular to Schenley Dr ends the lanes at s 345.1 (CourseDescription.tex "Lanes"). The three lanes
  span 21 ft (6.40 m). With today's 8.5 m corridor centred on the road, the lane centres would sit at lat -1.2 m
  (Lane 1), +0.9 m (Lane 2) and +3.1 m (Lane 3). Check the real curb-to-curb width of Tech St (it has bike
  shoulders) before relying on that.
- In video, the lane lines on Hills 1 and 2 are bright white and curve with the street, and the transition line
  crosses all three lanes ([intro video, "Hill 2" shot](https://www.youtube.com/watch?v=TPKQenBolWY)). At the start a
  white mark (an arrow or V) is painted in the lane just behind the start line
  ([heat video, start](https://www.youtube.com/watch?v=zbc8pTmnlc4)).
- At the finish, the overhead finish camera shows a plain **white line across the whole road (not chequered)**, a
  standard bike-lane symbol just before it, and large painted white numerals just after it (they look like a year,
  "2024"; unverified) ([heat video, finish](https://www.youtube.com/watch?v=zbc8pTmnlc4)).
- Permanent city markings the buggies run over: double yellow centre lines on Schenley Dr and Frew St, white edge
  and bike-lane lines (added to Schenley Dr in 2014, "from around the stop sign" to "past the chute flag"), green
  bike paint near crosswalks ([BAA 2014](https://cmubuggy.org/news/?p=3139)), sharrows and bike symbols on Frew St,
  angled-parking ladder striping and a blue disabled-parking symbol on the Flagstaff carriageway, and yellow stall
  ticks on Frew St's north side ([intro video, drone shots](https://www.youtube.com/watch?v=TPKQenBolWY)).

## Course furniture common to every section

- **Hay bales.** About 300 bales in the fall and another 300 in the spring, with **two layers lining both sides of
  the Chute**. The Safety Chairman sets any other locations. Hay rather than straw, because it holds up longer. They
  go out an hour before each roll and come off within 30 minutes after
  ([CommonRaceFreeroll.tex](https://github.com/CMUBuggy/rules/blob/master/CommonRaceFreeroll.tex) "Hay Bales").
  Appearance in 2026 video: plain unwrapped straw-gold small square bales, laid long side along the curb, **two
  high**, as a continuous wall on both curbs of the Chute and up Frew St past the s 921 crosswalk. Single bales
  also wrap tree trunks and posts on the grass verge of the approach. Dimensions are not in any source; a standard
  small square bale is about 0.9-1.0 x 0.46 x 0.36 m (assumption).
- **Barricades and road-closed signs.** Placed at least at: Margaret Morrison St at Tech St; Frew St east of Tech St;
  Schenley Dr just east of Tech St; Circuit Rd at Schenley Dr; Panther Hollow Rd at Schenley Dr; Schenley Dr at the
  east end of the Schenley Bridge near Frew St; and the Scaife Hall driveway at Frew St. The bridge barricade must
  leave room on the bridge's north side so that **a buggy that misses the Chute can run straight on across the
  bridge in the right-hand lane** (CommonRaceFreeroll.tex "Barricades"). Street View shows orange-and-white striped
  Type III "ROAD CLOSED" barricades at the foot of Frew St
  ([pano](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=40.440816,-79.948031&heading=40)).
- **Crowd-control barriers**: ropes on stanchions, or held by marshals. They run on **both sides of Hill 2 from the
  1-2 transition zone to the end of the lanes**, 3 ft outside the outermost lane edges (so s 117 to 345). On Hill 5
  they run along the **north side only, from about 200 ft (61 m) before the finish to the finish**, level with the
  north curb (s 1321 to 1382)
  ([RaceRulesRegsProcs.tex](https://github.com/CMUBuggy/rules/blob/master/RaceRulesRegsProcs.tex) "Crowd Control
  Barriers"). At the finish they are white posts with chain or rope, seen on both curbs
  ([heat video, finish](https://www.youtube.com/watch?v=zbc8pTmnlc4)).
- **People in hi-vis.** Course marshals wear reflective vests and carry flags (at least two per organisation). BAA
  representatives wear red BAA jackets ([FAQ](https://cmubuggy.org/news/raceday/faq/)). Signal flaggers stand on the
  curb with flags on extension poles. Every flagger also carries a **yellow stop flag with a large black X**
  (CommonRaceFreeroll.tex "Signal Flaggers").
- **Vehicles.** A lead car stays several hundred feet ahead of the leading buggy and a follow car about 100 ft behind
  the last one, both pickups or convertibles (RaceRulesRegsProcs.tex "Vehicles"). In 2026 these were a white pickup
  and a dark-blue Ford F-150 ([heat video](https://www.youtube.com/watch?v=zbc8pTmnlc4);
  [intro video](https://www.youtube.com/watch?v=TPKQenBolWY)).
- **Jumbotrons.** Two live-broadcast screens with commentary: one at the **top of the hill** (Tech St / Frew St /
  Schenley Dr, by the Hall of the Arts) and one in the **Chute** ([FAQ](https://cmubuggy.org/news/raceday/faq/)). In
  the heat video the top-of-hill screen is a dark screen on a trailer rising above the crowd at the head of Tech St.
  Its exact position is not fixed; about s 120 to 150, west side (estimate). The broadcast is also streamed at
  cmubuggy.org/live.

---

## Section 1: Start and Hill 1 (Tech St, s 6.0 to 117.2)

- **Road**: Tech St, about 5.5 % uphill, heading 199 deg (SSW). Concrete curbs and sidewalks on both sides. Highmark
  Center (glass and brick, with an entrance plaza of wide steps and planting beds) on the east side, Margaret
  Morrison Carnegie Hall on the north-west, then Posner Hall and the Hall of the Arts on the west side further up
  (Street View Nov 2024,
  [pano](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=40.441604,-79.941634&heading=95)).
  The Highmark plinth along Hill 1 is a tall blank white-concrete wall with a sidewalk railing in front
  ([heat video, 0:14](https://www.youtube.com/watch?v=zbc8pTmnlc4)).
- **Start**: zebra crosswalk across Tech St at the Margaret Morrison St junction (OSM 3192430396, s -1.5), stop sign on
  the Highmark NW corner, start lines just past the crosswalk, three lanes. The Starter stands **just to the right of
  Lane 1** looking south (the west curb) with a starting gun
  ([RaceRulesRegsProcs.tex](https://github.com/CMUBuggy/rules/blob/master/RaceRulesRegsProcs.tex) "Starter"). A course
  judge stands on the Lane 3 side. Buggies sit stationary on the line with only the Hill 1 pusher touching them.
- **Staging**: teams prepare buggies in trucks and tents in assigned areas near the start, currently squeezed by the
  Highmark Center
  ([AppendixYearly.tex](https://github.com/CMUBuggy/rules/blob/master/AppendixYearly.tex) "Highmark Center
  Construction"). Video shows white pop-up canopies on the Highmark corner and rental box trucks (a yellow Penske
  truck) on Margaret Morrison St ([heat video, start](https://www.youtube.com/watch?v=zbc8pTmnlc4)). Spectators must
  stay out of the trucks and tents ([FAQ](https://cmubuggy.org/news/raceday/faq/)).
- **Crowd**: packed 3 to 5 deep on both start-line sidewalks, and lining both sidewalks up Hill 1
  ([heat video](https://www.youtube.com/watch?v=zbc8pTmnlc4)).
- After the race, the drop brake test runs on Hill 1: buggies roll downhill from rest toward the start lines
  ([FAQ](https://cmubuggy.org/news/raceday/faq/)).

## Section 2: Hill 1-2 transition and Hill 2 (s 117.2 to ~207)

- T12 at s 117.2 to 130.9 (per lane). The judges' video tapes of transition zones 1-2, 3-4 and 4-5 come from course
  judges stationed at each zone (RaceRulesRegsProcs.tex "Judges", "Tape Review"), so model a judge with a camera
  at each zone.
- Tech St crosses Frew St at s 133.9 (crosswalk OSM 1022073982, stop sign OSM 13419287067 at s 130). It crests at the
  Tech St / Schenley Dr junction at s ~172 (z 25.13, the highest point), with another stop sign at s 164. From there
  the course swings right onto Schenley Dr westbound, and the lane lines curve with it.
- **Appearance**: stop sign with a yellow "opposing traffic does not stop" type plaque on the right at the crest;
  spectators lined along the left behind the rope, sitting on the right curb; the lead pickup waiting ahead
  ([heat video, 0:19](https://www.youtube.com/watch?v=zbc8pTmnlc4)). Schenley Dr beyond is grey asphalt with heavy
  crack sealing, white edge lines, grass verges, big oaks and a wooden utility pole on the right (Street View Nov
  2024, [pano](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=40.440185,-79.942247&heading=270)).
- **Release**: the Hill 2 pusher lets go between the crest and the Schenley Dr ladder crosswalk (s 206.7), which has
  a pedestrian-crossing sign ([heat video, 0:29](https://www.youtube.com/watch?v=zbc8pTmnlc4)). The top of the hill
  is a headline viewing spot, because Hill 1, the Hill 2 crest and the start of the freeroll can all be seen from
  there ([FAQ](https://cmubuggy.org/news/raceday/faq/)).

## Section 3: Freeroll on Schenley Dr (s ~207 to ~800)

- **End of lanes** at s 345.1 (x 142.7, y -623.8), 17.7 m before the dirt path to Circuit Rd (s 362.8). West Circuit
  Rd branches off at s ~302 (stop sign at s 304.6, on the side road).
- **Road**: two-lane park road with double yellow centre line and white edge or bike-lane lines, extensively
  crack-sealed (long black "tar snake" lines all over the asphalt in the drone shots). Parallel parking on both sides
  on the lower stretch, which is posted no-parking for races. A mortared rubble-stone retaining wall and a concrete
  sidewalk run along the inside of the S-bends; dense deciduous woods line both sides, with orange barricades at the
  side roads ([intro video, Freeroll drone](https://www.youtube.com/watch?v=TPKQenBolWY);
  [heat video, 0:37 to 0:49](https://www.youtube.com/watch?v=zbc8pTmnlc4); Street View Nov 2024,
  [pano](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=40.4389,-79.9452&heading=260)).
  Buggies use the full road width, crossing the centre line.
- Lowest part of the woods section: the Panther Hollow Rd junction (s ~592, stop signs OSM 6718695855 / 2766492992).
  The course video calls "the stop sign time" a key freeroll split ([intro video
  transcript](https://www.youtube.com/watch?v=TPKQenBolWY)). This is probably that stop sign, but that is
  **inferred, not stated**.
- **Spectators**: sparse, in small groups on the verges and the Flagstaff Hill slope
  ([heat video](https://www.youtube.com/watch?v=zbc8pTmnlc4)).
- **Phipps / transition flag**: the Schenley Dr split at s ~685 (OSM node 302450094), with a marked crosswalk at
  the Phipps entrance (OSM 874465339). The **transition flagger** stands on the southern (Phipps-side) curb "in
  the vicinity of the crosswalk and Phipps main entrance" and signals the driver to move from the right side of the
  road to the left before the monument, which sets up the outside line for the right-hand Chute (CommonRaceFreeroll.tex
  "Signal Flaggers").
- **Flagstaff carriageway (s 685 to 868)**: Street View shows a two-way road with a double yellow line, **angled
  parking along its west (median) side** (cleared for races), a grassy Flagstaff Hill bank and trees on the east, and
  the Cathedral of Learning on the skyline ahead (Sep 2022,
  [pano](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=40.440544,-79.947608&heading=304)).
- **Bigelow monument**: a statue on a tall granite pedestal, on its round grass island at (-144.5, -533.0), 11.5 m
  left of the line at s 769.3. Spectators cluster under the trees around it, and a purple Spring Carnival banner
  stands nearby ([heat video, 0:57](https://www.youtube.com/watch?v=zbc8pTmnlc4)).

## Section 4: The Chute (flag ~s 800-830, apex s 868, exit up Frew St to ~930)

- **Geometry**: Schenley Dr heads 304 deg (NW) toward the Schenley Bridge. The course turns about 100 deg right
  onto Frew St (heading 44 deg) at the junction node s 868 (-214.7, -464.6), the lowest point of the course (z 5.0 at
  s 880; profile 909.5 ft). The Chute is "the sharp right-hand turn from Schenley Drive onto Frew Street"
  ([Definitions.tex](https://github.com/CMUBuggy/rules/blob/master/Definitions.tex)). Its start is marked by the
  flagger and it ends at the lower edge of Porter Hall, Window 0 ([BAA course](https://cmubuggy.org/reference/course)).
  It is where buggies are fastest and where most accidents happen ([intro video
  transcript](https://www.youtube.com/watch?v=TPKQenBolWY)).
- **Racing line**: not verified. course.json uses an 18 m fillet, but the junction's asphalt is much wider than one
  lane (a broad flat apron where the two carriageways, the Frew St Extension, OSM 311537787, and the bridge approach
  meet), so a 25 to 35 m line is plausible. Check it against an aerial before changing anything.
- **Outside of the turn (left)**: the **Schenley Bridge** straight ahead, with a white concrete balustrade and tall
  grey lamp standards (Nov 2024,
  [pano](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=40.440695,-79.947902&heading=320)), and the
  emergency run-off lane across the bridge (see Barricades). On Frew St the left side drops toward Junction Hollow
  behind a low concrete barrier or wall (Street View,
  [pano](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=40.440816,-79.948031&heading=40)).
- **Inside of the turn (right)**: the **gazebo**, a white open pavilion with a green roof, on the lawn at the
  Frew/Schenley corner, beside a stop sign, red-brick paths and shrubs, with Flagstaff Hill's lawn rising behind it.
  It shows in both Street View panos above. "Rolling the gazebo" means a buggy stopping at or near this corner
  ([BAA course](https://cmubuggy.org/reference/course)). A "Frew St" street sign and a "ONE WAY" sign stand at the
  corner ([heat video, 1:47 inset](https://www.youtube.com/watch?v=zbc8pTmnlc4)).
- **Hay bales**: two-high straw walls along **both** curbs through the turn and up Frew St beyond the s 921 crosswalk
  (OSM 270624664), plus single bales around tree trunks on the approach verge
  ([CommonRaceFreeroll.tex](https://github.com/CMUBuggy/rules/blob/master/CommonRaceFreeroll.tex);
  [heat video, 1:05 to 1:19](https://www.youtube.com/watch?v=zbc8pTmnlc4)). Suggested extent: outside (left) curb
  s ~800 to 930, inside (right) curb s ~840 to 930. At 2 layers of 0.95 m bales, that is about 460 bales, which
  fits the 300-per-season supply plus reuse. Today `src/race/markers.ts` puts bales on the outside only (s 798 to 903,
  two high only within 22 m of the apex) and a red/white plastic barrier run on the inside. No plastic barriers
  appear in the 2026 coverage; the inside is bales too.
- **Officials**: the chute flagger (outside curb, flag on a pole over the road), a course judge with the chute
  flaggers on Schenley Dr, and **two judges at the Chute, one on each side** (RaceRulesRegsProcs.tex "Judges"). EMS
  and the follow car stop here after crashes.
- **Crowd**: the densest on the course. A solid crowd 5 to 10 deep on the Flagstaff Hill lawn behind the inside
  bales, and more along the outside sidewalk and up Frew St's north sidewalk. There is a Jumbotron here
  ([heat video, 1:12 and 1:19](https://www.youtube.com/watch?v=zbc8pTmnlc4);
  [FAQ](https://cmubuggy.org/news/raceday/faq/)). Older coverage notes the Chute was less crowded than the finish on
  some years ([2009 wrap-up](https://cmubuggy.org/files/RacedayWrapup2009.pdf), via search summary).
- A vertical CMU banner hangs on the light pole on the inside of the Frew St exit
  ([heat video, 1:19](https://www.youtube.com/watch?v=zbc8pTmnlc4)).

## Section 5: Rollout along Porter Hall (s ~930 to the Hill 3 pickup)

- **Window scale**: the BAA's labelled aerial of Porter Hall's south face marks **Window 0** at the Porter/Scaife
  driveway edge, **Windows 1 to 9** at the west wing's arched windows, then **"the plug"** and **"the stairs"** (the
  spine's front stair) ([aerial](https://photos.smugmug.com/photos/i-cc8ndwD/0/de4d4ff8/O/i-cc8ndwD.jpg)). The west
  wing has 11 bays at a 3.6 m pitch (Porter NOTES, "11 bays (pitch 3.6)"). Window n is therefore at about
  **s = 998.2 + 3.6 (n - 1)**:

  | mark | s | x, y on the centre line |
  |---|---|---|
  | Window 0 (driveway edge) | 994 to 998 | (-121.4, -391.5) at 998 |
  | Window 4 | 1009.0 | (-110.8, -394.4) |
  | Window 7 (new fire plug in the grass just before it) | 1019.8 (plug ~1018) | (-100.3, -397.1) |
  | Window 10 (pre-2023 hydrant, "rolling the plug") | 1030.6 | (-89.9, -399.9) |
  | the stairs (spine front stair, OSM steps 1569847711) | 1041 to 1051 | (-72.7, -404.5) at 1048.4 |

  Rollout terms: "rolling the plug" was an excellent rollout before the 2023 Frew St rework, and "rolling the stairs"
  is today's equivalent, usually because the Hill 3 pickup came late
  ([BAA course](https://cmubuggy.org/reference/course)). The BAA's alumni data dump logs speeds "just before the
  chute and at the fourth window of Porter Hall", measured from high-speed video at landmarks
  ([BAA, Nov 2015](https://cmubuggy.org/news/?p=3521)). Window 0 is also used as a timing point by some
  organisations ([BAA course](https://cmubuggy.org/reference/course)).
- **Frew St, north side (on the left going east)**: Porter Hall's cream
  brick west wing with tall arched windows. After the 2023 rework, in front of it: a planted strip and rain garden
  with large boulders and short black bollards, a concrete sidewalk, and a parallel-parking lane along the curb.
  Near Scaife there is a red-painted no-parking curb at the driveway (Nov 2024,
  [pano](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=40.441474,-79.946931&heading=60);
  [intro video, Hill 3](https://www.youtube.com/watch?v=TPKQenBolWY)).
- **Frew St, south side (right going east)**: a two-way protected bike lane with **dense yellow flex posts**. They
  form a near-continuous picket at the Chute exit near Scaife, then become spaced posts. Beyond them is Flagstaff
  Hill's lawn with trees. The posts were still in place on Raceday 2026
  ([intro video](https://www.youtube.com/watch?v=TPKQenBolWY); [heat video](https://www.youtube.com/watch?v=zbc8pTmnlc4)).
  OSM tags Frew St with `cycleway:left:separation=flex_post` (way 1022073978). The Schenley Dr posts are removable,
  unscrewed each morning before rolls ([BAA 2014](https://cmubuggy.org/news/?p=3139)).
- **Crosswalks**: s 991.7 (Scaife driveway), s 1049.9 (Porter stairs, marked). **Crowd**: 1 to 2 deep along the north
  sidewalk, groups on the south lawn ([heat video, 1:27](https://www.youtube.com/watch?v=zbc8pTmnlc4)).

## Section 6: Hills 3, 4 and 5 on Frew St (s ~998 to 1382.2)

- **Hill 3** (Window 0 to s 1066.7, 7.5 %) is the steepest and shortest push. **T34** runs s 1066.7 to 1080.4 in
  front of Porter's east wing.
- **Hill 4** (s 1080.4 to 1204.5, 4.4 %) runs along Baker Hall. Its grade changes sharply along its length, steep
  low and flatter high ([BAA course](https://cmubuggy.org/reference/course)). **T45** runs s 1204.5 to 1218.2, just
  west of Baker's east gable.
- **Hill 5** (s 1218.2 to 1382.2, 1.5 %) is the longest and flattest. It passes Hunt Library and the Peace Garden to
  the finish at the Hall of the Arts. The final pusher must have a hand on the pushbar as the nose crosses the line
  ([intro video transcript](https://www.youtube.com/watch?v=TPKQenBolWY)).
- **South side of Hills 4 and 5**: a steep wooded bank down toward the park, fenced along the street with a **tall
  black chain-link fence with dark privacy screening**, with yellow flex posts at the bike-lane edge. There are no
  spectators on this side ([heat video, 1:57 to 2:06](https://www.youtube.com/watch?v=zbc8pTmnlc4)).
- **North side**: sidewalk with pay-parking and disabled-parking signs, parked-car lane (cleared), lawns with
  boulders, and Hunt Library and the Hall of the Arts frontages. Spectators line it 1 to 3 deep, building toward the
  finish ([heat video](https://www.youtube.com/watch?v=zbc8pTmnlc4);
  [intro video, Hill 5 drone](https://www.youtube.com/watch?v=TPKQenBolWY)).
- **Tents**: a row of **white pop-up tents along Frew St's north side near the finish**, one with a red "... Tent"
  banner, which is the BAA tent "near the finish line" ([heat video, 2:03](https://www.youtube.com/watch?v=zbc8pTmnlc4);
  [FAQ](https://cmubuggy.org/news/raceday/faq/)). Light-blue Spring Carnival banners hang on the street-light
  poles near the finish ([heat video, 1:57](https://www.youtube.com/watch?v=zbc8pTmnlc4)).
- Lead car protocol: when the leading buggy passes Porter, the lead car speeds ahead to clear Frew St and drop the
  Head Judge at Hill 5 and the finish
  ([RaceRulesRegsProcs.tex](https://github.com/CMUBuggy/rules/blob/master/RaceRulesRegsProcs.tex) "Lead Car").

## Section 7: Finish (s 1382.2, in front of the Hall of the Arts)

- **Line**: white, full road width, at (249.4, -492.0), perpendicular to Frew St (heading 106 deg). See the
  corrections table for how it is located.
- **Timing**: an electronic timing system from a race-timing vendor is primary. The backup is at least two manual
  timers per entry, standing **on a platform several feet high on the north sidewalk, in line with the finish
  line**, usually a **flatbed truck parked parallel to the course** that also holds Sweepstakes equipment
  ([RaceRulesRegsProcs.tex](https://github.com/CMUBuggy/rules/blob/master/RaceRulesRegsProcs.tex) "Timers",
  "Finish Line Truck"). An **overhead finish camera** looks straight down on the line
  ([heat video, 2:10.95 frame](https://www.youtube.com/watch?v=zbc8pTmnlc4)), so there is a boom or truss over it.
  The structure itself is not visible in the frames checked.
- **Crowd**: the biggest single crowd at the finish on finals day, behind stanchion-and-chain barriers on both
  curbs ([heat video](https://www.youtube.com/watch?v=zbc8pTmnlc4); [2009
  wrap-up](https://cmubuggy.org/files/RacedayWrapup2009.pdf), via search summary). The Frew St / Tech St junction at
  s ~1397 is just past the line, with a crosswalk at s 1404.3. The road beyond it (and Frew St east of Tech) is
  barricaded.
- **Compared with what the game draws today** (`src/race/markers.ts`): start and finish gantries with banners and a
  chequered finish line. The real finish line is plain white, and no start gantry appears in the 2026 coverage.
  The start is a painted line with the Starter on the curb.

---

## Gaps worth a follow-up pass

- The exact Chute racing line and turn radius, and where the outside bale wall starts. This needs an aerial
  or drone still with the bales in place.
- The chute flagger's stand and the top-of-hill and Chute Jumbotron positions, to the metre.
- The real curb-to-curb width of Tech St (it decides the three lane offsets) and the manholes and drains in the
  lanes on Tech St, Schenley Dr and Frew St. The sources don't list them; a Street View walk with the
  landscape-area tooling would.
- The window-well wall at the finish, to confirm 1382.2 to within a metre.
