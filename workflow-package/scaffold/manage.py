#!/usr/bin/env python3
"""Offline project-local workflow management. Python 3.9+, standard library only."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import stat

NAME = 'hope-part3-coding-workflow'
STATE = '.agents/' + NAME + '.install.json'
JOURNAL = '.agents/' + NAME + '.transaction.json'
BEGIN = '<!-- hope-part3-coding-workflow:begin -->'
END = '<!-- hope-part3-coding-workflow:end -->'
BLOCK = (BEGIN + '\n'
         '项目工程任务按需读取 `.agents/skills/hope-part3-workflow/SKILL.md`，'
         '由它统一规划、实施、验证与审核；项目有效规则和宿主权限优先。'
         '分析/仅方案不自动实施，已授权开发持续修复本次问题并验证最终内容。'
         '阶段与扩展技能均已项目本地交付，不需要全局安装。\n' + END + '\n').encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def serialized(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()


def allowed(rel, control=False):
    if not isinstance(rel, str) or '\\' in rel or ':' in rel:
        return False
    p = PurePosixPath(rel)
    if p.is_absolute() or any(x in ('..', '.') for x in rel.split('/')) or str(p) != rel:
        return False
    if control and rel in (STATE, 'AGENTS.md', 'AGENTS.override.md'):
        return True
    return bool(re.fullmatch(r'\.agents/(skills/hope-part3-[a-z0-9-]+|hope-part3-coding-workflow)/[a-zA-Z0-9_./-]+', rel))


def safe(root, rel):
    p = root / rel
    for part in [p, *p.parents]:
        if linked(part):
            raise ValueError('Symlink/junction refused: ' + str(part))
    if p.exists() and not p.is_file():
        raise ValueError('Expected regular file: ' + rel)
    if not p.resolve().is_relative_to(root):
        raise ValueError('Path escapes project: ' + rel)
    return p


def linked(path):
    return path.is_symlink() or (path.exists() and bool(getattr(path.lstat(), 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400)))


def existing(root, rel):
    p = safe(root, rel)
    return p.read_bytes() if p.exists() else None


def choose_entry(root):
    override = existing(root, 'AGENTS.override.md')
    return 'AGENTS.override.md' if override and override.strip() else 'AGENTS.md'


def check_entry(root, state):
    if choose_entry(root) != state['entry']:
        raise ValueError('Effective root AGENTS entry changed; resolve it before managing this install.')
    data = existing(root, state['entry']) or b''
    fragment = base64.b64decode(state['fragment'])
    if data.count(BEGIN.encode()) != 1 or data.count(END.encode()) != 1 or data.count(fragment) != 1:
        raise ValueError('Managed AGENTS block changed; preserve/merge your edits before retrying.')
    return data


def load_state(root, allow_missing=False):
    data = existing(root, STATE)
    if data is None:
        return None
    s = json.loads(data)
    if s.get('schema') != 1 or s.get('name') != NAME or s.get('entry') not in ('AGENTS.md','AGENTS.override.md'):
        raise ValueError('Invalid installation state')
    if not all(allowed(r) and re.fullmatch('[a-f0-9]{64}', h) for r,h in s['files'].items()):
        raise ValueError('Invalid owned file list')
    if base64.b64decode(s['fragment']) not in (BLOCK, b'\n\n' + BLOCK):
        raise ValueError('Invalid owned AGENTS fragment')
    for r,h in s['files'].items():
        content = existing(root,r)
        if content is None and allow_missing:
            continue
        if content is None or digest(content) != h:
            raise ValueError('Owned file missing/edited; refusing overwrite: ' + r)
    check_entry(root, s)
    return s


def package_files(package):
    m = json.loads((package / 'manifest.json').read_text(encoding='utf-8'))
    if m.get('schema') != 1 or m.get('name') != NAME:
        raise ValueError('Invalid package manifest')
    result = {}
    for rel, sha in m['files'].items():
        if not allowed(rel):
            raise ValueError('Disallowed payload path: ' + rel)
        data = existing(package / 'payload', rel)
        if data is None or digest(data) != sha:
            raise ValueError('Payload checksum mismatch: ' + rel)
        result[rel] = data
    actual = {p.relative_to(package / 'payload').as_posix() for p in (package/'payload').rglob('*') if p.is_file()}
    if actual != set(result):
        raise ValueError('Unmanifested payload files')
    if '.agents/skills/hope-part3-workflow/SKILL.md' not in result:
        raise ValueError('Missing workflow entrypoint')
    return m, result


def write(root, rel, data):
    p = safe(root, rel)
    if data is None:
        if p.exists():
            p.unlink()
    else:
        p.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive temporary sibling prevents silently reusing someone else's file.
        tmp = p.with_name(p.name + '.hope-part3-tmp')
        old_mode = stat.S_IMODE(p.stat().st_mode) if p.exists() else None
        # Open before try: a preexisting temporary file is never ours to remove.
        stream = tmp.open('xb')
        try:
            with stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            if old_mode is not None:
                tmp.chmod(old_mode)
            os.replace(tmp, p)
        finally:
            if tmp.exists():
                tmp.unlink()


def restore(root, journal):
    # Complete preflight before restoring any byte. Concurrent user edits are conflicts.
    for rel, record in journal.items():
        if not allowed(rel, control=True):
            raise ValueError('Invalid recovery target: ' + rel)
        now = existing(root,rel)
        before = None if record['before'] is None else base64.b64decode(record['before'])
        after_hash = record['after']
        if now != before and (None if now is None else digest(now)) != after_hash:
            raise ValueError('Recovery conflict, preserve journal and inspect: ' + rel)
    for rel, record in reversed(list(journal.items())):
        before = None if record['before'] is None else base64.b64decode(record['before'])
        if existing(root,rel) != before:
            write(root, rel, before)


def transact(root, changes):
    journal = {r:{'before':None if existing(root,r) is None else base64.b64encode(existing(root,r)).decode(),
                  'after':None if d is None else digest(d)} for r,d in changes.items()}
    j = safe(root,JOURNAL)
    j.parent.mkdir(parents=True,exist_ok=True)
    with j.open('xb') as stream:
        stream.write(serialized(journal))
        stream.flush()
        os.fsync(stream.fileno())
    try:
        for rel,data in changes.items():
            # Also detect edits made since the preflight snapshot.
            before = journal[rel]['before']
            if existing(root,rel) != (None if before is None else base64.b64decode(before)):
                raise ValueError('Concurrent edit: ' + rel)
            write(root,rel,data)
    except Exception:
        restore(root,journal)
        j.unlink()
        raise
    j.unlink()


def manage(action, project, package=None):
    raw = Path(project).absolute()
    for p in [raw,*raw.parents]:
        if linked(p):
            raise ValueError('Project path must not contain symlinks/junctions')
    root = raw.resolve()
    if not root.is_dir() or root == Path(root.anchor) or root == Path.home() or any(x in ('.codex','.agents') for x in root.parts):
        raise ValueError('Choose an existing project directory, not a global config/home/system root.')
    j = safe(root,JOURNAL)
    if action == 'recover':
        if not j.exists():
            return 'No interrupted transaction.'
        restore(root,json.loads(j.read_text(encoding='utf-8')))
        j.unlink()
        return 'Recovered pre-transaction file contents; empty directories may remain.'
    if j.exists():
        raise ValueError('Interrupted transaction found; run recover first.')
    state = load_state(root, allow_missing=(action == 'install'))
    if action == 'check':
        if not state:
            raise ValueError('Not installed')
        return 'PASS: installed file hashes and effective root entry; version ' + state['version']
    if action == 'uninstall':
        if not state:
            return 'Not installed; no changes.'
        current = check_entry(root,state)
        fragment = base64.b64decode(state['fragment'])
        remaining = current.replace(fragment,b'',1)
        if not state['entry_existed'] and remaining == b'':
            remaining = None
        changes = {rel:None for rel in state['files']}
        changes[state['entry']] = remaining
        changes[STATE] = None
        transact(root,changes)
        return 'Uninstalled owned files; unrelated content preserved; empty directories may remain.'
    manifest, files = package_files(Path(package).resolve())
    for rel in files:
        if existing(root,rel) is not None and (not state or rel not in state['files']):
            raise ValueError('Unmanaged destination collision: ' + rel)
    if state:
        entry = state['entry']
        current = check_entry(root,state)
        fragment = base64.b64decode(state['fragment'])
        entry_existed = state['entry_existed']
    else:
        entry = choose_entry(root)
        original = existing(root,entry)
        entry_existed = original is not None
        current = original or b''
        if BEGIN.encode() in current or END.encode() in current:
            raise ValueError('Unowned managed marker exists')
        current.decode('utf-8')  # Fail before writing non-UTF8 AGENTS.
        fragment = (b'\n\n' if current else b'') + BLOCK
    record = {'schema':1,'name':NAME,'version':manifest['version'], 'files':manifest['files'],
              'entry':entry,'entry_existed':entry_existed, 'fragment':base64.b64encode(fragment).decode()}
    changes = {r:None for r in (state['files'] if state else {}) if r not in files}
    changes.update({r:d for r,d in files.items() if existing(root,r) != d})
    if not state:
        changes[entry] = current + fragment
    state_bytes = serialized(record)
    if existing(root,STATE) != state_bytes:
        changes[STATE] = state_bytes
    if changes:
        transact(root,changes)
    return ('Installed/updated ' if changes else 'Already installed; no changes: ') + manifest['version']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['install','check','uninstall','recover'])
    parser.add_argument('--project',required=True,help='Existing project root, explicit path')
    parser.add_argument('--package',default=str(Path(__file__).resolve().parent),help='Extracted delivery directory; needed only for install/upgrade')
    args = parser.parse_args()
    try:
        print(manage(args.action,args.project,args.package))
    except (ValueError, OSError, KeyError, TypeError) as error:
        print('BLOCKED: ' + str(error),file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
