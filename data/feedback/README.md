# Feedback tags

Written by the in-app feedback tool (`src/feedback/`, key G to pin, L to list) through the dev server endpoint
in `scripts/vite-feedback.mjs`. Every worktree's dev server writes here, to the main checkout:

- `feedback.jsonl`: one JSON object per line, append-only. `{"op":"save", ...tag}` (a later save of the same id
  replaces it), `{"op":"delete","id"}`, `{"op":"resolve","id","note","commit"}`, `{"op":"reopen","id"}`.
- `thumbs/<id>.jpg`: the view when the tag was made, with the picked thing highlighted.

Both are git-ignored (user data). Read them with `node scripts/feedback.mjs list` and work through them with
`tools/skills/triage-feedback/SKILL.md`. The tag schema is `FeedbackTag` in `src/feedback/types.ts`.
