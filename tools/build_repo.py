#!/usr/bin/env python3
"""Baut alle Plugins dieses Repos als FreeBSD-Pakete samt pkg-Repository.

Läuft unter Linux ohne FreeBSD und ohne Zusatzpakete (nur Python und git).
Aufbau und Installationsskripte entsprechen dem offiziellen Buildsystem
(opnsense/plugins, Mk/plugins.mk). Nicht unterstützte Funktionen führen zum
Abbruch, damit kein unvollständiges Paket entsteht.

Mit --key wird der Katalog signiert (RSA, Prüfart "fingerprints" in pkg). Der
Katalog enthält die Prüfsummen aller Pakete, diese sind damit mit abgesichert.

Aufruf: tools/build_repo.py [--tag <plugin>-<version>] [--key <datei>] [--out <verzeichnis>]
"""

import argparse
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREFIX = '/usr/local'
PUBLIC_KEY = ROOT / 'keys/opnsense.pub'
KNOWN = {'NAME', 'VERSION', 'REVISION', 'COMMENT', 'MAINTAINER', 'WWW', 'NO_ABI', 'TIER', 'LICENSE'}

MIGRATE = ('if [ -f /usr/local/opnsense/mvc/script/run_migrations.php ]; then '
           '/usr/local/opnsense/mvc/script/run_migrations.php %s; fi')
CONFIGURE = ('if [ -f /usr/local/etc/rc.configure_plugins ]; then '
             'echo "Reloading plugin configuration"; /usr/local/etc/rc.configure_plugins %s; fi')

META_CONF = '''version = 2;
packing_format = "txz";
manifests = "packagesite.yaml";
data = "data";
filesite = "files";
manifests_archive = "packagesite";
filesite_archive = "files";
'''


def fail(message):
    sys.exit(f'FEHLER: {message}')


def git(*args):
    result = subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ''


def read_makefile(path):
    values = {}
    for line in path.read_text().splitlines():
        match = re.match(r'PLUGIN_(\w+)\s*[?:]?=\s*(.*?)\s*$', line)
        if match:
            values[match[1]] = match[2]
        elif line.strip() and not line.startswith(('#', '.include')):
            fail(f'{path}: Zeile wird nicht unterstützt: {line}')
    if values.keys() - KNOWN:
        fail(f'{path}: nicht unterstützt: PLUGIN_{", PLUGIN_".join(sorted(values.keys() - KNOWN))}')
    for key in ('NAME', 'VERSION', 'COMMENT', 'MAINTAINER'):
        if not values.get(key):
            fail(f'{path}: PLUGIN_{key} fehlt')
    if 'NO_ABI' not in values:
        fail(f'{path}: PLUGIN_NO_ABI=yes fehlt, nur architekturunabhängige Plugins werden unterstützt')
    return values


def add_member(tar, name, data, mtime, mode=0o644):
    info = tarfile.TarInfo(name)
    info.size, info.mtime, info.mode = len(data), mtime, mode
    info.uname, info.gname = 'root', 'wheel'
    tar.addfile(info, io.BytesIO(data))


def write_archive(path, members):
    with tarfile.open(path, 'w:xz', format=tarfile.PAX_FORMAT) as tar:
        for member in members:
            add_member(tar, *member)


def checksum(data):
    return '1$' + hashlib.sha256(data).hexdigest()


def openssl(*args, data=None):
    result = subprocess.run(['openssl', *args], input=data, capture_output=True)
    if result.returncode != 0:
        fail(f'openssl {args[0]}: {result.stderr.decode().strip()}')
    return result.stdout


def write_catalogue(path, name, data, key):
    """Schreibt eine Katalogdatei, bei Bedarf mit Signatur und öffentlichem Schlüssel."""
    members = []
    if key:
        # pkg signiert nicht die Datei selbst, sondern deren SHA256-Summe als Hex-Text
        digest = hashlib.sha256(data).hexdigest().encode()
        members = [(f'{name}.sig', openssl('dgst', '-sha256', '-sign', str(key), data=digest), 0),
                   (f'{name}.pub', PUBLIC_KEY.read_bytes(), 0)]
    write_archive(path, [*members, (name, data, 0)])


def check_key(key):
    if not PUBLIC_KEY.is_file():
        fail(f'{PUBLIC_KEY.relative_to(ROOT)} fehlt')
    if openssl('pkey', '-in', str(key), '-pubout') != openssl('pkey', '-pubin', '-in', str(PUBLIC_KEY)):
        fail(f'Schlüssel passt nicht zu {PUBLIC_KEY.relative_to(ROOT)}')
    if b'Modulus' not in openssl('pkey', '-pubin', '-in', str(PUBLIC_KEY), '-noout', '-text'):
        fail('nur RSA-Schlüssel werden unterstützt')


def collect_files(plugin):
    files = {}
    src = plugin / 'src'
    for path in sorted(src.rglob('*')):
        rel = path.relative_to(src).as_posix()
        if path.is_symlink():
            fail(f'{path}: symbolische Links werden nicht unterstützt')
        if not path.is_file():
            continue
        if not rel.startswith('opnsense/mvc/') or path.suffix in ('.in', '.sample', '.shadow'):
            fail(f'{path}: bisher werden nur Dateien unter src/opnsense/mvc/ unterstützt')
        mode = 0o755 if path.stat().st_mode & 0o100 else 0o644
        files[f'{PREFIX}/{rel}'] = (path.read_bytes(), mode)
    if not files:
        fail(f'{plugin}: keine Dateien unter src/')
    return files


def build(plugin, out):
    """Baut ein Plugin und liefert dessen Eintrag für das Repository."""
    conf = read_makefile(plugin / 'Makefile')
    if any(plugin.glob('+*')) or (plugin / 'contrib').exists():
        fail(f'{plugin}: eigene Paketskripte und contrib/ werden nicht unterstützt')
    name = f'os-{conf["NAME"]}'
    version = conf['VERSION']
    if conf.get('REVISION', '0') != '0':
        version += f'_{conf["REVISION"]}'
    rel = plugin.relative_to(ROOT).as_posix()

    # Zeitstempel und Kennung vom letzten Commit am Plugin oder Bauskript: Gleicher
    # Stand ergibt so immer dasselbe Paket.
    commit = git('log', '-1', '--format=%h %ct', '--', rel, 'tools/build_repo.py').split()
    digest, mtime = (commit[0], int(commit[1])) if commit else ('unknown', 0)
    www = conf.get('WWW', 'https://opnsense.org/')

    product = {
        'product_abi': 'any',
        'product_arch': 'any',
        'product_conflicts': f'{name}-devel',
        'product_email': conf['MAINTAINER'],
        'product_fingerprint': digest,
        'product_hash': digest,
        'product_id': name,
        'product_name': conf['NAME'],
        'product_tier': conf.get('TIER', '3'),
        'product_tree': digest,
        'product_version': version,
        'product_website': www,
    }
    files = collect_files(plugin)
    models = plugin / 'src/opnsense/mvc/app/models'
    post_install = [MIGRATE % p.relative_to(models).as_posix()
                    for p in sorted(models.glob('*/*')) if p.is_dir()]
    scripts = {}
    if models.is_dir():
        scripts = {'post-install': '\n'.join(post_install + [CONFIGURE % 'POST_INSTALL']),
                   'post-deinstall': CONFIGURE % 'POST_DEINSTALL'}
    files[f'{PREFIX}/opnsense/version/{conf["NAME"]}'] = (
        (json.dumps(product, indent=4) + '\n').encode(), 0o644)

    compact = {
        'name': name,
        'origin': f'opnsense/{name}',
        'version': version,
        'comment': conf['COMMENT'],
        'maintainer': conf['MAINTAINER'],
        'www': www,
        'abi': 'FreeBSD:*:*',
        'arch': 'freebsd:*:*',
        'prefix': PREFIX,
        'flatsize': sum(len(data) for data, _ in files.values()),
        'licenselogic': 'single',
        'licenses': [conf.get('LICENSE', 'BSD2CLAUSE')],
        'desc': (plugin / 'pkg-descr').read_text().strip(),
        'categories': [plugin.parent.name],
        'annotations': product,
    }
    manifest = dict(compact, files={
        path: {'sum': checksum(data), 'uname': 'root', 'gname': 'wheel',
               'perm': f'{mode:04o}', 'mtime': mtime}
        for path, (data, mode) in files.items()}, scripts=scripts)

    filename = f'{name}-{version}.pkg'
    write_archive(out / filename, [
        ('+COMPACT_MANIFEST', json.dumps(compact).encode(), 0),
        ('+MANIFEST', json.dumps(manifest).encode(), 0),
        *((path, data, mtime, mode) for path, (data, mode) in files.items()),
    ])
    payload = (out / filename).read_bytes()
    print(f'{filename}: {len(files)} Dateien, {len(payload)} Bytes, Stand {digest}')
    return dict(compact, sum=checksum(payload), path=filename, repopath=filename,
                pkgsize=len(payload)), f'{conf["NAME"]}-{version}'


def main():
    parser = argparse.ArgumentParser(description='Baut Plugins und pkg-Repository')
    parser.add_argument('--tag', help='Git-Tag, muss zu Name und Version eines Plugins passen')
    parser.add_argument('--key', type=Path, help='privater RSA-Schlüssel für die Signatur')
    parser.add_argument('--out', type=Path, default=ROOT / 'work/repo')
    args = parser.parse_args()

    if args.key:
        check_key(args.key)
    plugins = sorted(p.parent for p in ROOT.glob('*/*/Makefile'))
    if not plugins:
        fail('keine Plugins gefunden')
    shutil.rmtree(args.out, ignore_errors=True)
    args.out.mkdir(parents=True)

    built = [build(plugin, args.out) for plugin in plugins]
    releases = [release for _, release in built]
    if args.tag and args.tag not in releases:
        fail(f'Tag {args.tag} passt zu keinem Plugin (erwartet: {", ".join(releases)})')

    records = [record for record, _ in built]
    site = ''.join(json.dumps(record) + '\n' for record in records).encode()
    data = json.dumps({'groups': [], 'expired_packages': [], 'packages': records}).encode()
    write_catalogue(args.out / 'packagesite.pkg', 'packagesite.yaml', site, args.key)
    write_catalogue(args.out / 'data.pkg', 'data', data, args.key)
    (args.out / 'meta.conf').write_text(META_CONF)
    if args.key:
        print(f'signiert, Fingerabdruck {hashlib.sha256(PUBLIC_KEY.read_bytes()).hexdigest()}')
    else:
        print('NICHT signiert (kein --key)')


if __name__ == '__main__':
    main()
