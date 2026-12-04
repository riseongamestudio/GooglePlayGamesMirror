"""Repack explicitly approved upstream Unity packages without changing vendor assets."""
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import tarfile

PREFIX = 'Assets/GooglePlayGames/com.google.play.games/'
MAX_BYTES = 128 * 1024 * 1024

def package_bytes(data, version, notices=None):
    if len(data) > MAX_BYTES:
        raise ValueError('Unity package exceeds budget')
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as source:
        entries = {}; total = 0
        for member in source:
            path = PurePosixPath(member.name)
            if path.is_absolute() or '..' in path.parts or '\\' in member.name or member.issym() or member.islnk():
                raise ValueError('Unsafe Unity package member')
            if member.isdir():
                continue
            if not member.isfile() or member.name in entries:
                raise ValueError('Invalid or duplicate Unity package member')
            total += member.size
            if total > MAX_BYTES:
                raise ValueError('Expanded Unity package exceeds budget')
            entries[member.name] = source.extractfile(member).read()
        for name, raw in entries.items():
            if not name.endswith('/pathname'):
                continue
            pathname = raw.decode('utf-8').rstrip('\r\n')
            if not pathname.startswith(PREFIX):
                continue
            rel = pathname[len(PREFIX):]
            path = PurePosixPath(rel)
            if not rel or path.is_absolute() or '..' in path.parts or '\\' in rel or str(path) != rel:
                raise ValueError('Unsafe vendor pathname')
            base = name.removesuffix('pathname')
            for suffix, target in [('asset', rel), ('asset.meta', rel + '.meta')]:
                if base + suffix in entries:
                    if target in files:
                        raise ValueError('Duplicate vendor pathname')
                    files[target] = entries[base + suffix]
    for path, content in (notices or {}).items():
        if path not in ('LICENSE', 'NOTICE') or path in files:
            raise ValueError('Invalid or colliding upstream notice')
        files[path] = content
    manifest = json.loads(files['package.json'])
    if manifest['name'] != 'com.google.play.games' or manifest['version'] != version:
        raise ValueError('Upstream manifest identity differs')
    if not any(Path(p).name.lower().startswith(('license', 'notice', 'copying')) for p in files):
        raise ValueError('Vendor license or notice is missing')
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode='wb', filename='', mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode='w') as out:
            for path, content in sorted(files.items()):
                entry = tarfile.TarInfo('package/' + path)
                entry.size = len(content); entry.mode = 0o644; entry.mtime = 0
                out.addfile(entry, io.BytesIO(content))
    return buffer.getvalue()

def approved_packages(Package, Provenance, ReadResult, Http, MirrorError):
    sources = json.loads(Path(__file__).with_name('approved-sources.json').read_bytes())
    if not isinstance(sources, list) or not sources:
        raise MirrorError('E_SOURCE_SCHEMA', 'No approved upstream sources')
    for source in sources:
        url, version, digest = source['url'], source['version'], source['sha256']
        def read(url=url, version=version, digest=digest, source=source):
            result = Http().get(url, limit=MAX_BYTES, optional404=True)
            if result.status == 404:
                return ReadResult(None, url, 404)
            if hashlib.sha256(result.data).hexdigest() != digest:
                raise MirrorError('E_DIGEST', 'Upstream Unity package differs from approved SHA-256')
            notices = {}
            for notice in source.get('notices', []):
                raw = Http().get(notice['url'], limit=1024*1024).data
                if hashlib.sha256(raw).hexdigest() != notice['sha256']:
                    raise MirrorError('E_DIGEST', 'Upstream notice differs from approved SHA-256')
                notices[notice['name']] = raw
            try:
                data = package_bytes(result.data, version, notices)
            except (ValueError, KeyError, tarfile.TarError, UnicodeError) as error:
                raise MirrorError('E_ARCHIVE', str(error)) from error
            return ReadResult(data, url, 200)
        yield Package('com.google.play.games', version, 'Google Play Games ' + version,
                      'Repacked upstream Unity package; vendor assets, GUIDs and source headers unchanged; upstream LICENSE added unchanged. '
                      'Upstream SHA-256: ' + digest, read,
                      Provenance(url, 'Apache-2.0; see upstream LICENSE and vendor source headers', ref='v' + version, sha=source.get('sha')))
