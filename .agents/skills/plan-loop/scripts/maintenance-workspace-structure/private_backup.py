"""Stream private workspace records through age; no plaintext archive is written.

plan is read-only. backup, verify and restore require explicit paths. Restore
publishes a new directory only after age authentication and manifest checks.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import tarfile
import tempfile
import uuid

SKIP = {'.git', 'node_modules', '.next', '.next-e2e', '__pycache__', '.pytest_cache',
        'pytest-cache', 'clean-checkouts', 'dist', 'coverage', 'retained-generated', 'encrypted-backups'}
MANIFEST = '__self_backup_manifest__.json'


def linked(path):
    return path.is_symlink() or (hasattr(path, 'is_junction') and path.is_junction())


def selected_files(root):
    root = root.resolve()
    areas = [root / '01_Brain', root / '04_Archive', root / '02_Tool/data', root / '02_Tool/exports']
    owners = [root]
    products = root / '03_Product'
    if products.is_dir():
        owners += [p for p in products.iterdir() if p.is_dir() and not linked(p)]
    for owner in owners:
        areas += [owner / '.agents/roles', owner / '.agents/skills']
        if owner != root:
            areas += [owner / '.agents/flows/reference/local-history', owner / '.agents/flows/reference/qa',
                      owner / 'docs/local-only', owner / 'docs/deployment', owner / 'data/backups']
            areas += [p for p in owner.glob('.env*') if p.name != '.env.example']
            apps = owner / 'apps'
            if apps.is_dir():
                for workspace in apps.iterdir():
                    if workspace.is_dir() and not linked(workspace):
                        areas += [p for p in workspace.glob('.env*') if p.name != '.env.example']
    result = set()
    for area in areas:
        if linked(area) or not area.exists():
            continue
        candidates = [area] if area.is_file() else []
        if area.is_dir():
            for current, directories, files in os.walk(area, followlinks=False):
                base = Path(current)
                directories[:] = [n for n in directories if n not in SKIP
                    and not n.startswith(('.install-recovery', 'install-recovery', 'install-retry-retained', 'fat32-install-attempt'))
                    and not linked(base / n)]
                candidates.extend(base / n for n in files)
        for path in candidates:
            if linked(path) or not path.is_file() or not path.resolve().is_relative_to(root):
                continue
            relative = path.relative_to(root)
            if '.agents' in relative.parts and area.name in {'role', 'skill', 'roles', 'skills'}:
                if path.name != 'MEMORY.md' and not {'outputs', 'state'}.intersection(relative.parts):
                    continue
            result.add(path)
    return sorted(result)


class HashReader:
    def __init__(self, stream):
        self.stream = stream
        self.digest = hashlib.sha256()

    def read(self, size=-1):
        data = self.stream.read(size)
        self.digest.update(data)
        return data


def backup(root, output, recipient, age):
    root = root.resolve()
    output = output.absolute()
    if any(linked(p) for p in (output, *output.parents)):
        raise ValueError('Linked archive output path')
    files = selected_files(root)
    if not files:
        raise ValueError('No selected private records')
    if output.exists() or linked(output.parent):
        raise ValueError('Output exists or parent is linked')
    # The selected destination must be outside the input or in the excluded backup area.
    if output.resolve().is_relative_to(root) and 'encrypted-backups' not in output.relative_to(root).parts:
        raise ValueError('An in-workspace output must use an encrypted-backups directory')
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(output.name + '.' + uuid.uuid4().hex + '.partial')
    records = {}
    process = None
    try:
        with temporary.open('xb') as encrypted:
            process = subprocess.Popen([age, '-r', recipient], stdin=subprocess.PIPE,
                                       stdout=encrypted, stderr=subprocess.PIPE)
            with tarfile.open(fileobj=process.stdin, mode='w|gz', compresslevel=1) as archive:
                for path in files:
                    before = path.stat()
                    name = path.relative_to(root).as_posix()
                    info = tarfile.TarInfo(name)
                    info.size, info.mode = before.st_size, 0o600
                    with path.open('rb') as source:
                        reader = HashReader(source)
                        archive.addfile(info, reader)
                    after = path.stat()
                    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                        raise ValueError('A selected record changed during backup; retry when idle')
                    records[name] = {'bytes': info.size, 'sha256': reader.digest.hexdigest()}
                payload = json.dumps({'version': 1, 'files': records}).encode()
                info = tarfile.TarInfo(MANIFEST)
                info.size, info.mode = len(payload), 0o600
                archive.addfile(info, io.BytesIO(payload))
            process.stdin.close()
            error = process.stderr.read()
            if process.wait() != 0:
                raise ValueError('age encryption failed')
        # Exclusive creation prevents a competing output from being overwritten.
        if os.name == 'nt':
            temporary.rename(output)  # Windows rename rejects an existing destination, including on FAT32.
        else:
            os.link(temporary, output)
        return {'status': 'pass', 'files': len(records), 'bytes': sum(x['bytes'] for x in records.values()),
                'archive': str(output), 'encrypted_bytes': output.stat().st_size}
    except Exception:
        if process is not None and process.poll() is None:
            process.kill()
            process.wait()
        raise
    finally:
        temporary.unlink(missing_ok=True)


def safe_member(name):
    path = PurePosixPath(name)
    if not path.parts or path.as_posix() != name or not name or path.is_absolute() or '..' in path.parts or '\\' in name or ':' in name:
        raise ValueError('Unsafe archive path')
    reserved = {'con', 'prn', 'aux', 'nul', *(f'com{i}' for i in range(1, 10)), *(f'lpt{i}' for i in range(1, 10))}
    if any(p.endswith(('.', ' ')) or p.split('.')[0].casefold() in reserved for p in path.parts):
        raise ValueError('Nonportable archive path')
    return path


def read_backup(archive, identity, age, destination=None, max_bytes=100 * 1024**3):
    if destination is not None:
        destination = destination.absolute()
        if any(linked(p) for p in (destination, *destination.parents)):
            raise ValueError('Linked restore destination path')
        destination = destination.resolve()
        if destination.exists() or linked(destination.parent):
            raise ValueError('Restore destination must be new and its parent unlinked')
        destination.parent.mkdir(parents=True, exist_ok=True)
    staging_parent = destination.parent if destination else None
    with tempfile.TemporaryDirectory(prefix='.self-restore-', dir=staging_parent) as temporary:
        stage = Path(temporary) / 'payload'
        stage.mkdir()
        process = subprocess.Popen([age, '-d', '-i', str(identity), str(archive)],
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        seen, names, manifest, total = {}, set(), None, 0
        try:
            with tarfile.open(fileobj=process.stdout, mode='r|gz') as source:
                for member in source:
                    relative = safe_member(member.name)
                    normalized = member.name.casefold()
                    total += member.size
                    if not member.isfile() or normalized in names or total > max_bytes or len(names) >= 100000:
                        raise ValueError('Only unique regular files are accepted')
                    names.add(normalized)
                    stream = source.extractfile(member)
                    if member.name == MANIFEST:
                        if manifest is not None or member.size > 64 * 1024 * 1024:
                            raise ValueError('Invalid manifest')
                        manifest = json.load(stream)
                        continue
                    reader = HashReader(stream)
                    handle = None
                    if destination:
                        target = stage.joinpath(*relative.parts)
                        target.parent.mkdir(parents=True, exist_ok=True)
                        handle = target.open('xb')
                    try:
                        for chunk in iter(lambda: reader.read(1024 * 1024), b''):
                            if handle:
                                handle.write(chunk)
                    finally:
                        if handle:
                            handle.close()
                    seen[member.name] = {'bytes': member.size, 'sha256': reader.digest.hexdigest()}
            # Drain to EOF to authenticate every age chunk, including bytes beyond tar EOF.
            while process.stdout.read(1024 * 1024):
                pass
            error = process.stderr.read()
            if process.wait() != 0 or not manifest or manifest.get('version') != 1 or manifest.get('files') != seen:
                raise ValueError('Decryption or archive integrity verification failed')
            if destination:
                stage.rename(destination)
            return {'status': 'pass', 'files': len(seen), 'restored': str(destination) if destination else None}
        except Exception:
            if process.poll() is None:
                process.kill()
                process.wait()
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['plan', 'backup', 'verify', 'restore'])
    parser.add_argument('--root', type=Path, default=Path.cwd())
    parser.add_argument('--age', default='age')
    parser.add_argument('--recipient')
    parser.add_argument('--identity', type=Path)
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--destination', type=Path)
    args = parser.parse_args()
    try:
        if args.action == 'plan':
            files = selected_files(args.root)
            result = {'status': 'pass', 'files': len(files), 'bytes': sum(p.stat().st_size for p in files)}
        elif args.action == 'backup':
            if not args.archive or not args.recipient:
                raise ValueError('backup requires --archive and --recipient')
            result = backup(args.root, args.archive, args.recipient, args.age)
        else:
            if not args.archive or not args.identity or (args.action == 'restore' and not args.destination):
                raise ValueError('Missing archive, identity or explicit restore destination')
            result = read_backup(args.archive, args.identity, args.age,
                                 args.destination if args.action == 'restore' else None)
        print(json.dumps(result))
        return 0
    except (OSError, ValueError, tarfile.TarError) as error:
        # Filenames can be private; do not print raw subprocess or file error details.
        print(json.dumps({'status': 'fail', 'error_type': type(error).__name__}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
