// Runs plain GLSL functions (floats and vectors, no textures or derivatives) in Node, so a test can measure what a shader
// term does to the average colour: glsl(source, { defines, natives }) returns the source's functions as JS functions.
// Vectors are arrays; `natives` supplies what isn't in the source (noise taps). `inout` arguments: pass { v }.

/** #if / #ifdef / #else / #endif on the given macros, object-like #define, comments dropped */
function preprocess(src, defines) {
  const defs = { ...defines }, out = [], on = [];
  const value = (e) => !!Function(`return (${e.replace(/defined\s*\(\s*(\w+)\s*\)/g, (_, n) => String(n in defs)).replace(/\b[A-Za-z_]\w*\b/g, (n) => (n === 'true' || n === 'false' ? n : `(${defs[n] ?? 0})`))})`)();
  for (const raw of src.replace(/\/\*[\s\S]*?\*\//g, '').split('\n')) {
    const l = raw.replace(/\/\/.*/, ''), m = l.match(/^\s*#\s*(\w+)\s*(.*)/);
    if (!m) { if (on.every((x) => x.now)) out.push(l); continue; }
    const [, d, arg] = m;
    if (d === 'if' || d === 'ifdef' || d === 'ifndef') { const v = d === 'if' ? value(arg) : (arg.trim() in defs) === (d === 'ifdef'); on.push({ now: v, any: v }); }
    else if (d === 'elif') { const t = on.at(-1); t.now = !t.any && value(arg); t.any ||= t.now; }
    else if (d === 'else') { const t = on.at(-1); t.now = !t.any; }
    else if (d === 'endif') on.pop();
  }
  return out.join('\n');
}

const zip = (f) => (a, b) => (Array.isArray(a) ? a.map((x, i) => f(x, Array.isArray(b) ? b[i] : b)) : Array.isArray(b) ? b.map((y) => f(a, y)) : f(a, b));
const map = (f) => (a) => (Array.isArray(a) ? a.map(f) : f(a));
const each = (f) => (...a) => { const v = a.find(Array.isArray); return v ? v.map((_, i) => f(...a.map((x) => (Array.isArray(x) ? x[i] : x)))) : f(...a); };
const vec = (n) => (...a) => { const v = a.flat(); return v.length === 1 ? Array(n).fill(v[0]) : v.slice(0, n); };
const LIB = {
  vec2: vec(2), vec3: vec(3), vec4: vec(4), float: Number, int: Math.trunc,
  floor: map(Math.floor), fract: map((x) => x - Math.floor(x)), abs: map(Math.abs), exp: map(Math.exp), sqrt: map(Math.sqrt), sin: map(Math.sin), cos: map(Math.cos),
  min: zip(Math.min), max: zip(Math.max), mod: zip((a, b) => a - b * Math.floor(a / b)), step: zip((e, x) => (x < e ? 0 : 1)), pow: zip(Math.pow),
  mix: each((a, b, t) => a + (b - a) * t), clamp: each((x, a, b) => Math.min(Math.max(x, a), b)),
  smoothstep: each((a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); }),
  dot: (a, b) => a.reduce((s, x, i) => s + x * b[i], 0), length: (a) => (Array.isArray(a) ? Math.hypot(...a) : Math.abs(a)),
};
const OPS = { '+': zip((a, b) => a + b), '-': zip((a, b) => a - b), '*': zip((a, b) => a * b), '/': zip((a, b) => a / b) };
const PREC = { '||': 1, '&&': 2, '==': 3, '!=': 3, '<': 4, '>': 4, '<=': 4, '>=': 4, '+': 5, '-': 5, '*': 6, '/': 6 };
const TYPES = /^(void|float|int|bool|vec[234])$/;
const comp = (c) => 'xyzw'.includes(c) ? 'xyzw'.indexOf(c) : 'rgba'.indexOf(c);

export function glsl(source, { defines = {}, natives = {} } = {}) {
  const t = preprocess(source, defines).match(/\d+\.?\d*(?:e[+-]?\d+)?|\.\d+|\w+|[-+*/]=|[<>=!]=|&&|\|\||[^\s\w]/g) ?? [];
  let i = 0;
  const eat = (x) => { if (t[i] !== x) throw new Error(`expected ${x}, got ${t.slice(i - 4, i + 4).join(' ')}`); i++; };
  const refs = new Set(); // names of the inout parameters of the function being read
  const name = (n) => (refs.has(n) ? `${n}$.v` : `${n}$`);
  const args = () => { const a = []; eat('('); while (t[i] !== ')') { a.push(ternary()); if (t[i] === ',') i++; } i++; return a; };
  function primary() {
    let e; const x = t[i++];
    if (x === '(') { e = `(${ternary()})`; eat(')'); }
    else if (x === '-') return `$n(${primary()})`;
    else if (x === '!') return `!${primary()}`;
    else if (/^[\d.]/.test(x)) e = x;
    else if (x === 'true' || x === 'false') e = x;
    else if (t[i] === '(') e = `$f.${x}(${args().join(',')})`;
    else e = name(x);
    while (t[i] === '.') { const s = t[i + 1]; i += 2; e = s.length === 1 ? `${e}[${comp(s)}]` : `$s(${e},[${[...s].map(comp)}])`; }
    return e;
  }
  function binary(min) {
    let l = primary();
    while (PREC[t[i]] >= min) { const o = t[i++], r = binary(PREC[o] + 1); l = OPS[o] ? `$o['${o}'](${l},${r})` : `(${l}${o === '==' ? '===' : o === '!=' ? '!==' : o}${r})`; }
    return l;
  }
  function ternary() { const c = binary(1); if (t[i] !== '?') return c; i++; const a = ternary(); eat(':'); return `(${c}?${a}:${ternary()})`; }
  function statement() {
    if (t[i] === '{') { i++; let s = '{'; while (t[i] !== '}') s += statement(); i++; return s + '}'; }
    if (t[i] === 'if') { i++; eat('('); const c = ternary(); eat(')'); let s = `if(${c})${statement()}`; if (t[i] === 'else') { i++; s += ` else ${statement()}`; } return s; }
    if (t[i] === 'return') { i++; const e = ternary(); eat(';'); return `return ${e};`; }
    if (t[i] === 'const') i++;
    if (TYPES.test(t[i])) {
      let s = ''; i++;
      do { const n = t[i++]; let v = '0'; if (t[i] === '=') { i++; v = ternary(); } s += `let ${n}$=$c(${v});`; } while (t[i] === ',' && ++i);
      eat(';'); return s;
    }
    const l = primary(), o = t[i++], r = ternary();
    eat(';');
    return `${l}=$c(${o === '=' ? r : `$o['${o[0]}'](${l},${r})`});`;
  }
  const f = { ...LIB }, $s = (v, k) => k.map((c) => v[c]), $n = map((x) => -x), $c = (v) => (Array.isArray(v) ? v.slice() : v);
  while (i < t.length) {
    if (!TYPES.test(t[i]) || t[i + 2] !== '(') throw new Error(`not a function: ${t.slice(i, i + 5).join(' ')}`);
    const fn = t[i + 1], ps = []; i += 3; refs.clear();
    while (t[i] !== ')') { const io = t[i] === 'inout' || t[i] === 'out'; if (io || t[i] === 'in') i++; const n = t[i + 1]; i += 2; if (io) refs.add(n); ps.push(`${n}$`); if (t[i] === ',') i++; }
    i++;
    f[fn] = Function('$f', '$o', '$s', '$n', '$c', `return function(${ps}){${statement()}}`)(f, OPS, $s, $n, $c);
  }
  return Object.assign(f, natives);
}

/** the text of function `name` in a GLSL source */
export function pick(source, name) {
  const m = source.match(new RegExp(`^[ \\t]*\\w+ ${name}\\s*\\(`, 'm'));
  if (!m) throw new Error(`no function ${name}`);
  let d = 0;
  for (let k = source.indexOf('{', m.index); k < source.length; k++) { if (source[k] === '{') d++; else if (source[k] === '}' && --d === 0) return source.slice(m.index, k + 1); }
  throw new Error(`${name}: no end`);
}
