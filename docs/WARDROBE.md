# The wardrobe: what a player's character can wear and look like

The options, the string they travel in, and how a character with NPC clothes, body or face is drawn.

## Two ways to draw a character
- **Classic**: `student.glb`, as always (`src/avatar/avatar.ts`). Every look that existed before this is drawn this way.
- **Detailed**: as soon as a costume uses anything new (height alone does not count). The crowd's parts, body and face
  shapes and surface paint (`src/npc/people/shaders.ts` `FRAG_PARS`, `src/npc/people/look.ts` row layout) on the player's own skeleton and
  clips, drawn by `src/avatar/wear.ts`: its own chunk, and `public/models/characters/wardrobe.bin`, both fetched only when
  somebody in sight wears such a costume or a player picks one. Until they are there (or if they never come) the classic
  fallback of the same costume shows.

## The costume string
`src/avatar/costume.ts`. Pairs of a tag and a base-36 digit, as before. After the classic fields come blocks: `x1` (clothes)
and `x2` (body and face), each with its own tags; a field is written only when it differs from its default.

- A classic look encodes to exactly the string it always did, and every old string decodes to the same person.
- A new value of an old field (a bob, a coat, a new colour) writes the **nearest classic value** under the old tag and
  the exact one in the block. The blocks avoid the old tags, so a client that knows nothing of them reads the classic
  part and skips the rest: it sees a jacket where the coat is.
- Unknown blocks and tags are skipped, so later versions can add more.
- At most 100 characters; `COSTUME_MAX` in `src/net/protocol.ts` is 128 (it was 24).

### Servers of both ages
The server's `welcome` announces `limits.costume`. A client says hello with the classic part (24 characters at most, which
any server takes) and sends the whole string only to a server that announced room for it. A server without the new limit
passes on the classic part. **The server has to be redeployed for others to see the new options.**

## Parts
`blender/characters/src/pack_wardrobe.mjs` cuts `wardrobe.bin` out of `npc_people.bin`: level 0 of the parts a player can wear, with
a coarser triangle list on the same vertices for beyond 14 m. Run it again when the crowd's art changes. From
`student.glb` come the classic head, the kilt and the roomy cap. One geometry per avatar, with the body's shape worked
into the positions (`WearLibrary`, `wearGeometry()`), so skinning, shadow and depth programs are three's own: one draw and one shadow draw, as before.

### Layers
The crowd never runs, jumps or swings like a player, so its clothes are fitted for walking. `settle()` in `src/avatar/wear.ts` fits them when
somebody dresses: where one layer lies over another at rest, the lower one takes the skin weights of the point above it and moves
with it (fading out over 6 cm past a hem), and is drawn in by 5 to 30 mm. Pack, scarf, hijab and hood hold the top, the top holds the
trousers, hats and hoods press the hair. `node --test src/avatar/tests/wear.test.mjs` measures what comes through in every clip
(`CLOTHES=all` for every top with every bottom). A broad build, a coat and a tote also hold the arms away from the body, a tote more so in a run.
With a blazer, coat, puffer, raincoat or lab coat the hijab goes inside the collar (`hijab_in`, `tuckIn()`): its drape is narrower than they are.

Older crowd files had the neck part of the hijab and the raised hood inside out. Loading turns only triangles that face inward
(`turnOut()`), so a `wardrobe.bin` from before or after that fix looks the same.

First person draws neither the head nor anything worn on it, only the neck, closed so that the collar is not hollow (`neckOf()`), never scales the body over 1, and in flight leans it about the
camera's height (`aroundEye()`), whatever the figure's own. On foot the body hangs from the eye (`hangFromEye()`): crouched, or as a
hard landing dips the camera, the shoulders stay under it; `src/avatar/tests/firstPerson.test.mjs` checks both bodies.

## Limits
- Height 1.56 to 1.88 m, a scale of the model only. Capsule, eye height and camera do not change; the stride is matched to the
  ground speed. In first person the model is never larger than 1.78 m.
- In first person everything above the neck is left out of the draw.

## Random
The RANDOM button makes a person with the crowd's own `person()` in a random season and reads the look back into a costume
(`src/avatar/random.ts`). UNDO takes back the last changes.

## Order of work
1. format, server limit, tests; 2. `wardrobe.bin` and `src/avatar/wear.ts`; 3. poke-through test over every clip, fixes; 4. random;
5. wardrobe panel; 6. checks in a browser, sizes, documentation.

In a running world people are dressed one after the other in slices of about 4 ms a frame (`fitLater()` in avatar.ts), the first one's
program compiles in the background, and the classic look shows until then;
the fit of a set of clothes is kept (`WearLibrary.settled()`), so sliders only move points.
