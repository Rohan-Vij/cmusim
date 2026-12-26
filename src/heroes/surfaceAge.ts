/**
 * How weathered a hero's masonry looks, 0..1, by OSM id. The facade shader (cmWallWeather in
 * src/render/shaderchunks.ts) reads it per vertex, packed with the masonry code in cmRM.z (packMasonry below):
 *   0    just finished or washed: no streaks or splash band to speak of (Tepper, TCS, Scott)
 *   0.5  an ordinary building some decades old (the default)
 *   1    a century of mill-town soot left on the stone (the Carnegie museums)
 * Above ~0.55 soot and stone-to-stone tone differences come in. Set from the construction and renovation years in the manifests' notes.
 */
export const DEFAULT_AGE = 0.5;
const AGE: Record<string, number> = {
  'way/154257481': 1, // carnegie_natural_history
  'way/154257484': 1, // carnegie_music_hall
  'way/104206036': 1, // bellefield_church_tower
  'way/154464647': 1, // pitt_music_building
  'way/31899524': 0.9, // carnegie_library_oakland
  'way/302715370': 0.9, // bellefield_boiler_plant
  'way/27551077': 0.9, // hamerschlag_hall
  'way/27590907': 0.85, // baker_hall
  'way/27549961': 0.85, // porter_hall
  'way/27574545': 0.85, // doherty_hall
  'way/27591314': 0.85, // margaret_morrison
  'way/27591225': 0.85, // cfa
  'way/121054622': 0.85, // st_nicholas_cathedral
  'way/220387395': 0.85, // pittsburgh_athletic_association
  'way/25795368': 0.75, // mellon_institute
  'way/27591096': 0.75, // hamburg_hall
  'way/104431158': 0.75, // st_paul_cathedral
  'way/104431161': 0.75, // st_paul_cathedral_rectory
  'way/121051329': 0.75, // stephen_foster_memorial
  'way/121051838': 0.75, // first_baptist_church
  'way/158307506': 0.75, // rodef_shalom
  'way/544174671': 0.75, // central_catholic
  'way/154108395': 0.75, // bellefield_hall
  'way/30678681': 0.75, // heinz_memorial_chapel
  'way/30678664': 0.7, // cathedral_of_learning
  'relation/21724639': 0.7, // wean_hall
  'way/154905396': 0.7, // information_sciences_building
  'way/154245869': 0.7, // william_pitt_union
  'way/154203128': 0.7, // pitt_alumni_hall
  'relation/2311531': 0.7, // pps_admin_building
  'way/154268802': 0.7, // posvar_hall
  'way/44157445': 0.62, // webster_hall
  'way/544174646': 0.62, // park_mansions
  'way/27591104': 0.62, // smith_hall
  'way/27591703': 0.62, // mudge_house
  'relation/2785563': 0.62, // phipps_conservatory
  'way/152567349': 0.62, // fairfax_apartments
  'way/544174675': 0.62, // morewood_gardens
  'way/154400669': 0.62, // clapp_hall
  'way/544174673': 0.62, // wqed
  'way/27591450': 0.62, // boss_house
  'way/27591456': 0.62, // mcgill_house
  'way/27591482': 0.62, // scobell_house
  'way/27591484': 0.62, // welch_house
  'way/545283494': 0.62, // fifth_4721
  'way/535897424': 0.62, // oakland_post_office
  'way/173057992': 0.62, // craig_201
  'way/173058901': 0.62, // craig_317_319
  'way/543159691': 0.62, // filmore_4615
  'way/172662340': 0.62, // craig_411
  'way/27574406': 0.35, // purnell
  'way/27590641': 0.35, // roberts_hall
  'way/27574394': 0.35, // cohon_uc
  'way/27591241': 0.35, // posner_hall
  'way/121060908': 0.35, // hillman_library
  'way/27591488': 0.35, // henderson_house
  'way/27591352': 0.35, // resnik_house
  'way/1002857138': 0.35, // hall_of_the_arts
  'way/27551590': 0.35, // newell_simon
  'way/154387896': 0.35, // craig_hall
  'way/154400668': 0.35, // life_science_annex
  'relation/21724637': 0.2, // gates_hillman
  'way/27591069': 0.2, // cic
  'way/44150736': 0.2, // rand_building
  'way/739910512': 0.2, // residence_on_fifth
  'way/34262288': 0.2, // craig_300
  'way/27630031': 0.2, // greek_house_27630031
  'way/27630032': 0.2, // greek_house_27630032
  'way/27630033': 0.2, // greek_house_27630033
  'way/27550292': 0.05, // scaife_hall
  'way/1001941217': 0.05, // ansys_hall
  'relation/22228892': 0.05, // highmark_center
  'way/392348779': 0.05, // phipps_csl
  'way/121054817': 0.05, // craig_400
  'way/879491687': 0.05, // zupanic_stem
  'way/1000419332': 0.05, // tartans_pavilion
  'way/839133827': 0.05, // schenley_plaza_pavilion
  'way/583510520': 0, // tepper
  'way/946491335': 0, // tcs_hall
  'relation/13441031': 0, // scott_hall
  'way/1203786280': 0, // forbes_beeler_apartments
  'way/1007453778': 0, // fifth_clyde
  'way/1511149577': 0, // construction_1511149577
  'node/1704446281': 0, // walking_to_the_sky
};

export const surfaceAge = (osm: string) => AGE[osm] ?? DEFAULT_AGE;

/** how dark water marks are under a ledge at that age (src/heroes/ledges.ts): none on a new building */
export const streakStrength = (age: number) => (age < 0.3 ? 0 : 0.13 + 0.14 * age);

/** cmRM.z: the masonry code (materialLibrary.ts masonryCode) with the age as its fraction, code - 0.4 .. code + 0.4 (0 stays 0). */
export const packMasonry = (code: number, age: number) => (code > 0 ? code - 0.4 + 0.8 * Math.min(1, Math.max(0, age)) : 0);
