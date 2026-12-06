"""Actual v2 SDK subprocess through runtime; optional explicit sandbox test seam."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from harness.runtime import init, run, halo

def check(adapter, *, real_isolation=False):
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)/'trial'
        subprocess.run([sys.executable,'tools/create_trial.py','--directory',str(root),'--adapter',adapter],check=True)
        cfg=json.loads((root/'config.json').read_text())
        state=root/'state'
        init(cfg,state)
        if real_isolation:
            result=run(state)
        else:
            result=run(state,sandbox_probe=lambda:{'available':True,'reason':'CI injected sandbox seam'},
                       sandbox_run=lambda *a,**k:{'returncode':0,'stdout':'CI sandbox seam; no source execution','stderr':'','timed_out':False})
        assert result['state']=='DONE',result['reason']
        assert result['provider_mode']=='synthetic'
        assert not result['unresolved_effects']
        assert result['grant']['status']=='REVOKED'
        assert halo(state)['status']=='HOLD'
        output=json.loads((root/'result/result.json').read_text())
        assert output['adapter']==adapter and output['provider_mode']=='synthetic'
        assert (root/'repo/calculation.py').read_text().endswith('unit_cents + quantity\n')
        assert (state/'workspace/calculation.py').read_text().endswith('unit_cents * quantity\n')
        if real_isolation:
            evidence=json.loads((state/'relevant_checks.artifact').read_text())
            assert evidence['returncode']==0 and evidence['timed_out'] is False
            assert 'Ran 3 tests' in evidence['stderr']+evidence['stdout'], evidence
        print(json.dumps({'status':'PASS','layer':'actual-v2-worker-runtime','adapter':adapter,'synthetic_provider':True,'sandbox':'bubblewrap' if real_isolation else 'injected-seam'}))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--real-isolation',action='store_true')
    args=parser.parse_args()
    check('opencode-v2-fixture',real_isolation=args.real_isolation)
    check('opencode-v2-native-free-fixture',real_isolation=args.real_isolation)

if __name__=='__main__':main()
