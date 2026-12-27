#!/usr/bin/env python3
"""Veröffentlicht das gebaute pkg-Repository als GitHub-Release.

Der Tag muss per Push-Spiegel auf GitHub ankommen, darauf wird gewartet. Das
Release entsteht als Entwurf und wird erst freigeschaltet, wenn alle Dateien
hochgeladen sind. Firewalls sehen so nie einen unvollständigen Stand.

Umgebungsvariablen:
  MIRROR_REPO   <konto>/<repo> auf GitHub
  MIRROR_TOKEN  Token mit Schreibrecht auf "Contents" dieses Repos
  TAG           Git-Tag des Releases
Aufruf: tools/publish_github.py [verzeichnis]
"""

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = os.environ.get('GITHUB_API_BASE', 'https://api.github.com')
WAIT = int(os.environ.get('MIRROR_WAIT', '600'))


def fail(message):
    sys.exit(f'FEHLER: {message}')


def env(name):
    return os.environ.get(name) or fail(f'{name} fehlt')


def request(method, url, data=None, content_type='application/json', missing_ok=False):
    if data is not None and not isinstance(data, bytes):
        data = json.dumps(data).encode()
    req = urllib.request.Request(url, data=data, method=method, headers={
        'Authorization': f'Bearer {env("MIRROR_TOKEN")}',
        'Accept': 'application/vnd.github+json',
        'Content-Type': content_type,
        'User-Agent': 'opnsense-plugin-release',
    })
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            body = response.read()
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as error:
        if missing_ok and error.code == 404:
            return None
        fail(f'{method} {url.split("?")[0]}: HTTP {error.code}')
    except urllib.error.URLError as error:
        fail(f'{method} {url.split("?")[0]}: {error.reason}')


def wait_for_tag(base, tag):
    expected = subprocess.run(['git', 'rev-parse', f'refs/tags/{tag}'],
                              capture_output=True, text=True, check=True).stdout.strip()
    deadline = time.time() + WAIT
    while True:
        ref = request('GET', f'{base}/git/ref/tags/{tag}', missing_ok=True)
        if ref and ref['object']['sha'] == expected:
            return
        if time.time() >= deadline:
            fail(f'Tag {tag} ist nicht (oder mit anderem Stand) auf GitHub angekommen, Push-Spiegel prüfen')
        time.sleep(min(10, WAIT))


def main():
    repo_dir = Path(sys.argv[1] if len(sys.argv) > 1 else 'work/repo')
    tag = env('TAG')
    base = f'{API}/repos/{env("MIRROR_REPO")}'
    files = sorted(path for path in repo_dir.iterdir() if path.is_file())
    if not files:
        fail(f'{repo_dir} ist leer')

    wait_for_tag(base, tag)
    for release in request('GET', f'{base}/releases?per_page=100'):
        if release['tag_name'] != tag:
            continue
        if not release['draft']:
            print(f'Release {tag} ist bereits veröffentlicht, nichts zu tun')
            return
        # Rest eines abgebrochenen Laufs
        request('DELETE', f'{base}/releases/{release["id"]}')

    release = request('POST', f'{base}/releases', {'tag_name': tag, 'name': tag, 'draft': True})
    upload = release['upload_url'].split('{')[0]
    for path in files:
        request('POST', f'{upload}?name={urllib.parse.quote(path.name)}', path.read_bytes(),
                'application/octet-stream')
        print(f'{path.name} hochgeladen')
    request('PATCH', f'{base}/releases/{release["id"]}', {'draft': False, 'make_latest': 'true'})
    print(f'Release {tag} veröffentlicht')


if __name__ == '__main__':
    main()
