#!/usr/bin/env python3
"""Build a project-local package from the installed common skills. Python 3.9+."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile

NAME = 'hope-part3-coding-workflow'
VERSION = '3.0.0-rc.3'
ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
NAMES = {
    'ai-harness-orchestrator':'hope-part3-workflow',
    'harness-plan':'hope-part3-plan',
    'harness-implement':'hope-part3-implement',
    'harness-test':'hope-part3-verify',
    'harness-review':'hope-part3-review',
    'harness-memory':'hope-part3-memory',
    **{name:'hope-part3-'+name for name in ['grill-me','grill-with-docs','wayfinder','diagnosing-bugs','codebase-design','tdd']},
}
PATHS = {'../ai-harness-shared/':'../../hope-part3-coding-workflow/'}
SHARED = ['references/state-machine.md','references/harness-principles.md','references/review-checks.md',
          'references/project-adaptation.md','templates/exec-plan.template.md',
          'templates/verification-record.template.md']


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()


def rename(text, reverse=False):
    # A single token-aware substitution avoids overlapping names and double prefixes.
    names={v:k for k,v in NAMES.items()} if reverse else NAMES
    paths={v:k for k,v in PATHS.items()} if reverse else PATHS
    for old,new in paths.items():
        text=text.replace(old,new)
    pattern=r'(?<![A-Za-z0-9_-])('+'|'.join(re.escape(k) for k in sorted(names,key=len,reverse=True))+r')(?![A-Za-z0-9_-])'
    return re.sub(pattern,lambda match:names[match.group()],text)


def common_files(root=ROOT):
    """Exact file allowlist, not a recursive copy of a personal skills checkout."""
    result={}
    for old,new in NAMES.items():
        for rel in ['SKILL.md','agents/openai.yaml']:
            src=Path('skills')/old/rel
            path=root/src
            if not path.exists() and rel!='SKILL.md':
                continue
            result[src.as_posix()]='.agents/skills/'+new+'/'+rel
    for rel in SHARED:
        result['skills/ai-harness-shared/'+rel]='.agents/'+NAME+'/'+rel
    return result


def expected(root=ROOT):
    files={}
    provenance={}
    for src,dst in common_files(root).items():
        original=(root/src).read_bytes()
        transformed=rename(original.decode('utf-8')).encode('utf-8')
        if rename(transformed.decode('utf-8'),reverse=True).encode('utf-8') != original:
            raise ValueError('Non-reversible name/path conversion: '+src)
        files['payload/'+dst]=transformed
        provenance[src]={'target':dst,'source_sha256':sha(original),'target_sha256':sha(transformed)}
    for p in sorted((HERE/'scaffold').rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:
            files[p.relative_to(HERE/'scaffold').as_posix()]=p.read_bytes()
    files['payload/.agents/'+NAME+'/manage.py']=files['manage.py']
    manifest={rel[len('payload/'):]:sha(data) for rel,data in files.items() if rel.startswith('payload/')}
    files['manifest.json']=encode({'schema':1,'name':NAME,'version':VERSION,'files':manifest})
    revision=subprocess.run(['git','-C',str(root),'rev-parse','HEAD'],capture_output=True,text=True)
    files['PROVENANCE.json']=encode({'schema':2,'version':VERSION,'source_revision':revision.stdout.strip() if revision.returncode==0 else None,
        'source_state':'current working files; hashes are authoritative, commit alone is not the content baseline',
        'transform':'Only exact skill-name tokens and listed relative paths; no wording overrides or generated skill bodies.',
        'name_map':NAMES,'path_map':PATHS,'files':provenance,'common_source_sha256':sha(encode(provenance))})
    # Checksums cover docs, management scripts and tests too; this is not a signature.
    files['SHA256SUMS']=''.join(sha(data)+'  '+rel+'\n' for rel,data in sorted(files.items())).encode()
    return files


def check(package, root=ROOT):
    wanted=expected(root)
    actual={p.relative_to(package).as_posix():p.read_bytes() for p in package.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    changed=sorted(k for k in wanted.keys()|actual.keys() if wanted.get(k)!=actual.get(k))
    if changed:
        raise ValueError('Package differs from current source: '+', '.join(changed))
    return len(common_files(root))


def build(output, root=ROOT):
    files=expected(root)
    # Validate everything before writing; never replace an existing release directory.
    output=Path(output).absolute()
    if any(p.is_symlink() for p in [output,*output.parents]):
        raise ValueError('Symlinked output refused')
    output.mkdir(parents=True,exist_ok=False)
    package=output/NAME
    for rel,data in files.items():
        path=package/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
    archive=output/(NAME+'-'+VERSION+'.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as stream:
        for rel,data in sorted(files.items()):
            item=zipfile.ZipInfo(NAME+'/'+rel,(2026,9,16,0,0,0))
            item.compress_type=zipfile.ZIP_DEFLATED
            item.external_attr=0o100644 << 16
            stream.writestr(item,data)
    (output/(archive.name+'.sha256')).write_text(sha(archive.read_bytes())+'  '+archive.name+'\n',encoding='utf-8')
    check(package,root)
    return package


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--output',type=Path,help='New, nonexistent release directory')
    group.add_argument('--check',type=Path,help='Existing extracted package to compare byte-for-byte')
    args=parser.parse_args()
    if args.check:
        print('PASS: '+str(check(args.check))+' source files; only name/path conversions; complete package matches.')
    else:
        print(build(args.output))


if __name__=='__main__': main()
