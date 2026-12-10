#!/usr/bin/env python3
"""One-time lossless split of the shipped WOW 0.6.4 assets/index.html into web/.

Input : the exact 0.6.4 index.html (SHA-256 dcfabf9f…1832) taken from the
        published APK on branch builds/wow-alpha-0.6.4-apk.
Output: web/ template + sources + binary assets. `node tools/build-web.mjs
        --legacy-inline` must rebuild the input byte for byte.

Marker syntax used in templates (resolved by tools/build-web.mjs):
  @@WOW:include:<path>@@               raw UTF-8 text of <path>
  @@WOW:datauri:<mime>:<path>@@        data:<mime>;base64,<bytes of path>
  @@WOW:base64html:<path>@@            base64 of the *built* template <path>
All paths are relative to web/.
"""
import base64, hashlib, pathlib, re, sys

EXPECTED = "dcfabf9f84c4435f4b5a35c12f5f0a9fd82fe710893cad417190d83831921832"
src = pathlib.Path(sys.argv[1]); web = pathlib.Path(sys.argv[2])
raw = src.read_bytes()
assert hashlib.sha256(raw).hexdigest() == EXPECTED, "not the 0.6.4 index.html"
html = raw.decode("utf-8")
assert "@@WOW:" not in html

MAIN_NAMES = {  # sha256[:8] of decoded bytes -> readable file name
    "c28eaa56": "hero-intro.webp", "6808c600": "map-background.svg",
    "c4982375": "battle-background.webp", "6a1467b2": "tile-map.webp",
    "aaedaf4b": "tile-games.webp", "824f0ba5": "tile-trials.webp",
    "654f9b3c": "tile-career.webp", "c8e13e32": "tile-arcade.webp",
    "66916a75": "chess-cover-left.webp", "84d40868": "chess-cover-middle.webp",
    "1c638104": "chess-cover-right.webp", "a0a2f704": "durak-cover-0.webp",
    "734454c5": "durak-cover-1.webp", "1dcee608": "durak-cover-2.webp",
    "89301e97": "meme.png",
}
EXT = {"image/webp": "webp", "image/png": "png", "image/jpeg": "jpg", "image/svg+xml": "svg"}
URI = re.compile(r"data:([a-z/+]+);base64,([A-Za-z0-9+/=]{200,})")

def write(rel, data):
    p = web / rel; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))

def externalize(text, img_dir, names=None):
    def repl(m):
        mime, b64 = m.group(1), m.group(2); data = base64.b64decode(b64)
        assert base64.b64encode(data).decode() == b64, "non-canonical base64"
        h = hashlib.sha256(data).hexdigest()[:8]
        name = (names or {}).get(h) or f"{h}.{EXT[mime]}"
        write(f"{img_dir}/{name}", data)
        return f"@@WOW:datauri:{mime}:{img_dir}/{name}@@"
    return URI.sub(repl, text)

def cut(text, start_tag, end_tag, start=0):
    i = text.index(start_tag, start) + len(start_tag); j = text.index(end_tag, i)
    return i, j

# 1. Games: base64 HTML blobs -> their own templates with external images.
for game in ("chess", "durak"):
    tag = f'<script id="{game}OriginalBase64" type="application/octet-stream">'
    i, j = cut(html, tag, "</script>")
    b64 = html[i:j]; page = base64.b64decode(b64)
    assert base64.b64encode(page).decode() == b64
    write(f"games/{game}/index.html", externalize(page.decode("utf-8"), f"games/{game}/img"))
    html = html[:i] + f"@@WOW:base64html:games/{game}/index.html@@" + html[j:]

# 2. Learning data.
i, j = cut(html, "<script>window.MHP_DATA=", "</script>")
i -= len("window.MHP_DATA=")
write("src/data/mhp-data.js", html[i:j])
html = html[:i] + "@@WOW:include:src/data/mhp-data.js@@" + html[j:]

# 3. Styles.
i, j = cut(html, "<style>", "</style>")
write("src/styles/main.css", externalize(html[i:j], "assets/img", MAIN_NAMES))
html = html[:i] + "@@WOW:include:src/styles/main.css@@" + html[j:]
i, j = cut(html, "<style>", "</style>", html.index("</style>") + 8)
write("src/styles/late-overrides.css", html[i:j])
html = html[:i] + "@@WOW:include:src/styles/late-overrides.css@@" + html[j:]

# 4. Application script, split on line boundaries into ordered modules.
i = html.index("<script>(()=>{") + len("<script>"); j = html.rindex("</script>")
js = externalize(html[i:j], "assets/img", MAIN_NAMES)
lines = js.split("\n")
PARTS = [  # (first line index, file name); each part runs to the next start
    (0, "00-core.js"), (6, "01-progress-protection.js"), (40, "02-progress-stores.js"),
    (44, "03-profile-writer.js"), (64, "04-state.js"), (69, "05-match-ledger.js"),
    (94, "06-match-gateway.js"), (167, "07-i18n.js"), (174, "08-progress-rules.js"),
    (192, "09-ui-shell.js"), (225, "10-pages-learning.js"), (231, "11-arcade.js"),
    (240, "12-trainers.js"), (279, "13-case-practice.js"), (297, "14-awards.js"),
    (340, "15-pages-misc.js"), (353, "16-actions.js"), (379, "17-events.js"),
]
includes = []
for k, (first, name) in enumerate(PARTS):
    last = PARTS[k + 1][0] if k + 1 < len(PARTS) else len(lines)
    chunk = "\n".join(lines[first:last]) + ("\n" if last < len(lines) else "")
    write(f"src/app/{name}", chunk); includes.append(f"@@WOW:include:src/app/{name}@@")
html = html[:i] + "".join(includes) + html[j:]
assert "data:image" not in html.replace("@@WOW:datauri:image", "")
write("index.html", html)
print("ok")
