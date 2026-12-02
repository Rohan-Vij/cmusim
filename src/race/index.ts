import courseData from '../../data/race/course.json';
import { Course, type CourseData } from './core';
import { buildMarkers, type CourseMarkers } from './markers';
import { RaceController, type RaceApp, type RaceOptions } from './session';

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
  controller: RaceController;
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

export function installRace(app: RaceApp, opts: RaceOptions = {}): RaceInstall {
  const t0 = performance.now();
  const c = loadCourse();
  const markers = buildMarkers(c, (x, y) => app.terrain.heightAt(x, y));
  app.scene.add(markers.group);
  const controller = new RaceController(app, c, opts);
  if (new URLSearchParams(location.search).has('raceline')) markers.showLine(true);
  performance.measure('cm:race', { start: t0, end: performance.now() });
  dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'race' } }));
  return {
    course: c,
    markers,
    controller,
    update: (dt) => controller.update(dt),
    showLine: (on) => markers.showLine(on),
    botTimeTrial: (o) => controller.botTimeTrial(o),
    dispose() {
      controller.dispose();
      markers.dispose();
    },
  };
}
