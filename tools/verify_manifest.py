"""Verify the exported pack and optionally require exact Git-tracked coverage."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
NAME='MANIFEST.sha256.json'


def verify(root, *, strict_tracked=False):
    manifest=json.loads((root/NAME).read_text())
    if not isinstance(manifest,dict) or not manifest:
        raise ValueError('Manifest must be a nonempty object')
    for rel,expected in manifest.items():
        relative=PurePosixPath(rel)
        if (relative.is_absolute() or '..' in relative.parts or relative.as_posix()!=rel or
                rel in ('.',NAME) or not re.fullmatch('[a-f0-9]{64}',expected)):
            raise ValueError('Invalid manifest entry')
        p=root/rel
        if (any(part.is_symlink() for part in (p,*p.parents) if part!=root and part.is_relative_to(root)) or
                not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected):
            raise ValueError('Manifest mismatch: '+rel)
    if strict_tracked:
        top=subprocess.check_output(['git','-C',str(root),'rev-parse','--show-toplevel'],text=True).strip()
        if Path(top).resolve()!=root.resolve():
            raise ValueError('Manifest root must be the Git checkout root')
        raw=subprocess.check_output(['git','-C',str(root),'ls-files','-z'])
        tracked=set(raw.decode('utf-8').split('\0'))-{''}
        if tracked!=set(manifest)|{NAME}:
            raise ValueError('Tracked files and manifest differ: '+repr(sorted(tracked.symmetric_difference(set(manifest)|{NAME}))))
    return len(manifest)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--strict-tracked',action='store_true')
    args=p.parse_args()
    try:
        count=verify(ROOT,strict_tracked=args.strict_tracked)
    except (OSError,ValueError,TypeError,subprocess.CalledProcessError) as error:
        raise SystemExit('FAIL: '+str(error))
    print(f'PASS: {count} exported files match manifest. '+('Exact tracked coverage.' if args.strict_tracked else 'Added files are not covered.'))


if __name__=='__main__':
    main()
