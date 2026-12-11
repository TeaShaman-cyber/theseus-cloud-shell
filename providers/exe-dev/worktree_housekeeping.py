#!/usr/bin/env python3
"""Retire one idle, exact-merged project worktree; never force-remove."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


class Blocked(Exception):
    pass


def git(path, *args):
    return subprocess.check_output(['git', '-C', str(path), *args], text=True, timeout=60)


def records(path):
    return [dict((line.split(' ', 1) + [''])[:2] for line in block.split('\0') if line)
            for block in git(path, 'worktree', 'list', '--porcelain', '-z').split('\0\0') if block]


def inside(value, path):
    return value == str(path) or value.startswith(str(path) + '/')


def check_idle(path):
    # Cooperative lifecycle: callers must stop jobs before invoking. This is
    # an additional observed-consumer check, not an OS-wide exclusive lease.
    inaccessible = 0
    for proc in Path('/proc').iterdir():
        if not proc.name.isdecimal():
            continue
        try:
            if proc.stat().st_uid != os.getuid():
                continue
            links = [proc/'cwd', proc/'exe', proc/'root', *(proc/'fd').iterdir()]
            for link in links:
                try:
                    value = os.readlink(link).removesuffix(' (deleted)')
                except FileNotFoundError:
                    continue
                if inside(value, path):
                    raise Blocked('live process references worktree')
        except (FileNotFoundError, ProcessLookupError):
            continue
        except PermissionError:
            inaccessible += 1
    for line in Path('/proc/self/mountinfo').read_text().splitlines():
        mount = re.sub(r'\\([0-7]{3})', lambda m: chr(int(m.group(1), 8)), line.split()[4])
        if inside(mount, path):
            raise Blocked('worktree contains mount point')
    return inaccessible


def ignored_roots(path):
    names = sorted(set(git(path, 'ls-files', '-o', '-i', '--exclude-standard', '--directory', '-z').split('\0')) - {''})
    roots = []
    for name in sorted(names, key=lambda n: (n.count('/'), n)):
        name = name.rstrip('/')
        if not any(name == parent or name.startswith(parent + '/') for parent in roots):
            roots.append(name)
    return roots


def tracked(path, name):
    return bool(git(path, 'ls-files', '--', ':(literal)' + name).strip())


def specd_shared_link(path):
    link = path / 'tools/specd/node_modules'
    if not link.is_symlink() or link.parent.resolve() != link.parent:
        return False
    root = Path.home() / '.cache/theseus-specd'
    target = Path(os.readlink(link))
    if (target.parent.parent != root or target.name != 'node_modules'
            or not re.fullmatch(r'[0-9a-f]{64}', target.parent.name)
            or target.resolve() != target or not target.is_dir()):
        return False
    for name in ('package.json', 'package-lock.json'):
        local = link.parent / name
        shared = target.parent / name
        if (not tracked(path, 'tools/specd/' + name)
                or not local.is_file() or local.is_symlink()
                or not shared.is_file() or shared.is_symlink()
                or local.read_bytes() != shared.read_bytes()):
            return False
    return True


def empty_specd_config(path):
    config = path / '.specd/config'
    logdir = config / 'log'
    log = logdir / 'specd.log'
    return (
        config.resolve() == config and config.is_dir()
        and set(config.iterdir()) == {logdir}
        and logdir.resolve() == logdir and logdir.is_dir()
        and set(logdir.iterdir()) == {log}
        and log.is_file() and not log.is_symlink()
        and log.stat().st_size == 0
    )


def cache_allowed(path, name):
    if name == 'tools/specd/node_modules' and (path / name).is_symlink():
        return specd_shared_link(path)
    if name == '.specd/config':
        return empty_specd_config(path)
    rel = Path(name)
    if rel.is_absolute() or '..' in rel.parts or (path/rel).resolve() != path/rel or not (path/rel).is_dir():
        return False
    if rel.name == 'node_modules':
        return any(tracked(path, str(rel.parent/lock)) for lock in ('package-lock.json', 'pnpm-lock.yaml', 'yarn.lock'))
    if rel.name == '__pycache__' or name in ('.mypy_cache', '.pytest_cache', '.ruff_cache'):
        return True
    if name == 'functions/dist' and tracked(path, 'functions/package.json') and tracked(path, 'functions/package-lock.json'):
        return bool(json.loads((path/'functions/package.json').read_text()).get('scripts', {}).get('build'))
    return False


def local_gate(path, expected, allow_cache):
    rows = records(path)
    row = next((r for r in rows[1:] if r.get('worktree') == str(path)), None)
    if row is None or 'locked' in row or 'prunable' in row or row.get('HEAD') != expected:
        raise Blocked('not an unlocked registered linked worktree at expected HEAD')
    if git(path, 'status', '--porcelain=v1', '--untracked-files=all', '--ignore-submodules=none').strip():
        raise Blocked('tracked or untracked changes')
    # Git can hide changed content via index flags or sparse checkout.
    if any(line[:1] in ('S', 's') or line[:1].islower() for line in git(path, 'ls-files', '-v').splitlines()):
        raise Blocked('hidden index entries or sparse checkout')
    if any(line.startswith('160000 ') for line in git(path, 'ls-files', '--stage').splitlines()):
        raise Blocked('submodules require separate review')
    ignored = ignored_roots(path)
    if ignored and (not allow_cache or not all(cache_allowed(path, name) for name in ignored)):
        raise Blocked('ignored content requires separate classification')
    inaccessible = check_idle(path)
    return rows[0]['worktree'], ignored, inaccessible


def execute(args):
    home = Path.home()
    roots = {home / 'worktrees'}
    if args.legacy_layout:
        roots.update((home / 'work', home / 'work/worktrees'))
    path = Path(args.worktree)
    root = path.parent
    if not path.is_absolute() or root not in roots or path.resolve() != path or root.resolve() != root:
        raise Blocked('target must be exact direct child of a permitted worktree root')
    stat = path.stat()
    remote = git(path, 'remote', 'get-url', 'origin').strip()
    match = re.fullmatch(r'(?:https://github\.com/|git@github\.com:)TeaShaman-cyber/([A-Za-z0-9_.-]+?)(?:\.git)?', remote)
    if not match:
        raise Blocked('origin is not a project-owned GitHub repository')
    repo = 'TeaShaman-cyber/' + match.group(1)
    pr = json.loads(subprocess.check_output(['gh','pr','view',str(args.pr),'--repo',repo,'--json','state,headRefOid,isCrossRepository,url'], text=True, timeout=60))
    head = git(path, 'rev-parse', 'HEAD').strip()
    if (pr.get('state') != 'MERGED' or pr.get('headRefOid') != head or pr.get('isCrossRepository') is not False
            or pr.get('url') != f'https://github.com/{repo}/pull/{args.pr}'):
        raise Blocked('PR is not exact merged project HEAD')
    main, ignored, inaccessible = local_gate(path, head, args.discard_build_cache)
    free = shutil.disk_usage(root).free
    receipt = {'status':'READY','path':str(path),'repo':repo,'pr':args.pr,'head':head,'ignored_cache':ignored,'legacy_layout':root != home / 'worktrees','free_before':free,'unreadable_same_user_processes':inaccessible}
    if not args.apply:
        return receipt
    print(json.dumps({**receipt,'status':'PLAN'}), flush=True)
    # Recheck immediately before mutation; no force, no broad git clean.
    if (path.stat().st_dev, path.stat().st_ino) != (stat.st_dev, stat.st_ino) or local_gate(path, head, args.discard_build_cache)[:2] != (main, ignored):
        raise Blocked('target changed after planning')
    if ignored:
        git(path, 'clean', '-fdX', '--', *[':(literal)'+name for name in ignored])
    local_gate(path, head, False)
    git(Path(main), 'worktree', 'remove', str(path))
    if path.exists() or any(r.get('worktree') == str(path) for r in records(Path(main))):
        raise Blocked('removal readback failed')
    return {**receipt,'status':'REMOVED','free_after':shutil.disk_usage(root).free}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worktree', required=True)
    parser.add_argument('--pr', type=int, required=True)
    parser.add_argument('--legacy-layout', action='store_true',
                        help='explicitly inspect a legacy direct child of ~/work or ~/work/worktrees')
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--discard-build-cache', action='store_true')
    args = parser.parse_args()
    try:
        result = execute(args)
    except (Blocked, OSError, ValueError, subprocess.SubprocessError) as exc:
        # Avoid dumping provider output, paths from ignored files or credentials.
        reason = str(exc) if isinstance(exc, Blocked) else type(exc).__name__
        print(json.dumps({'status':'BLOCKED','path':args.worktree,'pr':args.pr,'reason':reason}), flush=True)
        return 1
    print(json.dumps(result), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
