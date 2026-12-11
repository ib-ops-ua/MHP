#!/usr/bin/env python3
"""Scans APKs with a local MobSF (docker, on the CI runner) and writes MOBSF.md (audit P1-06).

    python3 tools/mobsf-scan.py <out dir> <apk> [<apk> ...]

MobSF must answer on http://127.0.0.1:8000 with MOBSF_API_KEY=local-ci-only. Nothing leaves the
runner. The findings are written as MobSF reports them (score, high / warning items, trackers);
they are reviewed by hand in SECURITY_AUDIT.md. Exit 1 only if a scan did not run at all.
"""
import glob, json, os, sys, urllib.parse, urllib.request, uuid

URL, KEY = 'http://127.0.0.1:8000/api/v1/', 'local-ci-only'
OUT = sys.argv[1]
APKS = [p for pat in sys.argv[2:] for p in glob.glob(pat)]


def post(path, data=None, files=None, timeout=900):
    if files:
        b = uuid.uuid4().hex
        name, blob = files
        body = (f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
                'Content-Type: application/octet-stream\r\n\r\n').encode() + blob + f'\r\n--{b}--\r\n'.encode()
        ctype = f'multipart/form-data; boundary={b}'
    else:
        body = urllib.parse.urlencode(data or {}).encode()
        ctype = 'application/x-www-form-urlencoded'
    req = urllib.request.Request(URL + path, body, {'Authorization': KEY, 'X-Mobsf-Api-Key': KEY, 'Content-Type': ctype})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode())


md = ['# MobSF static scan (local container on the CI runner)', '']
failed = 0
for apk in APKS:
    base = os.path.basename(apk)
    try:
        up = post('upload', files=(base, open(apk, 'rb').read()))
        h = up['hash']
        post('scan', {'hash': h})
        card = post('scorecard', {'hash': h})
        rep = post('report_json', {'hash': h})
        json.dump(card, open(os.path.join(OUT, base + '.scorecard.json'), 'w'), ensure_ascii=False, indent=1)
        tr = rep.get('trackers') or {}
        perms = rep.get('permissions') or {}
        md += [f'## {base}', '',
               f'- security score: {card.get("security_score")}',
               f'- trackers detected: {tr.get("detected_trackers")} of {tr.get("total_trackers")} known',
               f'- permissions: {len(perms)} {sorted(perms)[:10]}',
               f'- debuggable / allowBackup / cleartext: see manifest findings below', '']
        for level in ('high', 'warning', 'hotspot', 'info', 'secure'):
            items = card.get(level) or []
            md.append(f'### {level} ({len(items)})')
            for it in items:
                md.append(f'- {it.get("title", it)}' if isinstance(it, dict) else f'- {it}')
            md.append('')
        print(f'MobSF {base}: score {card.get("security_score")}, high {len(card.get("high") or [])}, '
              f'warning {len(card.get("warning") or [])}, trackers {tr.get("detected_trackers")}', flush=True)
    except Exception as e:
        failed += 1
        md += [f'## {base}', '', f'NOT RUN: {e!r}', '']
        print(f'MobSF {base}: NOT RUN {e!r}', flush=True)
open(os.path.join(OUT, 'MOBSF.md'), 'w').write('\n'.join(md) + '\n')
print('\n'.join(md))
sys.exit(1 if failed or not APKS else 0)
