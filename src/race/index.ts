import courseData from '../../data/race/course.json';
import { Course, type CourseData } from './core';
import { handoffZones } from './handoff';
import { buildGuide, type CourseGuide } from './guide';
import { buildMarkers, type CourseMarkers } from './markers';
import { RaceController, type RaceApp, type RaceOptions } from './session';
import { StreetRace, type StreetOptions } from './street';

/**
 * Buggy race mode (its own chunk). The Sweepstakes course (data/race/course.json), its markers, the race lobby and
 * HUD, and the controller that runs online races (shared key 'race', server/keys/race.mjs) or an offline time trial.
 *
 * Wiring (src/main.ts), before the warm-up so the markers' programs compile in the loader:
 *   const race = await import('./race').then((m) => m.installRace(api-like app, { shared, players, spawnBuggy, name }));
 *   scene already gets race.markers.group (added here); in the render loop, after player.update(dt): race.update(dt)
 *   api.race = race;
 */

export { COURSE_KERB_FREE } from './core';

export interface RaceInstall {
  course: Course;
  markers: CourseMarkers;
  /** the in-race chevrons and next-gate marker (src/race/guide.ts) */
  guide: CourseGuide;
  controller: RaceController;
  /** the race car's race in the streets, with its traffic (src/race/street.ts); null without a car to race */
  street: StreetRace | null;
  /** in either race, from the grid to the finish */
  readonly busy: boolean;
  /** per frame, after the player controller */
  update(dt: number): void;
  /** draped course line (overlay / debug) */
  showLine(on: boolean): void;
  /** deterministic offline bot time trial on the real terrain (tests) */
  botTimeTrial(opts?: { dt?: number; maxTime?: number }): ReturnType<RaceController['botTimeTrial']>;
  dispose(): void;
}

let course: Course | null = null;

export function loadCourse(): Course {
  return (course ??= new Course(courseData as unknown as CourseData));
}

export function installRace(app: RaceApp, opts: RaceOptions & { street?: Pick<StreetOptions, 'spawnCar' | 'road' | 'clearTraffic'> } = {}): RaceInstall {
  const t0 = performance.now();
  const c = loadCourse();
  const markers = buildMarkers(c, (x, y) => app.terrain.heightAt(x, y), handoffZones(c));
  app.scene.add(markers.group);
  const guide = buildGuide(c, (x, y) => app.terrain.heightAt(x, y));
  app.scene.add(guide.group);
  const controller = new RaceController(app, c, opts);
  controller.setGuide(guide);
  const street = opts.street ? new StreetRace(app, {
    ...opts.street, shared: opts.shared, players: opts.players, name: opts.name ?? (() => 'Racer'), hud: controller.hud,
    guide: (sc, ground, style) => { const g = buildGuide(sc, ground, style); app.scene.add(g.group); return g; }, changed: () => controller.refreshLobby(),
  }) : null;
  controller.street = street;
  if (new URLSearchParams(location.search).has('raceline')) markers.showLine(true);
  performance.measure('cm:race', { start: t0, end: performance.now() });
  dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'race' } }));
  return {
    course: c,
    markers,
    guide,
    controller,
    street,
    get busy() { return controller.phase !== 'idle' || (!!street && street.phase !== 'idle'); },
    update: (dt) => { controller.update(dt); street?.update(dt); if (street) markers.showBarricades(street.phase === 'idle'); },
    showLine: (on) => markers.showLine(on),
    botTimeTrial: (o) => controller.botTimeTrial(o),
    dispose() {
      street?.dispose();
      controller.dispose();
      guide.dispose();
      markers.dispose();
    },
  };
}
