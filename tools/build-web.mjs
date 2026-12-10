#!/usr/bin/env node
// Build the WOW web bundle from web/ sources. Zero dependencies (Node >= 18).
//
//   node tools/build-web.mjs --out <file>   build web/index.html into one file (desktop browser)
//   node tools/build-web.mjs --dir <folder> build into separate files (Android APK): images stay
//                                           image files, each game is its own page fetched on
//                                           demand, nothing is base64-encoded (twice for games)
//   node tools/build-web.mjs --check-sha <hex> --out <file>
//
// Template markers (paths relative to web/):
//   @@WOW:include:<path>@@          raw UTF-8 text of <path> (markers inside are expanded)
//   @@WOW:datauri:<mime>:<path>@@   data:<mime>;base64,<file bytes>
//   @@WOW:base64html:<path>@@       base64 of the built template <path>
//   @@WOW:fileonly:<path>@@         <path> copied as a file in --dir builds; empty in the single file
//   @@WOW:dironly:<dir>@@           every file of <dir> copied in --dir builds; <dir> there, empty in the single file
//                                   (the library's full-text search index)
//                                   (large library PDFs that would make the single page too heavy)
import { createHash } from 'node:crypto';
import { copyFileSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, resolve, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'web');
const MARKER = /@@WOW:(include|datauri|base64html|fileonly|dironly):([^@\s]+)@@/g;

function webPath(rel) {
  const full = resolve(ROOT, rel);
  if (relative(ROOT, full).startsWith('..')) throw new Error(`path escapes web/: ${rel}`);
  return full;
}

// files: null → one self-contained page; { outDir, written:Set } → separate files under outDir.
export function expand(text, stack = [], files = null) {
  return text.replace(MARKER, (_, kind, arg) => {
    if (kind === 'datauri') {
      const cut = arg.indexOf(':'); // MIME types never contain ':'
      const mime = arg.slice(0, cut), path = arg.slice(cut + 1);
      if (files) {
        // A path relative to the app root. Game pages are shown as srcdoc frames, which resolve
        // relative URLs against the app page, so the same path works inside the games too.
        if (!files.written.has(path)) {
          const dest = resolve(files.outDir, path);
          mkdirSync(dirname(dest), { recursive: true });
          copyFileSync(webPath(path), dest);
          files.written.add(path);
        }
        return path;
      }
      return `data:${mime};base64,${readFileSync(webPath(path)).toString('base64')}`;
    }
    if (kind === 'dironly') {
      if (!files) return '';
      for (const name of readdirSync(webPath(arg))) {
        const rel = arg + '/' + name;
        if (files.written.has(rel)) continue;
        const dest = resolve(files.outDir, rel);
        mkdirSync(dirname(dest), { recursive: true });
        copyFileSync(webPath(rel), dest);
        files.written.add(rel);
      }
      return arg;
    }
    if (kind === 'fileonly') {
      if (!files) return '';
      if (!files.written.has(arg)) {
        const dest = resolve(files.outDir, arg);
        mkdirSync(dirname(dest), { recursive: true });
        copyFileSync(webPath(arg), dest);
        files.written.add(arg);
      }
      return arg;
    }
    if (stack.includes(arg)) throw new Error(`include cycle: ${[...stack, arg].join(' -> ')}`);
    const inner = expand(readFileSync(webPath(arg), 'utf8'), [...stack, arg], files);
    if (kind === 'include') return inner;
    if (files) {
      // The game page becomes a file; the app fetches it when the game is opened.
      const dest = resolve(files.outDir, arg);
      mkdirSync(dirname(dest), { recursive: true });
      writeFileSync(dest, inner);
      files.written.add(arg);
      return `@src:${arg}`;
    }
    return Buffer.from(inner, 'utf8').toString('base64');
  });
}

export function build(entry = 'index.html') {
  return Buffer.from(expand(readFileSync(webPath(entry), 'utf8'), [entry]), 'utf8');
}

export function buildDir(outDir, entry = 'index.html') {
  rmSync(outDir, { recursive: true, force: true });
  mkdirSync(outDir, { recursive: true });
  const files = { outDir: resolve(outDir), written: new Set() };
  const page = expand(readFileSync(webPath(entry), 'utf8'), [entry], files);
  writeFileSync(resolve(outDir, entry), page);
  return { page: Buffer.byteLength(page), files: files.written.size + 1 };
}

function main(argv) {
  const opt = {};
  for (let i = 0; i < argv.length; i += 2) opt[argv[i].replace(/^--/, '')] = argv[i + 1];
  if (opt.dir) {
    const r = buildDir(opt.dir, opt.entry);
    console.log(`${r.files} files, entry page ${r.page} bytes in ${opt.dir}`);
    return;
  }
  const out = build(opt.entry);
  const sha = createHash('sha256').update(out).digest('hex');
  if (opt.out) { mkdirSync(dirname(resolve(opt.out)), { recursive: true }); writeFileSync(opt.out, out); }
  console.log(`${out.length} bytes  sha256 ${sha}`);
  if (opt['check-sha'] && opt['check-sha'] !== sha) {
    console.error(`SHA mismatch: expected ${opt['check-sha']}`);
    process.exit(1);
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) main(process.argv.slice(2));
