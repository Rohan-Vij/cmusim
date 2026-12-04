// Build-only GLSL squeeze for the bundled chunks: inside template literals that hold GLSL (ours and three's
// shader chunks), drop the indentation at the start of each line, whole-line `//` comments, trailing `//` comments
// after code and trailing blanks. Newlines stay, so preprocessor lines, #include anchors and every single-line
// .replace() anchor without a comment in it are untouched. Dev serves the sources as written. Saves ~17 kB of the
// main chunk.
import { parseAst } from 'rolldown/parseAst';

const GLSL = /\b(?:vec[234]|gl_FragColor|gl_Position|#include|uniform|varying)\b/;

function* templates(node) {
  if (!node || typeof node !== 'object') return;
  if (Array.isArray(node)) { for (const n of node) yield* templates(n); return; }
  if (node.type === 'TemplateLiteral') yield node;
  for (const k in node) if (k !== 'type' && typeof node[k] === 'object') yield* templates(node[k]);
}

/** squeeze one quasi's raw text; only edits between two real newlines inside this quasi */
export function squeeze(raw) {
  return raw
    // whole-line comments with no escapes / substitutions in them (a `\n` escape would hide code after it)
    .replace(/\n[ \t]*\/\/[^\n\\$`]*(?=\n)/g, '')
    // trailing comments after code: a space before the `//` (so `a//b` and `http://` stay), and no escape,
    // substitution or `*` in the comment (a `*/` closing a block comment on the same line)
    .replace(/[ \t]+\/\/[^\n\\$`*]*(?=\n)/g, '')
    .replace(/[ \t]+(?=\n)/g, '')
    .replace(/\n[ \t]+/g, '\n')
    .replace(/\n{2,}/g, '\n');
}

export default function glslMin() {
  return {
    name: 'cmusim-glsl-min',
    apply: 'build',
    renderChunk(code) {
      let ast;
      try { ast = parseAst(code); } catch { return null; }
      const edits = [];
      for (const t of templates(ast)) {
        if (!t.quasis.some((q) => GLSL.test(q.value.raw))) continue;
        for (const q of t.quasis) {
          const raw = q.value.raw;
          if (code.slice(q.start, q.end) !== raw) continue; // offsets disagree: leave it alone
          const out = squeeze(raw);
          if (out !== raw) edits.push([q.start, q.end, out]);
        }
      }
      if (!edits.length) return null;
      edits.sort((a, b) => b[0] - a[0]);
      let s = code;
      for (const [a, b, out] of edits) s = s.slice(0, a) + out + s.slice(b);
      return { code: s, map: null };
    },
  };
}
