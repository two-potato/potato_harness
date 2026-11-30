#!/usr/bin/env python3
"""Single operator entry point for verified local preparation and a fresh keyless fixture."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
# This removes known provider credentials, not an OS-level egress boundary.
PROVIDER_ENV=('OPENCODE_API_KEY','TYPESAFE_API_KEY','POTATO_OPENCODE_PASSWORD',
              'OPENROUTER_API_KEY','OPENAI_API_KEY','ANTHROPIC_API_KEY','GOOGLE_API_KEY')


def execute(argv,env,*,capture=False):
    return subprocess.run([str(x) for x in argv],cwd=ROOT,env=env,
                          check=True,text=True,capture_output=capture)


def local_trial(*,install=False,run_fixture=False,trial_parent=None):
    if sys.version_info<(3,12) or sys.platform!='linux' or os.getuid()==0:
        raise ValueError('Linux, Python 3.12+ and a regular user are required')
    env=dict(os.environ)
    for name in PROVIDER_ENV:
        env.pop(name,None)
    node=execute(['node','--version'],env,capture=True).stdout.strip()
    if not node.startswith('v24.'):
        raise ValueError('Node.js 24 is required for the pinned gateway')
    parent=Path(trial_parent or tempfile.gettempdir()).absolute()
    if run_fixture and (not parent.is_dir() or parent.resolve()!=parent or parent.is_relative_to(ROOT)):
        raise ValueError('Trial parent must be an existing canonical directory outside the Harness checkout')
    preflight=[sys.executable,ROOT/'tools/prepare_trials.py','--verify']
    if install:
        preflight.append('--install')
    execute(preflight,env)
    if not run_fixture:
        print('PREFLIGHT PASS; no retained trial requested and no live admission')
        return
    root=Path(tempfile.mkdtemp(prefix='potato-r6-',dir=parent))/'trial'
    print('Private trial directory: '+str(root),flush=True)
    python=ROOT/'.venv-demo/bin/python'
    state=root/'state'
    execute([python,ROOT/'tools/create_trial.py','--directory',root,'--adapter','opencode-v2-fixture'],env)
    execute([python,'-m','harness.runtime','init','--config',root/'config.json','--state',state],env)
    execute([python,'-m','harness.runtime','run','--state',state],env)
    report=json.loads(execute([python,'-m','harness.runtime','status','--state',state],env,capture=True).stdout)
    if (report.get('state')!='DONE' or report.get('task_status')!='DONE' or
            report.get('provider_mode')!='synthetic' or report.get('unresolved_effects')!=[] or
            report.get('lease_id') is not None or (report.get('grant') or {}).get('status')!='REVOKED' or
            not (root/'result/result.json').is_file() or not (root/'result/evidence.json').is_file()):
        raise ValueError('Local fixture acceptance incomplete; preserve the trial for inspection')
    print('FIXTURE PASS: '+str(root/'result')+'; external inference NOT_RUN')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install',action='store_true',help='Install pinned Python/JS dependencies')
    parser.add_argument('--run-fixture',action='store_true',help='Create and execute one fresh synthetic trial after full preflight')
    parser.add_argument('--trial-parent',type=Path,help='Existing private parent for retained trial (default system temporary directory)')
    args=parser.parse_args()
    previous=os.umask(0o077)
    try:
        local_trial(install=args.install,run_fixture=args.run_fixture,trial_parent=args.trial_parent)
    except (OSError,ValueError,subprocess.CalledProcessError) as error:
        print('HOLD: '+type(error).__name__+'; inspect local diagnostics; never replay an existing trial',file=sys.stderr)
        return 2
    finally:
        os.umask(previous)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
